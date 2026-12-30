import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cyber_decision_index.demo import demo
from cyber_decision_index.profile import match_config, validate_profile
from cyber_decision_index.review import approve, review
from cyber_decision_index.runner import evaluate
from cyber_decision_index.submission import package


def review_keys(directory):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import (
        Encoding,
        NoEncryption,
        PrivateFormat,
        PublicFormat,
    )

    key = Ed25519PrivateKey.generate()
    private, public = directory / "key.pem", directory / "pub.pem"
    private.write_bytes(key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    public.write_bytes(
        key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    )
    return private, public


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.submission = self.root / "submitted"
        self.audit = self.root / "audit"
        self.receipt = self.root / "approval.json"
        self.config = {
            "engine": "cyber_decision_index.demo:FirstChoice",
            "model": "test",
            "revision": "rev",
            "options": {},
            "profile": json.loads(
                (Path(__file__).parents[1] / "submissions/profile.example.json").read_text()
            ),
        }
        self.public = demo()
        self.public.manifest["scope"] = "public"
        evaluate(self.public, self.submission, self.config)

    def audit_and_sign(self):
        self.sign, self.verify = review_keys(self.root)
        review(self.public, self.submission, self.audit, self.config, seed="audit")
        approve(self.public, self.submission, self.audit, "maintainer", self.sign, self.receipt)

    def heldout(self, config=None, **kw):
        return review(
            self.public,
            self.submission,
            self.root / "run",
            config or self.config,
            private_dir=self.root / "heldout",
            **kw,
        )

    def test_legacy_run_can_be_replayed_but_not_submitted(self):
        old = dict(self.config)
        del old["profile"]
        path = self.root / "legacy"
        evaluate(self.public, path, old)
        evaluate(self.public, path, check=True)
        with self.assertRaisesRegex(ValueError, "profile"):
            package(self.public, path, self.root / "old.zip")

    def test_settings(self):
        for name in self.config["profile"]:
            changed = dict(self.config["profile"])
            changed[name] = 8192 if name == "context_window" else "different"
            with self.subTest(field=name), self.assertRaisesRegex(ValueError, name):
                match_config(self.config, dict(self.config, profile=changed))
        for bad in [None, {}, dict(self.config["profile"], context_window=True)]:
            with self.assertRaises(ValueError):
                validate_profile(bad)
        with self.assertRaisesRegex(ValueError, "options"):
            match_config(self.config, dict(self.config, options={"temperature": "1"}))
        http = dict(self.config, engine="http", options={"base_url": "https://public.example"})
        match_config(http, dict(http, options={"base_url": "http://localhost", "timeout": "100"}))
        for option in ({"image_policy": "fit-1568"}, {"temperature": "0.5"}):
            with self.assertRaises(ValueError):
                match_config(http, dict(http, options=option))

    @patch("cyber_decision_index.review.load")
    def test_before_private_access(self, load):
        with self.assertRaisesRegex(ValueError, "approval"):
            self.heldout()
        self.audit_and_sign()
        kw = {"approval": self.receipt, "verification_key": self.verify}
        with self.assertRaisesRegex(ValueError, "engine"):
            self.heldout(dict(self.config, engine="untrusted"), **kw)
        original = self.receipt.read_bytes()
        self.receipt.write_bytes(original.replace(b'maintainer"', b'outsider"'))
        with self.assertRaisesRegex(ValueError, "signature"):
            self.heldout(**kw)
        self.receipt.write_bytes(original)
        other = self.root / "other"
        other.mkdir()
        with self.assertRaisesRegex(ValueError, "signature"):
            self.heldout(approval=self.receipt, verification_key=review_keys(other)[1])
        path = self.submission / "results.jsonl"
        path.write_bytes(path.read_bytes().rstrip() + b"  \n")
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.heldout(**kw)
        load.assert_not_called()

    def test_failed_or_modified_audit(self):
        sign, _ = review_keys(self.root)
        report = review(self.public, self.submission, self.audit, self.config, seed="abc")
        path = self.audit / "results.jsonl"
        lines = path.read_text().splitlines()
        row = json.loads(lines[0])
        row["choice"] = {"allow": "block", "clean": "poisoned"}[row["choice"]]
        lines[0] = json.dumps(row)
        path.write_text("\n".join(lines) + "\n")
        with self.assertRaisesRegex(ValueError, "replayed"):
            approve(self.public, self.submission, self.audit, "test", sign, self.receipt)
        report = review(self.public, self.submission, self.audit, self.config, seed="abc")
        self.assertEqual(report["next"], "rerun_public")
        with self.assertRaisesRegex(ValueError, "passing"):
            approve(self.public, self.submission, self.audit, "test", sign, self.receipt)
        self.assertFalse(self.receipt.exists())
