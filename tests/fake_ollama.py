"""A tiny stand-in for the Ollama HTTP API, used by the tests and UI checks."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class FakeOllama:
    def __init__(self, models=None, pull_steps=5, delay=0.0):
        self.models = list(models or [])
        self.pull_steps = pull_steps
        self.delay = delay
        self.requests = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"

            def log_message(self, *args):
                pass

            def _json(self, code, data):
                body = json.dumps(data).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _stream(self, items):
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.end_headers()
                for item in items:
                    self.wfile.write((json.dumps(item) + "\n").encode())
                    self.wfile.flush()
                    if fake.delay:
                        time.sleep(fake.delay)

            def do_GET(self):
                fake.requests.append(("GET", self.path, None))
                if self.path == "/api/version":
                    return self._json(200, {"version": "0.13.2"})
                if self.path == "/api/tags":
                    return self._json(200, {"models": [{"name": m, "model": m} for m in fake.models]})
                if self.path == "/api/ps":
                    return self._json(200, {"models": []})
                return self._json(404, {"error": "not found"})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                fake.requests.append(("POST", self.path, body))
                if self.path == "/api/pull":
                    if body.get("model", "").startswith("missing"):
                        return self._stream([{"error": "pull model manifest: file does not exist"}])
                    total = 1000
                    items = [{"status": "pulling manifest"}]
                    for i in range(fake.pull_steps + 1):
                        items.append({"status": "pulling abc123", "digest": "sha256:abc123", "total": total,
                                      "completed": total * i // fake.pull_steps})
                    items.append({"status": "pulling def456", "digest": "sha256:def456", "total": 10, "completed": 10})
                    items += [{"status": "verifying sha256 digest"}, {"status": "writing manifest"}, {"status": "success"}]
                    fake.models.append(body["model"])
                    return self._stream(items)
                if self.path == "/api/create":
                    if body.get("from") not in fake.models:
                        return self._json(404, {"error": "model '%s' not found" % body.get("from")})
                    fake.models.append(body["model"])
                    return self._stream([{"status": "using existing layer sha256:abc123"},
                                         {"status": "writing manifest"}, {"status": "success"}])
                if self.path == "/api/chat":
                    if body.get("model") not in fake.models:
                        return self._json(404, {"error": "model '%s' not found, try pulling it first" % body.get("model")})
                    last = body["messages"][-1]["content"]
                    words = ("You said: " + last).split(" ")
                    items = [{"message": {"role": "assistant", "content": "", "thinking": "Reading the question."}, "done": False}]
                    items += [{"message": {"role": "assistant", "content": w + " "}, "done": False} for w in words]
                    items.append({"message": {"role": "assistant", "content": ""}, "done": True})
                    return self._stream(items)
                return self._json(404, {"error": "not found"})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.url = "http://127.0.0.1:%d" % self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 11999
    fake = FakeOllama(models=["llama3.2:1b"], pull_steps=40, delay=0.05)
    fake.httpd.server_close()
    fake.httpd = ThreadingHTTPServer(("127.0.0.1", port), fake.httpd.RequestHandlerClass)
    print("fake ollama on", port, flush=True)
    fake.httpd.serve_forever()
