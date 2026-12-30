import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cyber_decision_index.h20 import PANEL, PILOT, quotas, schedule, select, summary
from cyber_decision_index.suite import Suite, digest, load


def bundle(scope):
    members = [(("Pair", "right"), ["yes"]), (("Pair", "left"), ["no"])]
    labels = {
        "Pair": [("x", members)],
        "Image": [(str(i), [(("Image", str(i)), ["yes"])]) for i in range(6)],
    }
    requests = {key: {} for key, _ in members}
    requests.update({("Image", str(i)): {"_image_sha256": "example"} for i in range(6)})
    return Suite({"scope": scope}, requests, labels)


class Panels(unittest.TestCase):
    def test_population_and_tie_breaking(self):
        self.assertEqual(quotas({"b": 5, "a": 5, "c": 1}, 6), {"a": 3, "b": 2, "c": 1})
        self.assertEqual(quotas({"a": 1, "b": 1}, 2), {"a": 1, "b": 1})
        for n in (1, 9):
            with self.assertRaises(ValueError):
                quotas({"a": 6, "b": 2}, n)

    def test_missing_or_modified_plan_fails_closed(self):
        public, private = bundle("public"), bundle("private")
        with TemporaryDirectory() as tmp:
            private.images = Path(tmp) / "images"
            with self.assertRaisesRegex(ValueError, "Missing frozen"):
                select(public, private, 7)
            (Path(tmp) / "h20-1.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "checksum"):
                select(public, private, 7)

    @patch("cyber_decision_index.h20._load_order")
    def test_independent_of_input_order_and_gold(self, load_order):
        load_order.return_value = {
            "units": list(reversed(range(14))),
            "orders": [list(range(16)), list(reversed(range(16))), list(range(16))],
        }
        public, private = bundle("public"), bundle("private")
        original = select(public, private, 7)
        for units in public.labels.values():
            units.reverse()
            for _, members in units:
                members.reverse()
                for _, gold in members:
                    gold[:] = ["changed"]
        self.assertEqual(original, select(public, private, 7))
        self.assertEqual(len(original), 7)
        jobs = schedule(original, 1)
        self.assertEqual(len(jobs), 9)
        self.assertEqual(set(jobs), set(schedule(original, 2)))
        self.assertNotEqual(jobs, schedule(original, 2))
        for scope in ("public", "private"):
            self.assertIn((scope, "Pair", ("left", "right")), original)
        self.assertEqual(summary(original, public, private)["images"], 5)
        with self.assertRaises(ValueError):
            select(private, public, 7)
        with self.assertRaises(ValueError):
            schedule(original * 2, 0)
        with self.assertRaises(ValueError):
            schedule(original, -1)
        original.reverse()
        with self.assertRaisesRegex(ValueError, "unmodified"):
            schedule(original, 0)

    @unittest.skipUnless(os.getenv("CDI_PUBLIC") and os.getenv("CDI_PRIVATE"), "Need both bundles")
    def test_release(self):
        public = load(Path(os.environ["CDI_PUBLIC"]))
        private = load(Path(os.environ["CDI_PRIVATE"]), private=True)
        suites = {"public": public, "private": private}
        cells = {(s, name) for s, suite in suites.items() for name in suite.labels}
        total = sum(suite.manifest["scoring_units"] for suite in suites.values())
        orders = {
            PILOT: {0: "f316c4102c199855f6f9ddbf9c03c57abeb2fd4218ed8ae26a84f197ee2323dc"},
            PANEL: {
                1: "45b5b2402e433d66a76731cb206dbceccd6403ab82fea07367bcb6b288d50bf6",
                2: "5c0fbb204b3235c4a2baf900f8a69f91512343af6f1938dd58cc18399f5b6c3d",
            },
            total: {0: "03a08ef56346c57849efb8a586ac6f824e8d9590fa232ab347ced6c90d0c4ff9"},
        }
        for n, fingerprint in (
            (PILOT, "bd8a8abba1eee0b7896c4209d177ee31a258bc809d7ba58d0b5dd8116e588f12"),
            (PANEL, "2e401cbd42e0e33ae414add17df03612d269f41a9a9c6f22c4ea25acd4f08504"),
            (total, "1af4077760ae5fb13093bc72b5e21ddd85541dd938e1c8e4fa63942a8b2aff45"),
        ):
            panel = select(public, private, n)
            self.assertEqual({(s, b) for s, b, _ in panel}, cells)
            result = summary(panel, public, private)
            self.assertEqual(result["units"], n)
            jobs = {(s, b, i) for s, b, ids in panel for i in ids}
            if n == total:
                self.assertEqual(
                    jobs, {(s, b, i) for s, suite in suites.items() for b, i in suite.requests}
                )
            self.assertEqual(result["requests"], len(jobs))
            images = sum("_image_sha256" in suites[s].requests[b, i] for s, b, i in jobs)
            self.assertEqual(result["images"], images)
            self.assertEqual(result["panel_sha256"], fingerprint)
            for repetition, expected in orders[n].items():
                self.assertEqual(digest(schedule(panel, repetition)), expected)
