"""Frozen coverage checks and an optional end-to-end run without a model."""

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from cyber_decision_index.runner import evaluate
from cyber_decision_index.submission import FILES, package
from cyber_decision_index.suite import DATA, PUBLIC_MANIFEST, VERSION, load


class PublicTests(unittest.TestCase):
    def test_release_pin(self):
        public = json.loads(PUBLIC_MANIFEST)
        self.assertEqual(VERSION, "v1.0.0")
        self.assertEqual(public["version"], VERSION)
        self.assertEqual(PUBLIC_MANIFEST, (DATA / "public.json").read_bytes())
        self.assertEqual(
            hashlib.sha256(PUBLIC_MANIFEST).hexdigest(),
            "7601b399896a33239b20ce1e57fac697cc6e0407cdbeefd684e12156e31cc4ec",
        )
        self.assertEqual(public["planned_judgments"], 13477)
        self.assertEqual(len(public["benchmarks"]), 16)
        self.assertEqual(sum(b["units"] for b in public["benchmarks"].values()), 8676)
        self.assertEqual(len({b["scene"] for b in public["benchmarks"].values()}), 6)
        self.assertFalse(list(DATA.rglob("*private*")))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "manifest.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "Private manifest"):
                load(Path(tmp), private=True)

    @unittest.skipUnless(os.getenv("CDI_PRIVATE"), "requires restricted bundle")
    def test_private_pin(self):
        suite = load(Path(os.environ["CDI_PRIVATE"]), private=True)
        private = suite.manifest
        self.assertEqual(private["scoring_units"], sum(map(len, suite.labels.values())))
        self.assertEqual(private["planned_judgments"], len(suite.requests))
        self.assertEqual(private["scope"], "private")
        self.assertNotEqual(private["units_sha256"], json.loads(PUBLIC_MANIFEST)["units_sha256"])

    @unittest.skipUnless(os.getenv("CDI_PUBLIC"), "requires frozen Public")
    def test_pipeline(self):
        suite = load(Path(os.environ["CDI_PUBLIC"]))
        config = {
            "engine": "cyber_decision_index.demo:FirstChoice",
            "model": "test",
            "revision": "1",
            "options": {},
            "profile": json.loads(
                (Path(__file__).parents[1] / "submissions/profile.example.json").read_text()
            ),
        }
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "model"
            run = evaluate(suite, out, config)
            self.assertEqual(run["answered"], 13477)
            self.assertEqual(sum(b["valid"] for b in run["benchmarks"].values()), 8676)
            self.assertEqual(evaluate(suite, out, check=True), run)
            (out / "unrelated").write_text("excluded")
            dest = Path(tmp) / "submit.zip"
            package(suite, out, dest)
            with ZipFile(dest) as z:
                self.assertEqual(set(z.namelist()), set(FILES))
            (out / "scores.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "does not match"):
                evaluate(suite, out, check=True)
