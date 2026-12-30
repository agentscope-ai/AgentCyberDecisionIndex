import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from zipfile import ZipFile

from cyber_decision_index import hub, proposal
from cyber_decision_index.demo import FirstChoice, demo
from cyber_decision_index.runner import evaluate
from cyber_decision_index.submission import FILES, package


class TransferTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        check = patch.object(
            proposal,
            "check_model",
            return_value="https://huggingface.co/org/model/tree/" + "d" * 40,
        )
        self.check = check.start()
        self.addCleanup(check.stop)
        self.suite = demo()
        self.suite.manifest["scope"] = "public"
        self.run = self.root / "run"
        self.config = {
            "engine": "http",
            "model": "demo",
            "revision": "rev",
            "options": {"base_url": "http://localhost"},
            "profile": json.loads(
                (Path(__file__).parents[1] / "submissions/profile.example.json").read_text()
            ),
        }
        with patch("cyber_decision_index.engines.build", return_value=FirstChoice("demo")):
            evaluate(self.suite, self.run, self.config)
        self.zip = self.root / "packet.zip"
        self.meta = package(self.suite, self.run, self.zip)
        self.api = Mock()
        self.repo = "acct/restricted"
        self.api.dataset_info.side_effect = lambda repo, revision: SimpleNamespace(
            id=repo, sha=revision or "a" * 40, private=True
        )
        self.api.upload_file.return_value.oid = "b" * 40
        self.api.hf_hub_download.return_value = self.zip
        details = self.root / "details.json"
        details.write_text(
            json.dumps(
                {
                    "name": "test",
                    "settings": "H20",
                    "recipe": "README section Launch",
                    "permissions": "review",
                }
            )
        )
        self.args = SimpleNamespace(
            archive=self.zip,
            details=details,
            out=self.root / "output",
            upload=self.repo,
            confirm_upload=True,
            open_pr=None,
            confirm_public=False,
        )

    def test_no_zip(self):
        self.args.run = self.run
        self.args.archive = self.args.upload = None
        self.args.confirm_upload = False
        self.args.compact = True
        self.zip.unlink()
        with patch.object(hub, "client", side_effect=AssertionError):
            result = proposal.submit(self.args, self.suite)
        row = (self.args.out / "row.md").read_text()
        self.assertIn(result["configuration_id"], row)
        self.assertNotIn("ACI-", row)
        self.assertNotIn("sha256", result)
        self.assertTrue((self.args.out / "predictions.jsonl").exists())
        self.assertFalse(list(self.root.rglob("*.zip")))
        self.args.upload = self.repo
        with self.assertRaisesRegex(ValueError, "--archive"):
            proposal.submit(self.args, self.suite)
        self.args.upload = None
        (self.run / "scores.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "does not match"):
            proposal.submit(self.args, self.suite)

    def test_round_trip(self):
        with patch.object(hub, "client", return_value=self.api):
            res = proposal.submit(self.args, self.suite)
            self.assertEqual(res["sha256"], self.meta["sha256"])
            self.assertEqual(self.api.upload_file.call_args.kwargs["parent_commit"], "a" * 40)
            self.assertEqual(self.api.hf_hub_download.call_args.kwargs["revision"], "b" * 40)
            body = (self.args.out / "pr.md").read_text()
            self.check.assert_called_once_with(self.config["model"], self.config["revision"])
            self.assertIn(self.check.return_value, body)
            self.assertIn("Pending", body)
            self.assertNotIn(self.repo, body)
            out = self.root / "fetched"
            hub.fetch(
                SimpleNamespace(
                    dataset=self.repo, revision=res["revision"], sha256=res["sha256"], out=out
                ),
                self.suite,
            )
            out.chmod(0o700)
            for name in FILES:
                self.assertEqual((out / name).read_bytes(), (self.run / name).read_bytes())

    def test_refuse_public_and_unknown(self):
        self.api.dataset_info.side_effect = None
        for private in [None, False]:
            self.api.dataset_info.return_value = SimpleNamespace(private=private, id=self.repo)
            with self.assertRaises(ValueError):
                hub.transfer(self.api, self.repo, b"test")
        self.api.upload_file.assert_not_called()

    def test_tampered_or_unpinned(self):
        for version in ("main", "b" * 40):
            with self.assertRaises(ValueError):
                hub.download(self.api, self.repo, version, "0" * 64)

    def test_no_accidental_transfer(self):
        self.args.confirm_upload = False
        with patch.object(hub, "client") as make:
            with self.assertRaises(ValueError):
                proposal.submit(self.args, self.suite)
            make.assert_not_called()

    def test_extra_file(self):
        with ZipFile(self.zip, "a") as z:
            z.writestr("notes", "internal")
        with self.assertRaises(ValueError):
            hub.checked(self.suite, self.zip)

    def test_reject_untrusted_public_text(self):
        for x in (
            "a|b",
            "unsafe\nrow",
            "https://example.com",
            "token=hidden",
            "hf_" + "x" * 32,
            "127.0.0.1",
        ):
            with self.assertRaises(ValueError):
                proposal.field(x)

    def test_public_ordinals(self):
        from cyber_decision_index import compact

        self.args.upload = None
        self.args.compact = True
        with patch.object(hub, "client", side_effect=AssertionError):
            result = proposal.submit(self.args, self.suite)
        path = self.args.out / "predictions.jsonl"
        data = path.read_bytes()
        self.assertEqual(compact.rescore(self.suite, data)["index"], result["index"])
        for i, line in enumerate(data.splitlines()):
            self.assertEqual(set(json.loads(line)), {"row", "pick"})
            self.assertEqual(json.loads(line)["row"], i)
        for bad in (data + data, b"", data.replace(b'"row":0', b'"row":false')):
            with self.assertRaises(ValueError):
                compact.rescore(self.suite, bad)
        self.args.publish_compact = "acct/visible"
        self.args.confirm_disclosure = "0" * 64
        self.args.out = self.root / "wrong"
        with self.assertRaises(ValueError), patch.object(hub, "client", side_effect=AssertionError):
            proposal.submit(self.args, self.suite)
        self.args.confirm_disclosure = result["compact_sha256"]
        self.api.hf_hub_download.return_value = path
        for private, gated in ((True, False), (False, "auto"), (False, False)):
            self.api.dataset_info.side_effect = None
            self.api.dataset_info.return_value = SimpleNamespace(
                id="acct/visible", private=private, gated=gated, sha="a" * 40
            )
            self.args.out = self.root / f"test-{private}-{gated}"
            with patch.object(hub, "client", return_value=self.api):
                if private or gated:
                    with self.assertRaises(ValueError):
                        proposal.submit(self.args, self.suite)
                    self.api.upload_file.assert_not_called()
                else:
                    posted = proposal.submit(self.args, self.suite)
                    self.assertIn(posted["compact_url"], (self.args.out / "pr.md").read_text())
                    self.assertEqual(self.api.upload_file.call_args.kwargs["path_or_fileobj"], data)
                    self.assertIs(self.api.hf_hub_download.call_args.kwargs["token"], False)

    def test_ineligible_model_stops_before_transfer_or_pr(self):
        self.check.side_effect = ValueError("Gated model")
        self.args.open_pr = "agit"
        self.args.confirm_public = True
        with (
            patch.object(hub, "client") as client,
            patch.object(proposal, "publish") as publish,
            self.assertRaisesRegex(ValueError, "Gated"),
        ):
            proposal.submit(self.args, self.suite)
        client.assert_not_called()
        publish.assert_not_called()
        self.assertFalse(self.args.out.exists())
