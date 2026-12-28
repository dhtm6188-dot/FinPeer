from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from finpeer.claim_demo import demo
from finpeer.claim_provider import custom_provider, NoRedirect
from finpeer.claim_review import main, prepare, predict

CONFIG = dict(FINPEER_BASE_URL="https://gateway.example/v1/", FINPEER_MODEL="org/reader-v1",
              FINPEER_INPUT_CNY_PER_M="1.25", FINPEER_OUTPUT_CNY_PER_M="4",
              FINPEER_API_KEY="mock-value")


def reply(model):
    return {"model": model, "usage": {"prompt_tokens": 42, "completion_tokens": 5},
            "choices": [{"message": {"content": '{"answers":["D","U"]}'}}]}


@patch.dict(os.environ, CONFIG, clear=True)
class ProviderTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.log = Path(directory.name)/"request.jsonl"
        self.plan = prepare(demo(), "2031-03-31")
        self.args = dict(cloud=True, budget=1000000, log=self.log)

    def cli(self, *args):
        text = StringIO()
        with redirect_stdout(text), patch("sys.argv", ["review", *args]):
            main()
        return text.getvalue()

    @patch("urllib.request.build_opener")
    def test_offline(self, opener):
        text = self.cli("demo")
        path = Path(__file__).resolve().parents[1]/"docs"/"api-demo.md"
        self.assertEqual(text, path.read_text(encoding="utf-8"))
        self.assertIn("99/125", text)
        self.assertIn("108/125", text)
        self.assertIn("Demo Factory", self.cli("run", "--sample"))
        opener.assert_not_called()

    @patch("urllib.request.build_opener")
    def test_custom_end_to_end(self, opener):
        opener.return_value.open.return_value = BytesIO(json.dumps(reply(CONFIG["FINPEER_MODEL"])).encode())
        text = self.cli("run", "--model", "custom", "--sample", "--allow-cloud", "--budget-cny",
                        "1", "--ledger", str(self.log))
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://gateway.example/v1/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer mock-value")
        body = json.loads(request.data)
        self.assertEqual(body["model"], CONFIG["FINPEER_MODEL"])
        self.assertIs(opener.call_args.args[0], NoRedirect)
        self.assertNotIn("Demo Factory", request.data.decode())
        self.assertNotIn("500.00", request.data.decode())
        self.assertNotIn("mock-value", text + self.log.read_text() + request.data.decode())
        self.assertIn("Direction conflict", text)
        self.assertNotIn("thinking", body)

    @patch("urllib.request.build_opener")
    def test_separate_credentials_and_custom_pricing(self, opener):
        os.environ["OPENAI_API_KEY"] = "preset-only"
        del os.environ["FINPEER_API_KEY"]
        with self.assertRaisesRegex(ValueError, "FINPEER_API_KEY"):
            predict(self.plan, "custom", **self.args)
        for name in ["FINPEER_OUTPUT_CNY_PER_M", "FINPEER_INPUT_CNY_PER_M"]:
            for invalid in ("", "0", "-1", "NaN", "inf", "bad"):
                with patch.dict(os.environ, {name: invalid}), self.assertRaises(ValueError):
                    custom_provider()
        self.assertFalse(self.log.exists())
        opener.assert_not_called()

    def test_require_https_base(self):
        for url in ("http://host/v1", "https://" + "x:y@host", "https://host?token=test",
                    "https://host/#x", "https://host/v1/chat/completions", "https://host:bad"):
            with patch.dict(os.environ, FINPEER_BASE_URL=url), self.assertRaises(ValueError):
                custom_provider()

    @patch("urllib.request.build_opener")
    def test_consent_and_cap(self, opener):
        for values in (dict(cloud=False), dict(budget=1), dict(log=None)):
            with self.assertRaises(ValueError):
                predict(self.plan, "custom", **{**self.args, **values})
        self.assertFalse(self.log.exists())
        opener.assert_not_called()

    def test_reject_bad_response(self):
        for n, bad in enumerate([reply("wrong"), dict(reply(CONFIG["FINPEER_MODEL"]),
                               usage={"prompt_tokens": 2, "completion_tokens": -1})]):
            with self.assertRaises(ValueError):
                predict(self.plan, "custom", send=lambda _: bad,
                        **{**self.args, "log": self.log.with_name(str(n))})

    def test_preset_isolation(self):
        os.environ["DEEPSEEK_API_KEY"] = "preset-only"
        with patch("urllib.request.build_opener") as opener:
            opener.return_value.open.return_value = BytesIO(json.dumps(reply("deepseek-flash")).encode())
            predict(self.plan, "deepseek-flash", **self.args)
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, "https://api.deepseek.com/chat/completions")
            self.assertEqual(request.get_header("Authorization"), "Bearer preset-only")
            self.assertEqual(json.loads(request.data)["thinking"], {"type": "disabled"})

    def test_run_records(self):
        path = self.log.with_name("records.json")
        path.write_text(json.dumps(demo()), encoding="utf-8")
        result = self.cli("run", "--records", str(path), "--as-of", "2031-03-31", "--format", "json")
        self.assertEqual(len(json.loads(result)), 2)
