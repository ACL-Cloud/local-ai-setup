import contextlib
import io
import json
import os
import tempfile
import unittest

from local_ai_setup import cli

from .machines import M3PRO_18GB


class CliTest(unittest.TestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(list(argv))
        return code, out.getvalue()

    def test_detect_json(self):
        code, out = self.run_cli("--detect")
        self.assertEqual(code, 0)
        self.assertIn("cpu", json.loads(out))

    def test_recommend_table_from_saved_hardware(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(M3PRO_18GB, fh)
        try:
            code, out = self.run_cli("--recommend", "--hardware", fh.name)
            self.assertEqual(code, 0)
            self.assertIn("Apple M3 Pro", out)
            self.assertIn("runs fully on GPU", out)
            self.assertIn("Best pick: gemma4:latest", out)
            code, out = self.run_cli("--recommend", "--json", "--use", "coding", "--hardware", fh.name)
            self.assertEqual(json.loads(out)["use"], "coding")
        finally:
            os.unlink(fh.name)

    def test_help_has_hosting_link(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            cli.main(["--help"])
        self.assertIn("aclclouds.com/en/vps/llm?utm_source=github&utm_campaign=local-ai-setup", out.getvalue())

    def test_unknown_model(self):
        args = cli.build_parser().parse_args(["--install", "nope:1b", "--yes"])
        lines = []
        self.assertEqual(cli.cmd_install(args, out=lines.append), 2)

    def test_ask(self):
        self.assertTrue(cli.ask("ok?", True, out=lambda *_: None))
        self.assertFalse(cli.ask("ok?", False, inp=lambda _: "n"))
        self.assertTrue(cli.ask("ok?", False, inp=lambda _: "oui"))


if __name__ == "__main__":
    unittest.main()
