"""Offline checks of release controls and the only permitted Pages payload."""

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import yaml

from tools import check_distribution, pages


class PagesTests(unittest.TestCase):
    def test_manual_only(self):
        workflow = Path(__file__).resolve().parents[1] / ".github/workflows/pages.yml"
        config = yaml.load(workflow.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(list(config["on"]), ["workflow_dispatch"])
        self.assertEqual(config["permissions"], {"contents": "read"})
        prepare = config["jobs"]["prepare"]
        self.assertIn("refs/heads/main", prepare["if"])
        self.assertIn("inputs.confirmation == 'PUBLISH'", prepare["if"])
        commands = "\n".join(step.get("run", "") for step in prepare["steps"])
        self.assertIn('website/build.py --release "$TAG" --out _site', commands)
        self.assertIn("python3 tools/check_docs.py", commands)
        self.assertNotIn("gh release download", commands)
        self.assertNotIn("--preview", commands)
        self.assertEqual(config["jobs"]["deploy"]["needs"], "prepare")
        for job in config["jobs"].values():
            for step in job["steps"]:
                if "uses" in step:
                    self.assertRegex(step["uses"], r"@[a-f0-9]{40}$")

    def test_release_filter(self):
        for name in [
            "../outside",
            "a/.env.local",
            ".ssh/config",
            "key.pem",
            "private/result",
        ]:
            with self.assertRaises(ValueError):
                check_distribution.check_file(name, b"test")
        for text in [
            b"github_pat_" + b"A" * 32,
            b"/mnt/" + b"workspace/example",
            b"-----BEGIN " + b"PRIVATE KEY-----",
        ]:
            with self.assertRaises(ValueError):
                check_distribution.check_file("file.txt", text)

    def test_forward_and_rollback(self):
        samples = {"v1.0.0": b"first", "v1.0.1": b"next"}
        pins = {k: hashlib.sha256(v).hexdigest() for k, v in samples.items()}
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(pages, "APPROVED", pins),
        ):
            base = Path(tmp)
            for tag, data in samples.items():
                with ZipFile(base / tag, "w") as z:
                    z.writestr("index.html", data)
                    z.writestr(".nojekyll", b"")
            for i, tag in enumerate(["v1.0.0", "v1.0.1", "v1.0.0"]):
                out = base / str(i)
                pages.stage(tag, base / tag, out)
                self.assertEqual((out / "index.html").read_bytes(), samples[tag])
            for tag in ["v1.0.1", "main"]:
                with self.assertRaises(ValueError):
                    pages.stage(tag, base / "v1.0.0", base / "bad")
            with ZipFile(base / "v1.0.0", "a") as z:
                z.writestr("extra.txt", b"unexpected")
            with self.assertRaises(ValueError):
                pages.stage("v1.0.0", base / "v1.0.0", base / "bad")
            self.assertFalse((base / "bad").exists())
