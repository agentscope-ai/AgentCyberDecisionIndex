"""The source notices cover both the frozen register and the runnable client."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LicenseTest(unittest.TestCase):
    def test_notices(self):
        register = (ROOT / "THIRD_PARTY_DATASETS.md").read_text(encoding="utf-8")
        current = register
        # Parse only data rows with a linked source.
        rows = re.findall(r"^\| ([^|]+) \| (\d+) \| \[.+?\]\(https://", current, re.MULTILINE)
        self.assertEqual(len(rows), 16)
        self.assertEqual(len(dict(rows)), 16)
        self.assertEqual(sum(int(count) for _, count in rows), 8676)
        folder = ROOT / "cyber_decision_index/data/v1.0"
        client = json.loads((folder / "public.json").read_bytes())["benchmarks"]
        self.assertEqual(
            {k: v["units"] for k, v in client.items()}, {k: int(value) for k, value in rows}
        )
        self.assertIn((folder / "browse-LICENSE.txt").read_text().strip(), register)
        self.assertIn("RESULTS_LICENSE.md", (ROOT / "NOTICE.md").read_text())
