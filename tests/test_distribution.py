"""Synthetic distribution regressions. No upstream data needed."""

import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import yaml

from cyber_decision_index import suite
from tools import check_distribution as checks
from tools import check_docs


class DistributionTests(unittest.TestCase):
    def test_zip_check_before_install(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_bytes(b"example")
            self.assertEqual(checks.source(root), {"README.md": b"example"})
            (root / ".venv").mkdir()
            with self.assertRaisesRegex(ValueError, "before installing"):
                checks.source(root)

    def test_public_documentation(self):
        check_docs.release_docs(Path(__file__).resolve().parents[1])

    def test_release_data(self):
        root = Path(__file__).resolve().parents[1]
        files = {
            p.relative_to(root).as_posix(): p.read_bytes()
            for p in (root / checks.DATA).glob("*")
            if p.is_file()
        }
        checks.check(files)
        files[checks.DATA + "extra.json"] = b"{}"
        with self.assertRaisesRegex(ValueError, "inventory"):
            checks.check(files)

    def test_ci_uses_shared_wheel_check(self):
        workflow = Path(__file__).resolve().parents[1] / ".github/workflows/tests.yml"
        steps = yaml.load(workflow.read_text(), Loader=yaml.BaseLoader)["jobs"]["test"]["steps"]
        commands = "\n".join(step.get("run", "") for step in steps)
        self.assertIn("python tools/check_distribution.py --source . --wheel dist/*.whl", commands)
        # CI must not reconstruct data paths from the historical scoring identifier.
        self.assertNotIn("cyber_decision_index.suite", commands)

    def test_wheel_matches_runtime_data_and_licenses(self):
        # Build the fixture from the loader's real path, not the release check's constant.
        root = Path(__file__).resolve().parents[1]
        data = {p.relative_to(root).as_posix(): p.read_bytes() for p in suite.DATA.iterdir()}
        notices = {
            "kit.dist-info/licenses/" + name: (root / name).read_bytes()
            for name in ("THIRD_PARTY_DATASETS.md", "NOTICE.md", "LICENSE", "RESULTS_LICENSE.md")
        }
        files = {**data, **notices}
        manifest = suite.PUBLIC_SPEC.relative_to(root).as_posix()

        def verify(members):
            with TemporaryDirectory() as tmp:
                wheel = Path(tmp) / "kit.whl"
                with ZipFile(wheel, "w") as archive:
                    for name, content in members.items():
                        archive.writestr(name, content)
                checks.check_wheel(wheel, root)

        verify(files)
        for reason, members in [
            ("Wheel data", {k: v for k, v in files.items() if k != manifest}),
            ("Wheel data", {**files, manifest: b"{}"}),
            ("Wheel data", {**files, "kit/data/obsolete/public.json": b"{}"}),
            ("Private filename", {**files, "kit/Private-report.txt": b""}),
            ("LICENSE", {k: v for k, v in files.items() if k != "kit.dist-info/licenses/LICENSE"}),
            ("NOTICE.md", {**files, "kit.dist-info/licenses/NOTICE.md": b"changed"}),
            (
                "LICENSE",
                {**files, "other.dist-info/licenses/LICENSE": (root / "LICENSE").read_bytes()},
            ),
        ]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                verify(members)

    def test_excerpt_across_whitespace(self):
        span = " ".join(f"word{i}" for i in range(16))
        self.assertTrue(
            checks.has_excerpt(
                "before " + span.upper().replace(" ", "\\n  ") + " after",
                {sha256(span.encode()).hexdigest()},
            )
        )
        self.assertFalse(checks.has_excerpt("a harmless example", checks.RUBRICS))

    def test_forbidden_inputs(self):
        sample = {"state": "synthetic", "questions": {"decision": None}}
        for path, data in [
            ("extra.md", b"\x89PNG"),
            ("figure.png", b"placeholder"),
            ("log.txt", b"data:image/jpeg;base64," + b"A" * 80),
            (
                "extra.json",
                json.dumps([{"payload": sample}]).encode(),
            ),
            ("guide.md", b"Example " + json.dumps(sample).encode()),
            ("results.jsonl", b"{}"),
        ]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                checks.check_file(path, data)

    def test_readme_asset_allowlist(self):
        root = Path(__file__).resolve().parents[1]
        asset = "docs/assets/fig00_hero_leaderboard_v10_en.svg"
        data = (root / asset).read_bytes()
        checks.check_file(asset, data, allow_readme_assets=True)
        with self.assertRaises(ValueError):
            checks.check_file(asset, data, allow_readme_assets=False)
        with self.assertRaises(ValueError):
            checks.check_file(asset, data + b"x", allow_readme_assets=True)
