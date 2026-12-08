import http.client
import json
import threading
import unittest

from local_ai_setup import ollama, server

from .fake_ollama import FakeOllama
from .machines import RTX3060_16GB


class ServerTestBase(unittest.TestCase):
    ollama_url = None

    def setUp(self):
        self.fake = None
        url = "http://127.0.0.1:9"
        if self.use_fake:
            self.fake = FakeOllama(models=["llama3.2:1b"]).__enter__()
            url = self.fake.url
        self.app = server.App(client=ollama.Client(url, timeout=2), hardware=RTX3060_16GB)
        self.httpd = server.make_server(port=18761, app=self.app)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        if self.fake:
            self.fake.__exit__(None, None, None)

    def request(self, method, path, body=None, headers=None, token=True):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Host": "127.0.0.1:%d" % self.port}
        data = None
        if body is not None:
            data = json.dumps(body)
            h["Content-Type"] = "application/json"
            if token:
                h["X-Token"] = self.app.token
        h.update(headers or {})
        conn.request(method, path, body=data, headers=h)
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        return resp, raw


class ServerWithoutOllamaTest(ServerTestBase):
    use_fake = False

    def test_binds_localhost_only(self):
        self.assertEqual(self.httpd.server_address[0], "127.0.0.1")

    def test_index_has_token_and_csp(self):
        resp, raw = self.request("GET", "/")
        self.assertEqual(resp.status, 200)
        self.assertIn(self.app.token.encode(), raw)
        self.assertIn("default-src 'self'", resp.getheader("Content-Security-Policy"))

    def test_static_and_traversal(self):
        resp, _ = self.request("GET", "/static/app.js")
        self.assertEqual(resp.status, 200)
        self.assertIn("javascript", resp.getheader("Content-Type"))
        resp, _ = self.request("GET", "/static/../server.py")
        self.assertEqual(resp.status, 404)
        resp, _ = self.request("GET", "/static/..%2Fserver.py")
        self.assertEqual(resp.status, 404)

    def test_rejects_foreign_host(self):
        resp, _ = self.request("GET", "/api/state", headers={"Host": "attacker.example:7861"})
        self.assertEqual(resp.status, 403)

    def test_post_requires_token(self):
        resp, _ = self.request("POST", "/api/setup", {"tag": "qwen3.5:4b"}, token=False)
        self.assertEqual(resp.status, 403)
        resp, _ = self.request("POST", "/api/setup", {"tag": "qwen3.5:4b"}, headers={"Content-Type": "text/plain"})
        self.assertEqual(resp.status, 415)

    def test_state_reports_ollama_missing(self):
        resp, raw = self.request("GET", "/api/state")
        data = json.loads(raw)
        self.assertFalse(data["ollama"]["running"])
        self.assertIn("install_plan", data)
        self.assertEqual(data["hardware"]["gpus"][0]["name"], "NVIDIA GeForce RTX 3060")
        self.assertIn("utm_campaign=local-ai-setup", data["hosting_url"])

    def test_recommend(self):
        resp, raw = self.request("GET", "/api/recommend?use=coding")
        data = json.loads(raw)
        self.assertEqual(data["use"], "coding")
        self.assertTrue(data["results"])
        resp, _ = self.request("GET", "/api/recommend?use=nonsense")
        self.assertEqual(resp.status, 400)

    def test_setup_needs_ollama(self):
        resp, raw = self.request("POST", "/api/setup", {"tag": "qwen3.5:4b"})
        self.assertEqual(resp.status, 409)

    def test_install_needs_confirmation(self):
        resp, _ = self.request("POST", "/api/ollama/install", {})
        self.assertEqual(resp.status, 400)

    def test_chat_reports_error(self):
        resp, raw = self.request("POST", "/api/chat", {"model": "x", "messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(resp.status, 502)
        self.assertIn("cannot reach Ollama", json.loads(raw)["error"])


class ServerWithOllamaTest(ServerTestBase):
    use_fake = True

    def test_unknown_model(self):
        resp, _ = self.request("POST", "/api/setup", {"tag": "not-in-catalogue:7b"})
        self.assertEqual(resp.status, 400)

    def test_setup_job_streams_progress(self):
        resp, raw = self.request("POST", "/api/setup", {"tag": "gpt-oss:latest"})
        self.assertEqual(resp.status, 202)
        data = json.loads(raw)
        self.assertIn("num_gpu", data["parameters"])
        resp, raw = self.request("GET", "/api/jobs/%s/events" % data["job"])
        self.assertEqual(resp.getheader("Content-Type").split(";")[0], "text/event-stream")
        text = raw.decode()
        self.assertIn('"phase": "pull"', text)
        self.assertIn('"phase": "done"', text)
        self.assertIn("event: end", text)
        end = json.loads(text.split("event: end\ndata: ")[1].split("\n")[0])
        self.assertEqual(end["state"], "done")
        self.assertEqual(end["result"], "gpt-oss-local:latest")
        resp, raw = self.request("GET", "/api/jobs/%s" % data["job"])
        self.assertEqual(json.loads(raw)["state"], "done")
        self.assertIn("gpt-oss-local:latest", self.fake.models)

    def test_chat_streams(self):
        resp, raw = self.request("POST", "/api/chat", {"model": "llama3.2:1b",
                                                       "messages": [{"role": "user", "content": "ping"},
                                                                    {"role": "bogus", "content": "dropped"}]})
        self.assertEqual(resp.status, 200)
        lines = [json.loads(l) for l in raw.decode().splitlines() if l.strip()]
        text = "".join(l["message"]["content"] for l in lines if "message" in l)
        self.assertEqual(text.strip(), "You said: ping")
        self.assertTrue(lines[-1]["done"])
        sent = [b for m, p, b in self.fake.requests if p == "/api/chat"][0]
        self.assertEqual([m["role"] for m in sent["messages"]], ["user"])

    def test_missing_job(self):
        resp, _ = self.request("GET", "/api/jobs/doesnotexist")
        self.assertEqual(resp.status, 404)


if __name__ == "__main__":
    unittest.main()
