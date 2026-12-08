import unittest

from local_ai_setup import actions, ollama
from local_ai_setup.recommend import evaluate
from local_ai_setup import catalog

from .fake_ollama import FakeOllama
from .machines import RTX3060_16GB


class BaseUrlTest(unittest.TestCase):
    def test_default(self):
        self.assertEqual(ollama.base_url({}), "http://127.0.0.1:11434")

    def test_variants(self):
        self.assertEqual(ollama.base_url({"OLLAMA_HOST": "0.0.0.0"}), "http://127.0.0.1:11434")
        self.assertEqual(ollama.base_url({"OLLAMA_HOST": "0.0.0.0:8080"}), "http://127.0.0.1:8080")
        self.assertEqual(ollama.base_url({"OLLAMA_HOST": "http://10.0.0.5:11434/"}), "http://10.0.0.5:11434")
        self.assertEqual(ollama.base_url({"OLLAMA_HOST": "https://ai.example.com"}), "https://ai.example.com:443")


class ModelfileTest(unittest.TestCase):
    def test_modelfile(self):
        text = ollama.modelfile("gpt-oss:latest", {"num_ctx": 16384, "num_gpu": 16})
        self.assertEqual(text, "FROM gpt-oss:latest\nPARAMETER num_ctx 16384\nPARAMETER num_gpu 16\n")


class PullProgressTest(unittest.TestCase):
    def test_aggregates_layers(self):
        p = actions.PullProgress()
        p.update({"status": "pulling manifest"})
        p.update({"status": "pulling a", "digest": "a", "total": 100, "completed": 50})
        ev = p.update({"status": "pulling b", "digest": "b", "total": 300, "completed": 0})
        self.assertEqual((ev["completed"], ev["total"]), (50, 400))
        ev = p.update({"status": "pulling a", "digest": "a", "total": 100, "completed": 100})
        self.assertEqual(ev["completed"], 100)


class ClientTest(unittest.TestCase):
    def test_not_running(self):
        client = ollama.Client("http://127.0.0.1:9", timeout=1)
        self.assertFalse(client.is_running())
        st = ollama.status(client)
        self.assertFalse(st["running"])
        with self.assertRaises(ollama.OllamaError):
            list(client.pull("x:1"))

    def test_status_and_setup_flow(self):
        with FakeOllama(models=["llama3.2:1b"]) as fake:
            client = ollama.Client(fake.url)
            st = ollama.status(client)
            self.assertTrue(st["running"])
            self.assertEqual(st["version"], "0.13.2")
            self.assertEqual(st["models"], ["llama3.2:1b"])

            rec = evaluate(catalog.get("gpt-oss:latest"), RTX3060_16GB)
            events = []
            name = actions.pull_and_configure(rec, events.append, client)
            self.assertEqual(name, "gpt-oss-local:latest")
            pulls = [e for e in events if e["phase"] == "pull" and e.get("total")]
            self.assertEqual(pulls[-1]["completed"], pulls[-1]["total"])
            self.assertEqual(events[-1]["phase"], "done")
            self.assertIn("PARAMETER num_gpu", events[-1]["modelfile"])

            create = [b for m, p, b in fake.requests if p == "/api/create"][0]
            self.assertEqual(create["from"], "gpt-oss:latest")
            self.assertEqual(create["model"], "gpt-oss-local:latest")
            self.assertEqual(create["parameters"], {"num_ctx": rec["num_ctx"], "num_gpu": rec["num_gpu"]})

            chunks = list(client.chat(name, [{"role": "user", "content": "hi there"}]))
            text = "".join(c["message"]["content"] for c in chunks)
            self.assertEqual(text.strip(), "You said: hi there")

    def test_pull_error_is_raised(self):
        with FakeOllama() as fake:
            client = ollama.Client(fake.url)
            with self.assertRaises(ollama.OllamaError) as ctx:
                list(client.pull("missing:1b"))
            self.assertIn("does not exist", str(ctx.exception))

    def test_http_error_message(self):
        with FakeOllama() as fake:
            client = ollama.Client(fake.url)
            with self.assertRaises(ollama.OllamaError) as ctx:
                list(client.chat("nope:1b", [{"role": "user", "content": "x"}]))
            self.assertIn("not found", str(ctx.exception))


class InstallPlanTest(unittest.TestCase):
    def test_plans(self):
        self.assertEqual(actions.install_plan("Linux")["command"], "curl -fsSL https://ollama.com/install.sh | sh")
        mac = actions.install_plan("Darwin")
        self.assertEqual(mac["url"], "https://ollama.com/download/Ollama.dmg")
        win = actions.install_plan("Windows")
        self.assertEqual(win["url"], "https://ollama.com/download/OllamaSetup.exe")
        self.assertTrue(win["file"].endswith("OllamaSetup.exe"))
        self.assertEqual(actions.install_plan("Plan9")["method"], "manual")


if __name__ == "__main__":
    unittest.main()


class StartServerSystemdTest(unittest.TestCase):
    """On Linux with the official systemd service, never spawn a second server."""

    def test_uses_systemd_service_when_present(self):
        from unittest import mock
        from local_ai_setup import ollama as mod
        with mock.patch.object(mod, "find_binary", return_value="/usr/local/bin/ollama"), \
             mock.patch.object(mod.platform, "system", return_value="Linux"), \
             mock.patch.object(mod, "_has_systemd_unit", return_value=True), \
             mock.patch.object(mod, "_systemd_active", return_value=False), \
             mock.patch.object(mod.os, "geteuid", return_value=0, create=True), \
             mock.patch.object(mod.subprocess, "call", return_value=0) as call, \
             mock.patch.object(mod.subprocess, "Popen") as popen:
            self.assertEqual(mod.start_server(), "started the ollama service")
            call.assert_called_once()
            self.assertEqual(call.call_args[0][0], ["systemctl", "start", "ollama"])
            popen.assert_not_called()

    def test_waits_when_service_already_starting(self):
        from unittest import mock
        from local_ai_setup import ollama as mod
        with mock.patch.object(mod, "find_binary", return_value="/usr/local/bin/ollama"), \
             mock.patch.object(mod.platform, "system", return_value="Linux"), \
             mock.patch.object(mod, "_has_systemd_unit", return_value=True), \
             mock.patch.object(mod, "_systemd_active", return_value=True), \
             mock.patch.object(mod.subprocess, "Popen") as popen:
            self.assertEqual(mod.start_server(), "waiting for the ollama service")
            popen.assert_not_called()
