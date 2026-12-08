"""Small Ollama HTTP client (standard library only).

API reference: https://github.com/ollama/ollama/blob/main/docs/api.md
"""

import json
import os
import platform
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_HOST = "http://127.0.0.1:11434"


class OllamaError(Exception):
    pass


def base_url(env=None):
    """Honour OLLAMA_HOST like the official client does."""
    env = os.environ if env is None else env
    host = (env.get("OLLAMA_HOST") or "").strip()
    if not host:
        return DEFAULT_HOST
    if "://" not in host:
        host = "http://" + host
    parsed = urllib.parse.urlparse(host)
    hostname = parsed.hostname or "127.0.0.1"
    if hostname in ("0.0.0.0", "::", ""):
        hostname = "127.0.0.1"
    if ":" in hostname:
        hostname = "[%s]" % hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 11434)
    return "%s://%s:%d" % (parsed.scheme or "http", hostname, port)


def find_binary():
    """Path to the ollama executable or app bundle, or None."""
    exe = shutil.which("ollama")
    if exe:
        return exe
    system = platform.system()
    candidates = []
    if system == "Windows":
        local = os.environ.get("LOCALAPPDATA", "")
        candidates.append(os.path.join(local, "Programs", "Ollama", "ollama.exe"))
    elif system == "Darwin":
        candidates += ["/Applications/Ollama.app", os.path.expanduser("~/Applications/Ollama.app"),
                       "/usr/local/bin/ollama", "/opt/homebrew/bin/ollama"]
    else:
        candidates += ["/usr/local/bin/ollama", "/usr/bin/ollama"]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


class Client:
    def __init__(self, url=None, timeout=5):
        self.url = (url or base_url()).rstrip("/")
        self.timeout = timeout

    # ---------------------------------------------------------- low level
    def _request(self, method, path, body=None, timeout=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            return urllib.request.urlopen(req, timeout=timeout or self.timeout)
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = json.loads(exc.read().decode("utf-8", "replace")).get("error", "")
            except Exception:
                pass
            raise OllamaError(detail or "Ollama returned HTTP %d" % exc.code)
        except (urllib.error.URLError, OSError) as exc:
            raise OllamaError("cannot reach Ollama at %s (%s)" % (self.url, getattr(exc, "reason", exc)))

    def _json(self, method, path, body=None, timeout=None):
        with self._request(method, path, body, timeout) as resp:
            return json.loads(resp.read().decode("utf-8") or "{}")

    def _stream(self, path, body, timeout=None):
        """Yield one dict per NDJSON line."""
        resp = self._request("POST", path, body, timeout=timeout)
        try:
            for raw in resp:
                line = raw.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line.decode("utf-8"))
                except ValueError:
                    continue
                if item.get("error"):
                    raise OllamaError(item["error"])
                yield item
        finally:
            resp.close()

    # ---------------------------------------------------------- API
    def version(self):
        return self._json("GET", "/api/version").get("version")

    def is_running(self):
        try:
            self.version()
            return True
        except OllamaError:
            return False

    def list_models(self):
        return [m.get("name") or m.get("model") for m in self._json("GET", "/api/tags").get("models", [])]

    def running_models(self):
        try:
            return self._json("GET", "/api/ps").get("models", [])
        except OllamaError:
            return []

    def pull(self, model):
        """Yield progress dicts: {status, digest?, total?, completed?}."""
        return self._stream("/api/pull", {"model": model, "stream": True}, timeout=600)

    def create(self, name, base, parameters, system=None):
        body = {"model": name, "from": base, "parameters": parameters, "stream": True}
        if system:
            body["system"] = system
        return self._stream("/api/create", body, timeout=600)

    def chat(self, model, messages, options=None):
        body = {"model": model, "messages": messages, "stream": True}
        if options:
            body["options"] = options
        return self._stream("/api/chat", body, timeout=600)


def status(client=None):
    client = client or Client()
    binary = find_binary()
    info = {"installed": bool(binary), "binary": binary, "running": False, "version": None,
            "url": client.url, "models": []}
    try:
        info["version"] = client.version()
        info["running"] = True
        info["installed"] = True  # something answers, e.g. a Docker container
        info["models"] = client.list_models()
    except OllamaError:
        pass
    return info


def modelfile(base, parameters, system=None):
    """Equivalent Modelfile text, shown to the user so the setup is reproducible."""
    lines = ["FROM %s" % base]
    for key in sorted(parameters):
        lines.append("PARAMETER %s %s" % (key, parameters[key]))
    if system:
        lines.append('SYSTEM """%s"""' % system)
    return "\n".join(lines) + "\n"


def _has_systemd_unit():
    try:
        return subprocess.call(["systemctl", "cat", "ollama"], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL) == 0
    except OSError:
        return False


def _systemd_active():
    try:
        out = subprocess.run(["systemctl", "is-active", "ollama"], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, universal_newlines=True).stdout.strip()
    except OSError:
        return False
    return out in ("active", "activating")


def start_server():
    """Start the Ollama server in the background. Returns a short description."""
    binary = find_binary()
    if not binary:
        raise OllamaError("Ollama is not installed")
    system = platform.system()
    if system == "Darwin" and binary.endswith(".app"):
        subprocess.Popen(["open", "-a", binary])
        return "opened %s" % binary
    if system == "Linux" and _has_systemd_unit():
        # The official Linux installer sets up an "ollama" systemd service.
        # Starting a second "ollama serve" would fight it for port 11434.
        if _systemd_active():
            return "waiting for the ollama service"
        cmd = ["systemctl", "start", "ollama"]
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            cmd = ["sudo", "-n"] + cmd
        rc = subprocess.call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if rc != 0:
            raise OllamaError("run: sudo systemctl start ollama")
        return "started the ollama service"
    kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
    if system == "Windows":
        kwargs["creationflags"] = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([binary, "serve"], **kwargs)
    return "started %s serve" % binary
