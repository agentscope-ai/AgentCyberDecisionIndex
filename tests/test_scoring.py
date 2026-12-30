import unittest

from cyber_decision_index.demo import request
from cyber_decision_index.scoring import (
    LEGACY_POLICY,
    SCORING_POLICY,
    aggregate,
    full_score,
    metric,
    score,
)
from cyber_decision_index.suite import Suite


class ScoringTests(unittest.TestCase):
    def test_group(self):
        units = [("src", [(1, ["ok"]), (2, ["ok", "maybe"])]), ("src", [(3, ["ok"])])]
        self.assertEqual(metric("exact", units, {1: "ok", 3: "ok"}), (1, 1))
        self.assertEqual(metric("exact", units, {1: "ok", 2: "bad", 3: "ok"}), (2, 0.5))
        self.assertEqual(metric("exact", units, {1: "ok", 2: "maybe", 3: "ok"}), (2, 1))
        self.assertEqual(metric("exact", units, {}), (0, None))

    def test_class_scores(self):
        units = [("g", [(i, [label])]) for i, label in enumerate(["flagged", "benign", "benign"])]
        answers = {0: "flagged", 1: "flagged", 2: "benign"}
        for kind, expected in [
            ("macro_f1", 2 / 3),
            ("flagged_f1", 2 / 3),
            ("balanced_accuracy", 0.75),
        ]:
            self.assertAlmostEqual(metric(kind, units, answers)[1], expected)
            self.assertIsNone(metric(kind, units, {1: "benign"})[1])

    def test_all_units_before_chance_adjustment(self):
        rows = [("g", [(1, ["yes"]), (2, ["yes"])]), ("h", [(3, ["no"])])]
        info = {"scene": "s", "metric": "exact", "chance": 0.25}
        suite = Suite(
            {"scope": "public", "benchmarks": {"x": info}},
            {i: request("x", yes="Y", no="N") for i in (1, 2, 3)},
            {"x": rows},
        )
        result = score(suite, {1: "yes", 3: "no"})
        self.assertEqual(result["scoring_policy"], SCORING_POLICY)
        self.assertEqual((result["valid_units"], result["units"], result["coverage"]), (1, 2, 0.5))
        self.assertEqual(result["benchmarks"]["x"]["raw"], 0.5)
        self.assertEqual(result["index"], 0)
        self.assertEqual(result["benchmarks"]["x"]["chance"], 0.5)
        self.assertEqual(score(suite, {})["index"], 0)
        self.assertEqual(score(suite, {})["undefined_metrics"], ["x"])
        info["metric"] = "page_macro_f1"
        self.assertEqual(
            score(suite, {1: "yes", 3: "no"}, scoring_policy=LEGACY_POLICY)["benchmarks"]["x"][
                "raw"
            ],
            0.25,
        )

    def test_class_metrics_use_frozen_classes(self):
        rows = [("g", [(i, [y])]) for i, y in enumerate(["unsafe", "safe", "safe"])]
        for kind in ("accuracy", "macro_f1", "unsafe_f1", "balanced_accuracy"):
            info = {"scene": "s", "metric": kind, "chance": 0.5}
            suite = Suite(
                {"scope": "public", "benchmarks": {"x": info}}, {0: {}, 1: {}, 2: {}}, {"x": rows}
            )
            result = score(suite, {0: "unsafe", 1: "safe"})
            expected = 2 / 3 if kind == "accuracy" else 0.75
            self.assertEqual(result["benchmarks"]["x"]["raw"], expected)
            self.assertAlmostEqual(result["index"], 100 * (2 * expected - 1))

    def test_equal_scenes(self):
        spec = {k: {"scene": s, "exclusive": k in "ce"} for k, s in zip("abcde", "11122")}
        scores = {"a": 10, "b": 30, "c": 80, "d": 20, "e": 100}
        self.assertEqual(aggregate("private", spec, scores), ({"1": 44, "2": 52}, 48))
        self.assertEqual(aggregate("full", spec, scores), ({"1": 40, "2": 60}, 50))

    def test_full_pools_before_calibration(self):
        def suite(side, keys):
            return Suite(
                {
                    "scope": side,
                    "benchmarks": {
                        k: {"scene": "s", "metric": "exact", "exclusive": k == "b", "chance": 0.5}
                        for k in keys
                    },
                },
                {i: {} for v in keys.values() for i in v},
                {k: [("g", [(i, ["y"])]) for i in val] for k, val in keys.items()},
            )

        a = suite("public", {"a": [1, 2, 3]})
        b = suite("private", {"a": [4], "b": [5]})
        result = full_score(a, {1: "y", 2: "y", 3: "y"}, b, {4: "n", 5: "y"})
        self.assertEqual(result["index"], 75)
        self.assertEqual(result["private"]["index"], 40)
        partial = full_score(a, {1: "y", 2: "y"}, b, {4: "y", 5: "y"})
        self.assertEqual(partial["benchmarks"]["a"]["raw"], 0.75)
        self.assertEqual(partial["coverage"], 0.8)
        self.assertEqual(partial["index"], 75)
