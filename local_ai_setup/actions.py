"""Long-running actions shared by the CLI and the web UI.

Every function reports progress through ``emit(event_dict)`` and never asks
for elevated rights itself: on Linux the official script may call sudo, which
prompts in the terminal; on macOS/Windows the official installer is opened
and the user clicks through it.
"""

import os
import platform
import shutil
import subprocess
import sys
import urllib.request

from . import ollama
from .recommend import custom_model_name, model_parameters

INSTALL_SCRIPT_URL = "https://ollama.com/install.sh"
LINUX_INSTALL_CMD = "curl -fsSL https://ollama.com/install.sh | sh"
DOWNLOADS = {
    "Darwin": ("https://ollama.com/download/Ollama.dmg", "Ollama.dmg"),
    "Windows": ("https://ollama.com/download/OllamaSetup.exe", "OllamaSetup.exe"),
}


def install_plan(system=None):
    """Describe how Ollama will be installed on this OS (shown before asking)."""
    system = system or platform.system()
    if system == "Linux":
        can_prompt = _stdin_is_tty() or _is_root()
        return {"method": "script", "command": LINUX_INSTALL_CMD, "url": INSTALL_SCRIPT_URL,
                "needs_terminal": not _is_root(), "can_run_here": can_prompt and bool(shutil.which("curl"))}
    if system in DOWNLOADS:
        url, name = DOWNLOADS[system]
        return {"method": "installer", "url": url, "file": os.path.join(_downloads_dir(), name),
                "needs_terminal": False, "can_run_here": True}
    return {"method": "manual", "url": "https://ollama.com/download", "needs_terminal": False, "can_run_here": False}


def _is_root():
    return hasattr(os, "geteuid") and os.geteuid() == 0


def _stdin_is_tty():
    try:
        return sys.stdin is not None and sys.stdin.isatty()
    except Exception:
        return False


def _downloads_dir():
    d = os.path.join(os.path.expanduser("~"), "Downloads")
    return d if os.path.isdir(d) else os.path.expanduser("~")


def download(url, dest, emit, chunk=1 << 20):
    req = urllib.request.Request(url, headers={"User-Agent": "local-ai-setup"})
    tmp = dest + ".part"
    with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            buf = resp.read(chunk)
            if not buf:
                break
            out.write(buf)
            done += len(buf)
            emit({"phase": "download", "status": "downloading", "completed": done, "total": total})
    os.replace(tmp, dest)
    return dest


def install_ollama(emit, system=None):
    """Run the official install method. Caller must have asked the user first."""
    system = system or platform.system()
    plan = install_plan(system)
    if plan["method"] == "script":
        if not plan["can_run_here"]:
            raise RuntimeError("run this in a terminal: " + LINUX_INSTALL_CMD)
        emit({"phase": "log", "status": "$ " + LINUX_INSTALL_CMD})
        if plan["needs_terminal"]:
            emit({"phase": "log", "status": "sudo may ask for your password in the terminal where local-ai-setup runs."})
        proc = subprocess.Popen(["sh", "-c", LINUX_INSTALL_CMD], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, stdin=None)
        for raw in proc.stdout:
            line = raw.decode("utf-8", "replace").rstrip()
            if line:
                emit({"phase": "log", "status": line[-300:]})
        if proc.wait() != 0:
            raise RuntimeError("the Ollama install script exited with code %d" % proc.returncode)
        return {"done": True, "opened": None}
    if plan["method"] == "installer":
        emit({"phase": "log", "status": "Downloading " + plan["url"]})
        path = download(plan["url"], plan["file"], emit)
        emit({"phase": "log", "status": "Saved to " + path})
        open_file(path, system)
        emit({"phase": "log", "status": "Installer opened. Finish it, then come back here."})
        return {"done": False, "opened": path}
    raise RuntimeError("automatic install is not supported here, see https://ollama.com/download")


def open_file(path, system=None):
    system = system or platform.system()
    if system == "Windows":
        os.startfile(path)  # noqa: S606 - opens the official installer UI, no elevation
    elif system == "Darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class PullProgress:
    """Aggregate Ollama's per-layer pull events into one percentage."""

    def __init__(self):
        self.layers = {}
        self.status = ""

    def update(self, event):
        self.status = event.get("status", self.status)
        digest = event.get("digest")
        if digest and event.get("total"):
            self.layers[digest] = (int(event.get("completed") or 0), int(event["total"]))
        completed = sum(c for c, _ in self.layers.values())
        total = sum(t for _, t in self.layers.values())
        return {"phase": "pull", "status": self.status, "completed": completed, "total": total}


def pull_and_configure(rec, emit, client=None, system_prompt=None):
    """Pull ``rec['tag']`` then create a tuned copy with num_ctx/num_gpu set.

    Returns the name of the model to use.
    """
    client = client or ollama.Client()
    tag = rec["tag"]
    progress = PullProgress()
    emit({"phase": "pull", "status": "pulling " + tag, "completed": 0, "total": 0})
    for event in client.pull(tag):
        emit(progress.update(event))
    params = model_parameters(rec)
    name = custom_model_name(tag)
    emit({"phase": "create", "status": "creating %s (%s)" % (name, ", ".join("%s=%s" % kv for kv in sorted(params.items())))})
    for event in client.create(name, tag, params, system=system_prompt):
        emit({"phase": "create", "status": event.get("status", "")})
    emit({"phase": "done", "status": "ready", "model": name,
          "modelfile": ollama.modelfile(tag, params, system_prompt)})
    return name
