"""Synthetic cases only. No evaluation records are fixtures."""

import json
import tempfile
import unittest
from pathlib import Path

from cyber_decision_index.up_privacy import _proposals, _wiqaia


class PrivacyTest(unittest.TestCase):
    def test_best_is_not_always_usable(self):
        previews, keys = _proposals("abc", {1}, set(), {"A": {0, 1}, "B": {1, 2}, "C": set()})
        self.assertEqual(keys, ["AB", "none"])
        self.assertEqual(previews["B"], "a<mask>bc</mask>")

    def test_optional_and_unicode(self):
        previews, keys = _proposals("甲乙丙", {0}, {2}, {"A": {0}, "B": {0, 2}, "C": {1}})
        self.assertEqual(keys, ["AB", "AB"])
        self.assertEqual(previews["B"], "<mask>甲</mask>乙<mask>丙</mask>")

    def test_two_heads_and_wrong_split(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "wiqaia-test.jsonl"
            sample = {
                "split": "test",
                "text": "X",
                "spans": [{"text": "X", "start": 0, "end": 1, "label": "direct_identifier"}],
            }
            path.write_text(json.dumps(sample))
            self.assertEqual(next(_wiqaia(path.parent))[1], ["10", "00"])
            sample["split"] = "train"
            path.write_text(json.dumps(sample))
            with self.assertRaises(ValueError):
                next(_wiqaia(path.parent))
