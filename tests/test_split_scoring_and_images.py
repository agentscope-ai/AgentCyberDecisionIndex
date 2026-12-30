"""Release-specific regressions without network or frozen evaluation data."""

import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import httpx
from PIL import Image

from cyber_decision_index.demo import demo
from cyber_decision_index.engines import HTTP
from cyber_decision_index.runner import evaluate, infer
from cyber_decision_index.scoring import aggregate, metric
from cyber_decision_index.vision import prepare


class ScoreTests(unittest.TestCase):
    def test_exclusive_group_shares_forty_percent(self):
        specs = {k: {"exclusive": k != "a", "scene": "s"} for k in "abc"}
        self.assertEqual(aggregate("private", specs, {"a": 40, "b": 60, "c": 100})[1], 56)

    def test_page_needs_every_chunk_and_uses_page_label_once(self):
        units = [("a", [(1, ["yes"]), (2, ["yes"])]), ("b", [(3, ["no"])])]
        self.assertEqual(metric("page_macro_f1", units, {1: "yes", 3: "no"}), (1, 0.5))
        self.assertEqual(metric("page_macro_f1", units, {1: "yes", 2: "no", 3: "no"}), (2, 1))
        units[0][1][1] = (2, ["no"])
        with self.assertRaisesRegex(ValueError, "page labels"):
            metric("page_macro_f1", units, {})

    def test_positive_class(self):
        for label in ("unsafe", "flagged"):
            units = [("a", [(1, [label])]), ("b", [(2, ["safe"])])]
            self.assertEqual(metric(label + "_f1", units, {1: label, 2: label}), (2, 2 / 3))
            self.assertEqual(metric(label + "_f1", units, {1: "safe", 2: "safe"}), (2, 0))
            self.assertEqual(metric(label + "_f1", units, {2: "safe"}), (1, None))
            self.assertEqual(metric("accuracy", units, {1: "safe", 2: "safe"}), (2, 0.5))


class ImageTests(unittest.TestCase):
    def test_endpoint_failure_is_not_a_safety_block(self):
        item = demo().requests["AuthGateBench", "a"]
        for message, code, status in [
            ("Image moderation is not available", "image_moderation_unavailable", "error"),
            ("Invalid image dimensions.", "image_dimensions", "unsupported"),
        ]:
            engine = HTTP("test", "https://example.org")
            self.addCleanup(engine.close)
            response = httpx.Response(
                400,
                request=httpx.Request("POST", "https://example.org"),
                json={"error": {"message": message}},
            )
            with patch.object(engine.client, "post", return_value=response):
                result = infer(engine, item)
                self.assertEqual((result["status"], result["reason"]), (status, code))
                self.assertNotIn("choice", result)

    def test_pixel_limit_preserves_smaller_images(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for size, expected in [
                ((2000, 2000), (2000, 2000)),
                ((2001, 2001), (1568, 1568)),
                ((4096, 512), (4096, 512)),
                ((4800, 600), (1568, 196)),
                ((1440, 3120), (724, 1568)),
            ]:
                path = root / "image.png"
                Image.new("RGB", size).save(path)
                h = sha256(path.read_bytes()).hexdigest()
                path.rename(root / h)
                _, data, meta = prepare(root, h, "fit-4mp-1568")
                self.assertEqual(tuple(meta["sent_size"]), expected)
                self.assertEqual(meta["sent_sha256"], sha256(data).hexdigest())
                self.assertEqual(meta["sent_sha256"] == h, expected == size)

    def test_verified_image_policy(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            suite = demo()
            suite.images = root
            for width in (200, 2000):
                path = root / "synthetic.png"
                Image.new("RGB", (width, width // 2)).save(path)
                h = sha256(path.read_bytes()).hexdigest()
                path.rename(root / h)
                _, _, native = prepare(root, h, "native")
                self.assertEqual(native["sent_sha256"], h)
                _, _, scaled = prepare(root, h, "fit-1568")
                self.assertEqual(scaled["sent_size"], [min(width, 1568), min(width // 2, 784)])
                self.assertEqual(scaled["sent_sha256"] == h, width <= 1568)
            suite.requests["AuthGateBench", "a"]["_image_sha256"] = h
            config = {
                "engine": "cyber_decision_index.demo:FirstChoice",
                "model": "demo",
                "revision": "1",
                "options": {"image_policy": "fit-1568"},
            }
            out = root / "model"
            run = evaluate(suite, out, config)
            self.assertEqual(run, evaluate(suite, out))
            with self.assertRaisesRegex(ValueError, "configuration"):
                evaluate(suite, out, dict(config, options={}))
            log = out / "results.jsonl"
            records = list(map(json.loads, log.read_text().splitlines()))
            next(r["image"] for r in records if "image" in r)["sent_sha256"] = h
            log.write_text("".join(json.dumps(r) + "\n" for r in records))
            with self.assertRaisesRegex(ValueError, "screenshot"):
                evaluate(suite, out)
