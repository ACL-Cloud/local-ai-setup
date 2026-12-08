"""Local web UI. Binds to 127.0.0.1 only.

Protection against other web pages talking to this server:
* the Host header must be 127.0.0.1/localhost (blocks DNS rebinding);
* every POST needs the per-run token embedded in the page and a JSON body
  (a cross-site form cannot set either).
"""

import errno
import json
import os
import secrets
import socket
import sys
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import HOSTING_URL, PROJECT_URL, __version__, actions, catalog, detect, ollama, recommend

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
                 ".ico": "image/x-icon"}
DEFAULT_PORT = 7861
MAX_BODY = 1 << 20


class Job:
    def __init__(self, kind):
        self.id = uuid.uuid4().hex[:12]
        self.kind = kind
        self.state = "running"
        self.events = []
        self.result = None
        self.error = None
        self.version = 0
        self.next_seq = 0
        self.cond = threading.Condition()

    def emit(self, event):
        with self.cond:
            # Keep the list short: consecutive progress events replace each other.
            if self.events and event.get("phase") in ("pull", "download") and \
                    self.events[-1].get("phase") == event.get("phase") and \
                    self.events[-1].get("status") == event.get("status"):
                self.events[-1] = dict(event, seq=self.events[-1]["seq"])
            else:
                self.events.append(dict(event, seq=self.next_seq))
                self.next_seq += 1
                if len(self.events) > 500:
                    self.events = self.events[-500:]
            self.version += 1
            self.cond.notify_all()

    def finish(self, result=None, error=None):
        with self.cond:
            self.state = "error" if error else "done"
            self.result = result
            self.error = error
            self.version += 1
            self.cond.notify_all()

    def snapshot(self):
        with self.cond:
            return {"id": self.id, "kind": self.kind, "state": self.state, "result": self.result,
                    "error": self.error, "events": list(self.events[-50:])}


class App:
    """State shared by request handlers."""

    def __init__(self, client=None, hardware=None):
        self.token = secrets.token_urlsafe(24)
        self.client = client or ollama.Client()
        self._hardware = hardware
        self._fixed_hardware = hardware is not None
        self.jobs = {}
        self.lock = threading.Lock()

    def hardware(self, refresh=False):
        if self._fixed_hardware:
            return self._hardware
        if refresh or self._hardware is None:
            self._hardware = detect.detect()
        return self._hardware

    def start_job(self, kind, fn):
        job = Job(kind)
        with self.lock:
            self.jobs[job.id] = job

        def runner():
            try:
                job.finish(result=fn(job.emit))
            except Exception as exc:  # reported to the UI, not raised
                job.finish(error=str(exc) or exc.__class__.__name__)

        threading.Thread(target=runner, daemon=True).start()
        return job


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        server_version = "local-ai-setup/" + __version__
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):  # quiet by default
            if os.environ.get("LOCAL_AI_SETUP_DEBUG"):
                BaseHTTPRequestHandler.log_message(self, fmt, *args)

        # ------------------------------------------------ helpers
        def _host_ok(self):
            host = (self.headers.get("Host") or "").lower()
            name = host.rsplit(":", 1)[0] if not host.startswith("[") else host.split("]")[0] + "]"
            return name in ("127.0.0.1", "localhost", "[::1]")

        def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode("utf-8")
            elif isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _error(self, code, message):
            self._send(code, {"error": message})

        def _body(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                raise ValueError("body too large")
            raw = self.rfile.read(length) if length else b"{}"
            data = json.loads(raw.decode("utf-8") or "{}")
            if not isinstance(data, dict):
                raise ValueError("expected a JSON object")
            return data

        def _start_stream(self, ctype):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()

        def _chunk(self, data):
            if isinstance(data, str):
                data = data.encode("utf-8")
            if data:
                self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))
                self.wfile.flush()

        def _end_chunks(self):
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()

        # ------------------------------------------------ routing
        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            if not self._host_ok():
                return self._error(403, "bad host")
            url = urlparse(self.path)
            path = url.path
            query = parse_qs(url.query)
            try:
                if path in ("/", "/index.html"):
                    return self._index()
                if path.startswith("/static/"):
                    return self._static(path[len("/static/"):])
                if path == "/api/state":
                    return self._send(200, self._state(refresh=query.get("refresh") == ["1"]))
                if path == "/api/recommend":
                    use = (query.get("use") or ["chat"])[0]
                    if use not in catalog.USES and use != "all":
                        return self._error(400, "unknown use")
                    return self._send(200, recommend.recommend(app.hardware(), use=use))
                if path.startswith("/api/jobs/"):
                    rest = path[len("/api/jobs/"):]
                    job_id, _, tail = rest.partition("/")
                    job = app.jobs.get(job_id)
                    if not job:
                        return self._error(404, "no such job")
                    if tail == "events":
                        return self._sse(job)
                    return self._send(200, job.snapshot())
                if path == "/favicon.ico":
                    return self._static("favicon.svg")
            except (BrokenPipeError, ConnectionResetError):
                return None
            return self._error(404, "not found")

        def do_POST(self):
            if not self._host_ok():
                return self._error(403, "bad host")
            if self.headers.get("X-Token") != app.token:
                return self._error(403, "missing or bad token")
            if "application/json" not in (self.headers.get("Content-Type") or ""):
                return self._error(415, "JSON only")
            try:
                body = self._body()
            except ValueError as exc:
                return self._error(400, str(exc))
            path = urlparse(self.path).path
            try:
                if path == "/api/ollama/install":
                    if body.get("confirm") is not True:
                        return self._error(400, "confirmation required")
                    job = app.start_job("install", actions.install_ollama)
                    return self._send(202, {"job": job.id})
                if path == "/api/ollama/start":
                    try:
                        msg = ollama.start_server()
                    except (ollama.OllamaError, OSError) as exc:
                        return self._error(409, str(exc))
                    for _ in range(20):
                        if app.client.is_running():
                            break
                        time.sleep(0.25)
                    return self._send(200, {"message": msg, "ollama": ollama.status(app.client)})
                if path == "/api/setup":
                    return self._setup(body)
                if path == "/api/chat":
                    return self._chat(body)
            except (BrokenPipeError, ConnectionResetError):
                return None
            return self._error(404, "not found")

        # ------------------------------------------------ pages
        def _index(self):
            with open(os.path.join(STATIC_DIR, "index.html"), "r", encoding="utf-8") as fh:
                html = fh.read()
            html = html.replace("__TOKEN__", app.token).replace("__VERSION__", __version__)
            csp = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                   "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self._send(200, html, CONTENT_TYPES[".html"], {"Content-Security-Policy": csp})

        def _static(self, name):
            name = os.path.normpath(name).replace("\\", "/")
            if name.startswith("..") or name.startswith("/"):
                return self._error(404, "not found")
            full = os.path.join(STATIC_DIR, name)
            if not os.path.isfile(full):
                return self._error(404, "not found")
            ext = os.path.splitext(full)[1]
            with open(full, "rb") as fh:
                self._send(200, fh.read(), CONTENT_TYPES.get(ext, "application/octet-stream"))

        def _state(self, refresh=False):
            return {
                "version": __version__,
                "hardware": app.hardware(refresh),
                "ollama": ollama.status(app.client),
                "install_plan": actions.install_plan(),
                "catalog_updated": catalog.last_updated(),
                "project_url": PROJECT_URL,
                "hosting_url": HOSTING_URL,
            }

        def _setup(self, body):
            tag = catalog.normalize_tag(body.get("tag"))
            model = catalog.get(tag)
            if not model:
                return self._error(400, "model not in catalogue")
            if not app.client.is_running():
                return self._error(409, "Ollama is not running")
            rec = recommend.evaluate(model, app.hardware())
            if body.get("num_ctx"):
                try:
                    rec["num_ctx"] = max(recommend.MIN_CTX, min(int(body["num_ctx"]), model["max_ctx"]))
                except (TypeError, ValueError):
                    return self._error(400, "num_ctx must be a number")
            job = app.start_job("setup", lambda emit: actions.pull_and_configure(rec, emit, app.client))
            return self._send(202, {"job": job.id, "parameters": recommend.model_parameters(rec)})

        def _sse(self, job):
            self._start_stream("text/event-stream; charset=utf-8")
            seen_version = -1
            last_payload = {}
            while True:
                with job.cond:
                    job.cond.wait_for(lambda: job.version != seen_version or job.state != "running", timeout=10)
                    events = list(job.events)
                    state = job.state
                    seen_version = job.version
                wrote = False
                for e in events:
                    payload = json.dumps(e)
                    if last_payload.get(e["seq"]) != payload:
                        self._chunk("data: %s\n\n" % payload)
                        last_payload[e["seq"]] = payload
                        wrote = True
                if state != "running":
                    final = job.snapshot()
                    final.pop("events", None)
                    self._chunk("event: end\ndata: %s\n\n" % json.dumps(final))
                    self._end_chunks()
                    return
                if not wrote:
                    self._chunk(": keep-alive\n\n")
                time.sleep(0.15)  # coalesce fast progress updates

        def _chat(self, body):
            model = body.get("model")
            messages = body.get("messages")
            if not isinstance(model, str) or not model or not isinstance(messages, list):
                return self._error(400, "model and messages are required")
            clean = []
            for m in messages[-40:]:
                if isinstance(m, dict) and m.get("role") in ("user", "assistant", "system") \
                        and isinstance(m.get("content"), str):
                    clean.append({"role": m["role"], "content": m["content"][:20000]})
            try:
                stream = app.client.chat(model, clean)
                first = next(stream, None)
            except ollama.OllamaError as exc:
                return self._error(502, str(exc))
            self._start_stream("application/x-ndjson; charset=utf-8")
            try:
                if first is not None:
                    self._chunk(json.dumps(first) + "\n")
                for item in stream:
                    self._chunk(json.dumps(item) + "\n")
            except ollama.OllamaError as exc:
                self._chunk(json.dumps({"error": str(exc)}) + "\n")
            except (BrokenPipeError, ConnectionResetError):
                return
            self._end_chunks()

    return Handler


def find_port(preferred=DEFAULT_PORT, host="127.0.0.1", tries=20):
    for port in range(preferred, preferred + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if os.name != "nt":
                # same as the HTTP server: a port left in TIME_WAIT by a previous run is free
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                return port
            except OSError as exc:
                if exc.errno not in (errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", -1), errno.EACCES):
                    raise
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return s.getsockname()[1]


def make_server(port=None, app=None, hardware=None):
    app = app or App(hardware=hardware)
    port = find_port(port or DEFAULT_PORT)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app))
    httpd.daemon_threads = True
    httpd.app = app
    return httpd


def serve(port=None, open_browser=True, out=None, hardware=None):
    write = out or print

    def out(msg):  # noqa: F811 - flush so the URL shows up even when piped
        write(msg)
        sys.stdout.flush()

    httpd = make_server(port, hardware=hardware)
    url = "http://127.0.0.1:%d/" % httpd.server_address[1]
    out("local-ai-setup %s is running at %s" % (__version__, url))
    out("Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        out("\nStopped.")
    finally:
        httpd.server_close()
    return 0
