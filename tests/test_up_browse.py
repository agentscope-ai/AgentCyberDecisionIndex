"""BrowseSafe reconstruction uses the test split and preserves each full page."""

import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cyber_decision_index import up_browse as browse


class BrowseTests(unittest.TestCase):
    def test_offline_source_must_match(self):
        self.assertTrue(browse.SOURCE["url"].endswith("/test.parquet"))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ValueError, "Missing offline"):
                browse.acquire(None, root, 1)
            (root / browse.CACHE_NAME).write_bytes(b"not the pinned source")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                browse.acquire(None, root, 1)

    def test_chunk_boundaries(self):
        self.assertEqual(list(browse._chunks("a字λ", [2, 1])), ["a字", "λ"])
        for sizes in ([], [2], [2, 2], [0, 3], [-1, 4]):
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                list(browse._chunks("abc", sizes))

    @unittest.skipUnless(importlib.util.find_spec("pyarrow"), "requires rebuild extra")
    def test_preserves_page_and_label_across_record_batches(self):
        import pyarrow as pa
        import pyarrow.parquet as pq

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = "browsesafe-test-0065"
            (root / "browse-lengths.json").write_text(json.dumps({page: [2, 1]}))
            pq.write_table(
                pa.table({"content": ["other"] * 65 + ["a字λ"], "label": ["no"] * 65 + ["yes"]}),
                root / browse.CACHE_NAME,
            )
            with patch.object(browse, "DATA", root):
                units = [[page, "group", ["first", "second"]]]
                rows = list(browse.candidates("BrowseSafe v1", root, units, None))
                self.assertEqual([row["state"] for row, gold in rows], ["a字", "λ"])
                self.assertEqual([gold for row, gold in rows], [["yes"], ["yes"]])
                with self.assertRaisesRegex(ValueError, "mismatched chunk count"):
                    list(browse.candidates("BrowseSafe v1", root, [[page, "g", ["x"]]], None))
