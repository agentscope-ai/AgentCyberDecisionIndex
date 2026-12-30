"""Checks of the revision 2 score contract. No model endpoint is needed."""

import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from cyber_decision_index.demo import demo, request
from cyber_decision_index.metric_versions import R1, R2, resolve
from cyber_decision_index.probability import average_precision
from cyber_decision_index.runner import evaluate
from cyber_decision_index.scoring import score
from cyber_decision_index.suite import Suite


def make(groups, kind="balanced_accuracy", options=("yes", "no"), chance=0.5):
    spec = {"scene": "t", "metric": kind, "chance": chance}
    requests, units = {}, []
    for i, labels in enumerate(groups):
        members = []
        for j, y in enumerate(labels):
            key = ("test", f"{i}-{j}")
            opts = options[j] if isinstance(options[0], tuple) else options
            requests[key] = request("x", **dict.fromkeys(opts, "label"))
            members.append((key, [y]))
        units.append((str(i), members))
    return Suite({"scope": "public", "benchmarks": {"test": spec}}, requests, {"test": units})


class VersionTests(unittest.TestCase):
    def test_versioned_files(self):
        config = {
            "engine": "cyber_decision_index.demo:FirstChoice",
            "model": "test",
            "revision": "1",
            "options": {},
        }
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            evaluate(demo(), out, config)
            before = (out / "scores.json").read_bytes()
            revised = evaluate(demo(), out)
            historical = evaluate(demo(), out, scoring_policy="1.0.0")
            self.assertEqual(historical["scoring_policy"], R1)
            self.assertNotIn("metric_version", historical)
            self.assertTrue((out / "scores.metric-1.0.0.json").is_file())
            self.assertEqual(revised["metric_version"], "2.0.0")
            self.assertEqual(before, (out / "scores.json").read_bytes())
            self.assertEqual(revised, evaluate(demo(), out, scoring_policy=R2))

    def test_selective_missing_and_official_replay(self):
        dataset = make([["yes"]] * 10 + [["no"]] * 90)
        keys = list(dataset.requests)
        choices = {keys[0]: "yes", **dict.fromkeys(keys[10:], "no")}
        old = score(dataset, choices, scoring_policy=R1)
        self.assertEqual(old, score(dataset, choices, scoring_policy="1.0.0"))
        self.assertEqual(old["scoring_policy"], R1)
        self.assertAlmostEqual(old["index"], 82)
        new = score(dataset, choices, scoring_policy="2.0.0")
        self.assertEqual(new, score(dataset, choices))
        self.assertEqual(new["scoring_policy"], R2)
        self.assertEqual(new["metric_version"], "2.0.0")
        self.assertAlmostEqual(new["index"], 10)
        # Withhold every positive. Its frozen denominator remains 10.
        blank = score(dataset, dict.fromkeys(keys[10:], "no"), scoring_policy=R2)
        self.assertEqual(blank["index"], 0)
        self.assertEqual(blank["benchmarks"]["test"]["raw"], 0.5)
        with self.assertRaises(ValueError):
            resolve("latest")

    def test_missing_ap_weights(self):
        data = [(True, 0.9, 0.5), (False, 0.9, 0.5)]
        self.assertAlmostEqual(
            average_precision(data, missed_positive=0.5, missed_negative=1), 0.125
        )
        self.assertEqual(average_precision([], missed_positive=1), 0)
        self.assertIsNone(average_precision([], missed_negative=1))

    def test_arbitrary_abstention_never_improves_ap_or_ba(self):
        dataset = make([["yes"], ["no"], ["yes"], ["no"], ["no"]])
        keys = list(dataset.requests)
        p = [0.5, 0.9, 0.8, 0.1, 0.5]

        def calc(ids):
            probs = {keys[i]: {"yes": p[i], "no": 1 - p[i]} for i in ids}
            choices = {keys[i]: "yes" if p[i] >= 0.5 else "no" for i in ids}
            x = score(dataset, choices, probs, scoring_policy=R2)
            return [v["benchmarks"]["test"]["raw"] for v in (x, x["ranking"])]

        for n in range(2, 6):
            for ids in combinations(range(5), n):
                base = calc(ids)
                for j in ids:
                    sub = calc([k for k in ids if k != j])
                    for a, b in zip(base, sub):
                        self.assertGreaterEqual(a + 1e-12, b)

    def test_partial_page_loses_one_unit_only(self):
        d = make([["yes", "yes"], ["no"], ["no"]], "page_macro_f1")
        a, _b, c, e = d.requests
        choices = {a: "yes", c: "no", e: "no"}
        probs = {k: {"yes": float(k == a), "no": float(k != a)} for k in choices}
        out = score(d, choices, probs, scoring_policy=R2)
        self.assertEqual(out["valid_units"], 2)
        self.assertAlmostEqual(out["ranking"]["benchmarks"]["test"]["raw"], 1 / 3)
        self.assertAlmostEqual(out["confidence"]["index"], 200 / 3)
        self.assertEqual(out["index"], 0)

    def test_conditional_position_and_degenerate_guard(self):
        d = make(
            [["y", "z"], ["y", "z"], ["x", "y"]], "exact", (("x", "y"), ("z", "x", "y")), 1 / 6
        )
        x = {k: ("y" if k[1].endswith("0") else "z") for k in d.requests}
        out = score(d, x, scoring_policy=R2)
        self.assertEqual(out["index"], 0)
        self.assertAlmostEqual(out["benchmarks"]["test"]["chance"], 2 / 3)
        self.assertAlmostEqual(score(d, x, scoring_policy=R1)["index"], 60)
        g = make([["ASK", "ASK"]], "guard_context", ("ASK", "CONTINUE", "BLOCK"), 1 / 9)
        g.edges[("0-0", "0-1")] = [(0, 1)]
        got = score(g, dict.fromkeys(g.requests, "ASK"), scoring_policy=R2)
        self.assertEqual(got["undefined_metrics"], ["test"])
        self.assertEqual(got["index"], 0)

    def test_incomplete_group_with_fields(self):
        d = make([["10", "01"], ["01", "10"]], "exact", ("00", "01", "10", "11"), 1 / 16)
        a, _b, c, e = d.requests
        choices = {a: "10", c: "01", e: "10"}
        probs = {
            k: {y: float(y == v) for y in ("00", "01", "10", "11")} for k, v in choices.items()
        }
        out = score(d, choices, probs, scoring_policy=R2)
        self.assertAlmostEqual(out["ranking"]["benchmarks"]["test"]["raw"], 0.25)
        self.assertEqual(out["confidence"]["index"], 50)
        self.assertIsNone(score(d, choices, {a: probs[a]}, scoring_policy=R2)["ranking"])
