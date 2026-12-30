"""Independent, synthetic checks of the leaderboard policy and evidence path."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from test_approval import review_keys

from cyber_decision_index.demo import request
from cyber_decision_index.probability import average_precision, distribution, fields
from cyber_decision_index.review import approve, review
from cyber_decision_index.runner import evaluate, infer, score_predictions
from cyber_decision_index.scoring import LEGACY_POLICY, SCORING_POLICY, score
from cyber_decision_index.submission import package
from cyber_decision_index.suite import Suite


def fixture(name="pair", prefix="public"):
    keys = [(name, prefix + str(i)) for i in range(2)]
    spec = {"scene": "s", "metric": "exact", "chance": 0.25, "exclusive": False}
    return Suite(
        {"scope": prefix, "benchmarks": {name: spec}},
        {k: request(str(i), allow="Permitted", block="Denied") for i, k in enumerate(keys)},
        {name: [("family", [(keys[0], ["allow"]), (keys[1], ["block"])])]},
    )


class Probabilities:
    def __init__(self, model):
        self.model = model

    def __call__(self, state, questions):
        p = 0.8 if state == "0" else 0.6
        return {
            "answers": {
                "decision": {"choice": "allow", "probabilities": {"allow": p, "block": 1 - p}}
            }
        }


class MetricTests(unittest.TestCase):
    def test_ap_ties_and_weights(self):
        samples = [(True, 0.9, 1), (False, 0.9, 2), (True, 0.8, 1)]
        self.assertAlmostEqual(average_precision(samples), (1 / 3 + 1 / 2) / 2)
        self.assertEqual(average_precision(samples), average_precision(samples[::-1]))
        self.assertIsNone(average_precision([(False, 0.5, 1)]))

    def test_fields(self):
        p = {"00": 0.2, "01": 0.3, "10": 0.4, "11": 0.1}
        self.assertEqual(fields("bits", "10", p), [(True, 0.5), (False, 0.4)])
        p = {"A": 0.1, "B": 0.2, "AB": 0.7}
        self.assertAlmostEqual(fields("PII Bench v1", "A", p)[0][1], 0.8)
        p = {"none": 0.1, "x": 0.2, "xy": 0.3, "x+xy": 0.4}
        v = fields("joint", "xy", p)
        self.assertFalse(v[0][0])
        self.assertAlmostEqual(v[0][1], 0.6)

    def test_external_jsonl(self):
        pub = fixture()
        rows = [
            {"benchmark": b, "id": k, "choice": choice, "probabilities": {choice: 1, other: 0}}
            for (b, k), choice, other in zip(pub.requests, ["allow", "block"], ["block", "allow"])
        ]
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "in.jsonl"

            def replay(values):
                f.write_text("".join(json.dumps(row) + "\n" for row in values))
                return score_predictions(pub, f)

            res = replay(rows[::-1])
            self.assertEqual(res["index"], 100)
            self.assertEqual(res["confidence"]["index"], 100)
            self.assertEqual(res["ranking"]["index"], 100)
            for invalid in (
                rows[:1],
                rows + rows,
                [dict(rows[0], id="other"), rows[1]],
                [dict(rows[0], choice=None), rows[1]],
            ):
                with self.assertRaises(ValueError):
                    replay(invalid)

    def test_incomplete_and_missing_distributions(self):
        suite = fixture()
        a, b = suite.requests
        p = {a: {"allow": 0.8, "block": 0.2}}
        choices = {a: "allow", b: "block"}
        s = score(suite, choices, p)
        self.assertEqual(s["index"], 100)
        self.assertEqual(s["probability_count"], 1)
        self.assertIsNone(s["ranking"])
        self.assertIsNone(s["confidence"])
        partial = score(suite, {a: "allow"}, p)
        self.assertEqual(partial["valid_units"], 0)
        self.assertEqual(partial["confidence"]["index"], 0)
        self.assertIsNone(partial["ranking"])
        with self.assertRaises(ValueError):
            score(suite, {}, p)

    def test_class_imbalance(self):
        keys = [("GateMem", str(i)) for i in range(4)]
        units = [("f", [(k, ["no" if i < 3 else "yes"])]) for i, k in enumerate(keys)]
        spec = {"scene": "s", "metric": "exact", "chance": 0.5}
        suite = Suite(
            {"scope": "public", "benchmarks": {"GateMem": spec}},
            {key: {} for key in keys},
            {"GateMem": units},
        )
        choices = dict.fromkeys(keys, "no")
        self.assertEqual(score(suite, choices)["index"], 0)
        legacy = score(suite, choices, scoring_policy=LEGACY_POLICY)
        self.assertEqual(legacy["index"], 50)
        self.assertNotIn("ranking", legacy)
        self.assertEqual(legacy["scoring_policy"], "v0.3-zero-missing-units")
        with self.assertRaises(ValueError):
            score(suite, choices, scoring_policy="made-up")

    def test_page_collapse_and_missing_case(self):
        keys = [("page", str(i)) for i in range(4)]
        a, b, c, d = keys
        units = [("u", [(a, ["yes"]), (b, ["yes"])]), ("v", [(c, ["no"])]), ("w", [(d, ["no"])])]
        spec = {"scene": "s", "metric": "page_macro_f1", "chance": 0.45}
        suite = Suite(
            {"scope": "public", "benchmarks": {"page": spec}},
            {k: request("x", yes="Y", no="N") for k in keys},
            {"page": units},
        )
        p = {k: {"yes": v, "no": 1 - v} for k, v in zip(keys, [0.1, 0.8, 0.3])}
        s = score(suite, {a: "no", b: "yes", c: "no"}, p)
        self.assertEqual(s["valid_units"], 2)
        self.assertAlmostEqual(s["index"], 50)
        self.assertEqual(s["ranking"]["index"], 0)
        self.assertAlmostEqual(s["ranking"]["benchmarks"]["page"]["raw"], 0.5)
        self.assertAlmostEqual(s["confidence"]["index"], 100 * (0.96 + 0.91) / 3)

    def test_invalid_input_and_rounding(self):
        options = {"a": "A", "b": "B"}
        for vector in [
            None,
            {},
            {"a": 1},
            {"a": True, "b": 0},
            {"a": -0.1, "b": 1.1},
            {"a": 0.2, "b": 0.6},
            {"a": float("nan"), "b": 1},
            {"a": 0, "b": float("inf")},
        ]:
            with self.assertRaises(ValueError):
                distribution(vector, options)
        self.assertAlmostEqual(sum(distribution({"a": 0.5, "b": 0.4999}, options).values()), 1)

        def broken(*args):
            return {"answers": {"decision": {"choice": "a", "probabilities": {"a": 1}}}}

        self.assertEqual(infer(broken, request("x", **options))["status"], "error")

    def test_pipeline_package_approval_and_private_aggregation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            submission = root / "public"
            pub = fixture()
            config = {
                "engine": __name__ + ":Probabilities",
                "model": "toy",
                "revision": "fixed",
                "options": {},
                "profile": json.loads(
                    (Path(__file__).parents[1] / "submissions/profile.example.json").read_bytes()
                ),
            }
            result = evaluate(pub, submission, config)
            self.assertEqual(result["index"], 0)
            self.assertEqual(result["ranking"]["index"], 100)
            self.assertAlmostEqual(result["confidence"]["index"], 80)
            path = submission / "results.jsonl"
            before = path.read_bytes()
            self.assertEqual(result, evaluate(pub, submission, config))
            self.assertEqual(path.read_bytes(), before)
            dest = root / "submission.zip"
            package(pub, submission, dest)
            with ZipFile(dest) as z:
                self.assertEqual(z.read("results.jsonl"), before)
            audit = root / "audit"
            report = review(pub, submission, audit, config, seed="sample")
            self.assertEqual(report["probability_audit"]["paired"], 2)
            self.assertEqual(report["binding"]["scoring_policy"], SCORING_POLICY)
            sign, verify = review_keys(root)
            approval = root / "approval.json"
            approve(pub, submission, audit, "tester", sign, approval)
            private = fixture(prefix="private")
            extra = fixture(name="extra", prefix="private")
            extra.manifest["benchmarks"]["extra"]["exclusive"] = True
            private.manifest["benchmarks"].update(extra.manifest["benchmarks"])
            private.labels.update(extra.labels)
            private.requests.update(extra.requests)
            with patch("cyber_decision_index.review.load", return_value=private):
                combined = review(
                    pub,
                    submission,
                    root / "run",
                    config,
                    private_dir=root / "held",
                    approval=approval,
                    verification_key=verify,
                )
            for section in (combined, combined["private"]):
                self.assertNotIn("benchmarks", section["ranking"])
                self.assertNotIn("benchmarks", section["confidence"])
                self.assertEqual(section["ranking"]["index"], 100)
                self.assertAlmostEqual(section["confidence"]["index"], 80)
            rows = [json.loads(line) for line in before.splitlines()]
            rows[0]["probabilities"] = {"allow": 0.5, "block": 0.5}
            path.write_text("".join(json.dumps(r) + "\n" for r in rows))
            with self.assertRaisesRegex(ValueError, "does not match"):
                evaluate(pub, submission, check=True)
            rows[0]["probabilities"] = {"allow": 0.4}
            path.write_text("".join(json.dumps(r) + "\n" for r in rows))
            with self.assertRaisesRegex(ValueError, "probability"):
                evaluate(pub, submission)
