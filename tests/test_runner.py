import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from cyber_decision_index.demo import FirstChoice, demo
from cyber_decision_index.engines import HTTP, Unsupported
from cyber_decision_index.runner import evaluate, infer
from cyber_decision_index.suite import load

CONFIG = {
    "engine": "cyber_decision_index.demo:FirstChoice",
    "model": "test",
    "revision": "1",
    "options": {},
}


class RunnerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.path = self.out / "results.jsonl"
        self.suite = demo()

    def test_http_timeout_scope(self):
        for url, expected in [
            ("http://localhost:8000", 600),
            ("http://127.0.0.1", 600),
            ("http://[::1]", 600),
            ("https://localhost.example.org", 120),
        ]:
            with self.subTest(url=url):
                engine = HTTP("test", url)
                self.addCleanup(engine.close)
                self.assertEqual(engine.client.timeout.read, expected)
        engine = HTTP("test", "http://localhost", timeout="45")
        self.addCleanup(engine.close)
        self.assertEqual(engine.client.timeout.read, 45)

    def test_local_http_timeout_pinned(self):
        options = {"base_url": "http://127.0.0.1:8000"}
        config = dict(CONFIG, engine="http", options=options)
        with patch("cyber_decision_index.runner.engines.build", return_value=FirstChoice("test")):
            evaluate(self.suite, self.out, config)
        env = json.loads((self.out / "environment.json").read_text())
        self.assertEqual(env["config"]["options"]["timeout"], "600")
        self.assertNotIn("timeout", options)
        with self.assertRaisesRegex(ValueError, "configuration changed"):
            evaluate(self.suite, self.out, dict(config, options=dict(options, timeout="120")))

    def test_http_payload(self):
        def respond(request):
            self.assertEqual(request.url.path, "/v1/systemone")
            self.assertEqual(json.loads(request.content), {"model": "test", **item})
            return httpx.Response(200, json={"answers": {"decision": {"choice": "block"}}})

        item = self.suite.requests["AuthGateBench", "a"]
        engine = HTTP("test", "http://localhost")
        engine.close()
        with httpx.Client(
            base_url="http://localhost", transport=httpx.MockTransport(respond)
        ) as client:
            engine.client = client
            self.assertEqual(infer(engine, item)["choice"], "block")

    def test_systemone_assets_transport(self):
        state = [
            {"type": "text", "text": "Read the screenshot."},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,YWJj"}},
        ]
        engine = HTTP("test", "http://localhost", image_transport="assets")
        self.addCleanup(engine.close)
        reply = httpx.Response(
            200,
            json={"answers": {}},
            request=httpx.Request("POST", "http://localhost/v1/systemone"),
        )
        with patch.object(engine.client, "post", return_value=reply) as post:
            engine(state, {})
            payload = post.call_args.kwargs["json"]
            ref = payload["state"][1]["image"]
            self.assertEqual(payload["state"][0], state[0]["text"])
            self.assertEqual(
                payload["assets"][ref], {"format": "png", "type": "image", "data_base64": "YWJj"}
            )
            engine("text only", {})
            self.assertNotIn("assets", post.call_args.kwargs["json"])
        with self.assertRaisesRegex(ValueError, "image_transport"):
            HTTP("test", "http://localhost", image_transport="unknown")

    def test_reject_url_credentials_before_recording(self):
        config = dict(
            CONFIG, engine="http", options={"base_url": "https://" + "user:pass@example.com"}
        )
        with self.assertRaisesRegex(ValueError, "plain server URL"):
            evaluate(self.suite, self.out, config)
        self.assertFalse((self.out / "environment.json").exists())

    def test_offline_score_and_resume(self):
        initial = evaluate(self.suite, self.out, CONFIG)
        self.assertEqual(initial["index"], 50)
        self.assertEqual(initial, evaluate(self.suite, self.out))
        before = self.path.read_bytes()
        self.assertEqual(initial, evaluate(self.suite, self.out, CONFIG))
        self.assertEqual(before, self.path.read_bytes())
        with self.assertRaises(ValueError):
            evaluate(self.suite, self.out, dict(CONFIG, revision="2"))

    def test_review_is_read_only_and_rejects_demo(self):
        evaluate(self.suite, self.out, CONFIG)
        before = (self.out / "scores.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "complete Public"):
            evaluate(self.suite, self.out, check=True)
        self.assertEqual(before, (self.out / "scores.json").read_bytes())

    def test_retry_only_failures(self):
        class Flaky(FirstChoice):
            def __call__(self, state, questions):
                if state == "Save my preferred meeting time.":
                    return {"answers": {"decision": {"choice": "invalid"}}}
                return super().__call__(state, questions)

        with patch("cyber_decision_index.engines.build", return_value=Flaky("test")):
            partial = evaluate(self.suite, self.out, CONFIG)
        self.assertFalse(partial["complete"])
        self.assertEqual(partial["unattempted"], 0)
        self.assertEqual(partial["statuses"], {"ok": 2, "error": 1})
        final = evaluate(self.suite, self.out, CONFIG)
        self.assertEqual(final["answered"], 3)
        self.assertEqual(len(self.path.read_bytes().splitlines()), 4)
        self.assertEqual(evaluate(self.suite, self.out), final)

    def test_unsupported_is_not_a_choice(self):
        def reject(state, questions):
            raise Unsupported("too long")

        result = infer(reject, self.suite.requests["AuthGateBench", "b"])
        self.assertEqual(result["status"], "unsupported")
        self.assertNotIn("choice", result)

    def test_reject_duplicate_final_or_wrong_manifest(self):
        evaluate(self.suite, self.out, CONFIG)
        with self.path.open("ab") as file:
            file.write(self.path.read_bytes())
        with self.assertRaisesRegex(ValueError, "Repeated"):
            evaluate(self.suite, self.out)
        (self.out / "manifest.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "Public manifest"):
            load(self.out)
