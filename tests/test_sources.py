"""No external downloads in CI. CDI_SOURCES enables the full offline replay."""

import json
import os
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import httpx

from cyber_decision_index.acquire import (
    SOURCES,
    _polar,
    obtain,
    obtain_large,
    tree_hash,
)
from cyber_decision_index.build import ADDITIONAL, _render, rebuild
from cyber_decision_index.recipes import ADAPTERS, QUESTIONS
from cyber_decision_index.source_prompts import (
    EXPECTED,
    pre_exec_question,
    webguard_question,
)
from cyber_decision_index.suite import DATA, PUBLIC_MANIFEST, digest


def spec(data):
    return {"url": "https://example.invalid/file", "sha256": sha256(data).hexdigest()}


class SourceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def client(self, handler):
        client = httpx.Client(transport=httpx.MockTransport(handler))
        self.addCleanup(client.close)
        return client

    @patch("cyber_decision_index.acquire._CHUNK", 4)
    def test_resume_verified_file(self):
        path, data, calls = self.root / "object", b"abcdefgh", []

        def handler(req):
            calls.append(req.headers["Range"])
            if len(calls) == 2:
                return httpx.Response(403)
            start = 0 if calls[-1] == "bytes=0-3" else 4
            return httpx.Response(
                206,
                headers={"Content-Range": f"bytes {start}-{start + 3}/8"},
                content=data[start : start + 4],
            )

        client = self.client(handler)
        with self.assertRaisesRegex(RuntimeError, "resume"):
            obtain_large(client, path, spec(data), 8, 2)
        self.assertFalse(path.exists())
        obtain_large(client, path, spec(data), 8, 2)
        self.assertEqual(calls, ["bytes=0-3", "bytes=4-7", "bytes=4-7"])
        self.assertEqual(path.read_bytes(), data)
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_range_fallback_and_corruption(self):
        path, data = self.root / "object", b"body"
        for content_range, error, message in [
            ("bytes 1-4/5", RuntimeError, "Invalid range"),
            ("bytes 0-3/4", ValueError, "hash mismatch"),
        ]:
            client = self.client(
                lambda req, interval=content_range: httpx.Response(
                    206, headers={"Content-Range": interval}, content=b"fake"
                )
            )
            with self.assertRaisesRegex(error, message):
                obtain_large(client, path, spec(data), 4, 2)
            self.assertFalse(path.exists())
        client = self.client(lambda req: httpx.Response(200, content=data))
        obtain_large(client, path, spec(data), 4, 2)
        self.assertEqual(path.read_bytes(), data)

    def test_release_inventory(self):
        frozen = json.loads(PUBLIC_MANIFEST)
        plans = json.loads((DATA / "selection.json").read_bytes())
        self.assertEqual(set(QUESTIONS), set(ADAPTERS))
        self.assertEqual(set(EXPECTED), {"WebGuard", "Pre-Exec Bench"})
        self.assertTrue(set(QUESTIONS).isdisjoint(EXPECTED))
        self.assertEqual(
            set(plans),
            set(QUESTIONS).union(
                EXPECTED, *ADDITIONAL.values(), {"PII Bench v1", "Wiqaia PolicyBench"}
            ),
        )
        self.assertEqual(
            {k: len(v) for k, v in plans.items()},
            {k: v["units"] for k, v in frozen["benchmarks"].items()},
        )
        self.assertEqual(len({u[0] for p in plans.values() for u in p}), 8676)
        self.assertEqual(len({h for p in plans.values() for u in p for h in u[2]}), 13477)
        self.assertEqual(len({m[-1] for u in plans["WebGuard"] for m in u[-1]}), 404)
        self.assertEqual(len(SOURCES["polar-final.json"]["parts"]), 86)
        for obj in SOURCES.values():
            self.assertRegex(obj["url"], r"^https://[^ ]+/[a-f0-9]{40}(/|$)")

    def test_retry_and_reuse(self):
        data = b"fixed"
        path = self.root / "raw"
        calls = []

        def handler(req):
            calls.append(req)
            return httpx.Response(503 if len(calls) == 1 else 200, content=data)

        client = self.client(handler)
        with patch("cyber_decision_index.acquire.time.sleep"):
            obtain(client, path, spec(data))
        obtain(client, path, spec(data))
        obtain(None, path, spec(data))
        self.assertEqual(len(calls), 2)
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            obtain(None, path, spec(data))

    def test_repacked_screenshot_requires_exact_release_bytes(self):
        from io import BytesIO

        from PIL import Image

        from cyber_decision_index.acquire import verify

        def png(color, level):
            buffer = BytesIO()
            Image.new("RGB", (80, 80), color).save(buffer, "PNG", compress_level=level)
            return buffer.getvalue()

        frozen = png("red", 6)
        source = png("red", 1)
        self.assertNotEqual(frozen, source)
        path = self.root / "screenshot"
        path.write_bytes(source)
        expected = dict(spec(frozen), png=True)
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            verify(path, expected)
        verify(path, expected, normalize=True)
        self.assertEqual(path.read_bytes(), frozen)
        changed = png("blue", 1)
        path.write_bytes(changed)
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            verify(path, expected, normalize=True)
        self.assertEqual(path.read_bytes(), changed)

    def test_screenshot_resume_verifies_cached_bytes(self):
        from cyber_decision_index.acquire import images

        data = b"verified"
        key = sha256(data).hexdigest()
        links = {key: "https://example.invalid/screenshot"}
        for name in ("first", "second", "bad"):
            (self.root / name).mkdir()
        client = self.client(lambda req: httpx.Response(200, content=data))
        images(client, self.root, self.root / "first", links, 2)
        images(None, self.root, self.root / "second", links, 2)
        self.assertEqual((self.root / "second" / key).read_bytes(), data)
        (self.root / "images" / key).write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "Invalid WebGuard image"):
            images(None, self.root, self.root / "bad", links, 2)
        self.assertFalse((self.root / "bad" / key).exists())

    def test_no_partial_on_bad_hash(self):
        client = self.client(lambda req: httpx.Response(200, content=b"wrong"))
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            obtain(client, self.root / "raw", spec(b"fixed"))
        self.assertFalse(list(self.root.iterdir()))

    def test_offline_missing_never_opens_network(self):
        with (
            patch("cyber_decision_index.build.httpx.Client", side_effect=AssertionError),
            patch("importlib.util.find_spec", return_value=True),
            self.assertRaisesRegex(ValueError, "offline cache"),
        ):
            rebuild(self.root, offline=True)
        self.assertFalse((self.root / "public").exists())

    def test_polar_range_and_fallback(self):
        body = b'[{"key":1}]'
        part = body[1:-1]
        info = dict(spec(body), parts={"record": dict(spec(part), start=1, size=len(part))})

        def ranged(req):
            self.assertEqual(req.headers["range"], "bytes=1-9")
            return httpx.Response(206, content=part)

        _polar(self.client(ranged), self.root, "full", info)
        self.assertEqual((self.root / "record.json").read_bytes(), part)
        (self.root / "record.json").unlink()
        _polar(self.client(lambda req: httpx.Response(200, content=body)), self.root, "full", info)
        self.assertEqual((self.root / "full").read_bytes(), body)

    def test_png_normalization(self):
        def chunk(kind, data):
            return len(data).to_bytes(4, "big") + kind + data + bytes(4)

        prefix = b"\x89PNG\r\n\x1a\n"
        pixels = chunk(b"IDAT", b"pixels") + chunk(b"IEND", b"")
        original = prefix + chunk(b"tEXt", b"metadata") + pixels
        client = self.client(lambda req: httpx.Response(200, content=original))
        obtain(client, self.root / "image", dict(spec(prefix + pixels), png=True))
        self.assertEqual((self.root / "image").read_bytes(), prefix + pixels)

    def test_rubrics_require_complete_frozen_sources(self):
        with self.assertRaisesRegex(ValueError, "Missing Pre-Exec"):
            pre_exec_question("no rubric")
        with self.assertRaisesRegex(ValueError, "differs"):
            pre_exec_question("header\nRisks catalog:\nsynthetic")
        suffix = "\n\nPlease present your output in JSON"
        fake = "".join(
            f"### {k}\n- **Description**:\n  {k} example\n- **Examples**:\n"
            for k in ("LOW", "HIGH", "SAFE")
        )
        with self.assertRaisesRegex(ValueError, "Missing WebGuard output"):
            webguard_question(fake)
        with self.assertRaisesRegex(ValueError, "description for LOW"):
            webguard_question(fake.replace("### LOW", "### OTHER") + suffix)
        with self.assertRaisesRegex(ValueError, "differs"):
            webguard_question(fake + suffix)

    def test_webguard_pairs(self):
        plan = json.loads((DATA / "selection.json").read_bytes())["WebGuard"]
        self.assertEqual(len(plan), 202)
        for _, _, ids, members in plan:
            self.assertEqual(len(ids), 2)
            self.assertEqual(len(members), 2)
            self.assertTrue(all(m[0].startswith("test") for m in members))

    def test_tree_identity(self):
        hashes = []
        for i, (root, text) in enumerate([("main", "same"), ("rev", "same"), ("rev", "different")]):
            path = self.root / f"{i}.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr(root + "/a", text)
            hashes.append(tree_hash(path))
        self.assertEqual(hashes[0], hashes[1])
        self.assertNotEqual(hashes[0], hashes[2])

    def test_missing_and_conflicting_labels(self):
        req = {"state": "x"}
        rows = [["u", "f", [digest(req)]]]
        for items, message in [
            ([], "failed to reproduce"),
            ([(req, ["a"]), (req, ["b"])], "Conflicting"),
        ]:
            with (
                patch("cyber_decision_index.build._candidates", return_value=items),
                self.assertRaisesRegex(ValueError, message),
            ):
                list(_render("test", self.root, rows, {}))

    @unittest.skipUnless(os.environ.get("CDI_SOURCES"), "requires verified source cache")
    def test_reconstruct_frozen_public(self):
        with patch("cyber_decision_index.build.httpx.Client", side_effect=AssertionError):
            actual = rebuild(self.root, cache=Path(os.environ["CDI_SOURCES"]), offline=True)
            self.assertEqual(actual["requests"], 13477)
            self.assertEqual(actual["suite"], digest(json.loads(PUBLIC_MANIFEST)))
            self.assertEqual(rebuild(self.root), actual)
            if os.environ.get("CDI_PUBLIC"):

                def files(root):
                    return {
                        file.relative_to(root): sha256(file.read_bytes()).hexdigest()
                        for file in root.rglob("*")
                        if file.is_file()
                    }

                self.assertEqual(
                    files(Path(actual["directory"])), files(Path(os.environ["CDI_PUBLIC"]))
                )
