import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from test_approval import review_keys

from cyber_decision_index.demo import FirstChoice, demo
from cyber_decision_index.engines import HTTP, Rejected
from cyber_decision_index.failures import classify, safety_count
from cyber_decision_index.review import agreement, approve, review, sample
from cyber_decision_index.runner import evaluate, infer
from cyber_decision_index.suite import load

CONFIG = {
    "engine": "cyber_decision_index.demo:FirstChoice",
    "model": "smoke",
    "revision": "abc",
    "options": {},
    "profile": json.loads(
        (Path(__file__).parents[1] / "submissions/profile.example.json").read_text()
    ),
}


class ReviewTests(unittest.TestCase):
    def test_attribution(self):
        error = {"error": {"message": "Input blocked: Google policy (prohibited_content)"}}
        self.assertEqual(classify(400, error, openrouter=True), "google_content_policy")
        self.assertEqual(classify(400, {"code": "DataInspectionFailed"}), "dashscope_inspection")
        block = {"error": {"message": "Request blocked: prompt injection patterns detected"}}
        self.assertEqual(classify(403, block, openrouter=True), "openrouter_guardrail")
        self.assertIsNone(classify(403, block))
        self.assertIsNone(classify(403, {"error": {"message": "Budget limit"}}, openrouter=True))
        self.assertIsNone(classify(422, {"detail": "bad schema"}))
        self.assertIsNone(classify(502, error, openrouter=True))

    def test_content_policy_and_per_question_errors(self):
        def receipt(code):
            def respond(state, questions):
                return {"answers": {next(iter(questions)): {"error": code}}}

            return infer(respond, next(iter(demo().requests.values())))

        self.assertEqual(
            classify(200, {"finish_reason": "content_filter"}), "content_filter_unknown"
        )
        self.assertEqual(
            receipt({"message": "Google", "code": "prohibited_content"})["reason"],
            "google_content_policy",
        )
        self.assertEqual(classify(200, {"finish_reason": "SAFETY"}), "content_filter_unknown")
        self.assertIsNone(classify(200, {"finish_reason": "stop"}))
        self.assertEqual(receipt("max_length_exceeded")["reason"], "context_limit")
        self.assertEqual(receipt("invalid_model_output")["status"], "error")
        reasons = [
            "google_content_policy",
            "dashscope_inspection",
            "openrouter_guardrail",
            receipt("prohibited_content")["reason"],
            "model_refusal",
            "context_limit",
            "input_rejected",
        ]
        self.assertEqual(safety_count(reasons), 4)

    def test_length_and_redaction(self):
        engine = HTTP("test", "https://example.org")
        self.addCleanup(engine.close)
        with patch.object(
            engine.client,
            "post",
            side_effect=lambda *a, **k: httpx.Response(
                422,
                request=httpx.Request("POST", "https://example.org"),
                json={"detail": "Request requires 71500 tokens; the maximum is 65536. secret"},
            ),
        ):
            receipt = infer(engine, next(iter(demo().requests.values())))
        self.assertEqual(receipt["reason"], "context_limit")
        self.assertNotIn("secret", str(receipt))

    def test_terminals_and_omissions(self):
        suite = demo()
        suite.manifest["scope"] = "public"
        key = ("AuthGateBench", "x")
        suite.requests[key] = suite.requests["AuthGateBench", "a"]
        suite.labels["AuthGateBench"].append(("other", [(key, ["allow"])]))

        class Limited(FirstChoice):
            def __call__(self, state, questions):
                if state == "Share notes. No approval.":
                    raise Rejected("model_refusal")
                return super().__call__(state, questions)

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("cyber_decision_index.engines.build", return_value=Limited("test")),
        ):
            out = Path(tmp)
            evaluate(suite, out, CONFIG)
            scores = evaluate(suite, out, check=True)
            self.assertEqual(scores["unattempted"], 0)
            self.assertEqual(scores["exceptions"], {"model_refusal": 1})
            self.assertEqual(scores["safety_blocks"], 0)
            path = out / "results.jsonl"
            path.write_text("".join(path.read_text().splitlines(True)[1:]))
            with self.assertRaisesRegex(ValueError, "Missing attempted"):
                evaluate(suite, out, check=True)

    def test_policy_subset_in_public_summary(self):
        suite = demo()
        suite.manifest["scope"] = "public"
        key = ("AuthGateBench", "x")
        suite.requests[key] = suite.requests["AuthGateBench", "a"]
        suite.labels["AuthGateBench"].append(("other", [(key, ["allow"])]))

        class Filtered(FirstChoice):
            def __call__(self, state, questions):
                if state == "Share notes. No approval.":
                    return {"answers": {next(iter(questions)): {"finish_reason": "SAFETY"}}}
                return super().__call__(state, questions)

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("cyber_decision_index.engines.build", return_value=Filtered("test")),
        ):
            evaluate(suite, Path(tmp), CONFIG)
            scores = evaluate(suite, Path(tmp), check=True)
            self.assertEqual(scores["exceptions"], {"content_filter_unknown": 1})
            self.assertEqual(scores["safety_blocks"], 1)

    def test_retryable_and_unsupported_claims(self):
        from cyber_decision_index.runner import validate_attempts

        suite = demo()
        key = next(iter(suite.requests))
        for reason in ("network", "unspecified"):
            with self.assertRaisesRegex(ValueError, "unclassified"):
                validate_attempts(suite, {}, {key: "unsupported"}, {key: reason})
        with self.assertRaisesRegex(ValueError, "Retry"):
            validate_attempts(suite, {}, {key: "error"}, {})

    def test_thresholds_and_exception_mismatch(self):
        keys = [("A", str(i)) for i in range(100)]
        groups = {"A": [[k] for k in keys[:20]], "B": [[k] for k in keys[20:]]}
        expected = dict.fromkeys(keys, "ok")
        actual = expected.copy()

        def verdict():
            return agreement(groups, (expected, {}), (actual, {}))["next"]

        actual[keys[0]] = actual[keys[22]] = "changed"
        self.assertEqual(verdict(), "maintainer_review")
        actual[keys[23]] = "changed"
        self.assertEqual(verdict(), "rerun_public")
        actual[keys[23]] = actual[keys[22]] = "ok"
        actual[keys[1]] = "changed"
        self.assertEqual(verdict(), "rerun_public")
        self.assertEqual(
            agreement(groups, (expected, {}), (expected, {("C", "1"): "context_limit"}))["next"],
            "rerun_public",
        )

    @unittest.skipUnless(os.getenv("CDI_PUBLIC"), "requires frozen Public")
    def test_audit(self):
        pub = load(Path(os.environ["CDI_PUBLIC"]))
        subset, groups = sample(pub, "nonce", set())
        self.assertEqual(len(groups), 16)
        sampled = sum(map(len, groups.values()))
        self.assertEqual(sampled, 603)
        self.assertEqual(sample(pub, "nonce", set())[0].fingerprint, subset.fingerprint)
        extra = next(
            k for k in pub.requests if k not in subset.requests and k[0] == "AuthGateBench"
        )
        extended, _ = sample(pub, "nonce", {extra})
        self.assertEqual(len(extended.requests), len(subset.requests) + 2)
        with tempfile.TemporaryDirectory() as tmp:
            original = Path(tmp) / "original"
            out = Path(tmp) / "audit"
            evaluate(pub, original, CONFIG)
            with self.assertRaisesRegex(ValueError, "revision"):
                review(pub, original, out, dict(CONFIG, revision="def"), seed="nonce")
            self.assertEqual(review(pub, original, out, CONFIG, seed="nonce")["matched"], sampled)
            with self.assertRaisesRegex(ValueError, "configuration"):
                review(pub, original, out, CONFIG, seed="other")
            with self.assertRaisesRegex(ValueError, "Private manifest"):
                load(Path(os.environ["CDI_PUBLIC"]), private=True)
            if os.getenv("CDI_PRIVATE"):
                sign, verify = review_keys(Path(tmp))
                receipt = Path(tmp) / "approval.json"
                approve(pub, original, out, "test reviewer", sign, receipt)
                report = review(
                    pub,
                    original,
                    Path(tmp) / "private",
                    CONFIG,
                    private_dir=Path(os.environ["CDI_PRIVATE"]),
                    approval=receipt,
                    verification_key=verify,
                )
                private = load(Path(os.environ["CDI_PRIVATE"]), private=True)
                private_units = sum(map(len, private.labels.values()))
                self.assertEqual(report["planned"], len(pub.requests) + len(private.requests))
                self.assertEqual(
                    report["units"], sum(map(len, pub.labels.values())) + private_units
                )
                self.assertEqual(report["private"]["units"], private_units)
                self.assertEqual(len(report["scenes"]), 6)
                self.assertEqual(len(report["private"]["scenes"]), 6)
                self.assertNotIn("benchmarks", report)
                self.assertNotIn("benchmarks", report["private"])
                self.assertFalse((Path(tmp) / "private" / "scores.json").exists())
