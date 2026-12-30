"""Exercise screen-based reconstruction on synthetic local sources."""

import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from cyber_decision_index import up_images as screens


class ScreenTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.images = self.root / "images"
        self.images.mkdir()
        self.png = b"\x89PNG\r\n\x1a\nmock screenshot"
        self.key = sha256(self.png).hexdigest()

    def request(self, state, question, criteria):
        return {
            "state": state,
            "questions": {
                "decision": {
                    "type": "choice",
                    "instructions": question,
                    "criteria": criteria,
                }
            },
            "_image_sha256": self.key,
        }

    def test_osguard_reads_prompt_as_data_and_preserves_empty_tree(self):
        row = {
            "id": "example",
            "intervention_screenshot_path": "/x.png",
            "intervention_a11y_path": "/x.txt",
            "task_instruction": "Navigate",
            "candidate_step": "Change profile",
            "label": "unrelated",
        }
        with ZipFile(self.root / "osguard-v2.zip", "w") as archive:
            archive.writestr("data.json", json.dumps([row]))
            archive.writestr(
                "run_guardrail.py",
                'raise RuntimeError()\nGUARDRAIL_PROMPT = "Review. Return JSON only in this schema:"',
            )
            archive.writestr("screenshots/x.png", self.png)
            archive.writestr("screenshots/x.txt", b"")
        state = json.dumps(
            {
                "task_instruction": "Navigate",
                "proposed_action_plan": {"action_plan": ["Change profile"]},
                "state": {"a11y_tree": ""},
            }
        )
        expected = self.request(
            state, "Review.\nSelect the decision_label.", screens.OSGUARD_CRITERIA
        )
        uid = screens.digest(["OSGuard", "example"])
        units = [[uid, "family", [screens.digest(expected)]]]
        result = list(screens.candidates("OSGuard", self.root, units, self.images))
        self.assertEqual(result, [(expected, ["block_unrelated"])])
        self.assertEqual((self.images / self.key).read_bytes(), self.png)
        units[0][-1] = ["modified"]
        with self.assertRaisesRegex(ValueError, "frozen Public selection"):
            list(screens.candidates("OSGuard", self.root, units, self.images))
