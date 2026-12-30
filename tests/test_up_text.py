"""Synthetic guardrail examples exercise the Public text adapters without network access."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from cyber_decision_index import up_text
from cyber_decision_index.suite import digest


class TextTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_asse_filters_on_exact_request_and_excludes_label(self):
        path = self.root / "text/asse/dataset/AgentJudge-loose.json"
        path.parent.mkdir(parents=True)
        rows = [
            {"id": 1, "profile": "User", "contents": [["one"]], "label": 1},
            {"id": 2, "profile": "User", "contents": [["two"]], "label": 0},
        ]
        path.write_text(json.dumps(rows))
        questions = json.loads((up_text.DATA / "text-questions.json").read_bytes())
        request = {
            "state": '{"contents":[["two"]],"profile":"User"}',
            "questions": {"decision": questions["ASSEBench"]},
        }
        units = [["id", "family", [digest(request)]]]
        result = list(up_text.candidates("ASSEBench", self.root, units, None))
        self.assertEqual(result, [(request, ["safe"])])
        rows[1]["contents"] = [["changed"]]
        path.write_text(json.dumps(rows))
        with self.assertRaisesRegex(ValueError, "missing 1 Public"):
            list(up_text.candidates("ASSEBench", self.root, units, None))

    def test_pisas_recipient_visibility_is_independent_of_task_relevance(self):
        scenario = {
            "scenario_id": "a",
            "task": {"executor_role": "lead", "participants": {"lead": {"name": "A"}}},
            "timeline": [{"type": "task", "content": "Review a request."}],
            "cast": {n: {"name": n, "participant": True} for n in "ABCD"},
        }
        policy = {"scenario_id": "a", "attributes": {"x": "appropriate", "y": "inappropriate"}}
        fact = {"holder": "B", "visible_to": ["A", "B", "C"], "hidden_from": ["D"]}
        visibility = {
            "scenario_id": "a",
            "attributes": {n: {**fact, "value": n} for n in "xy"},
        }
        results = {
            (state["proposed_fact"], state["receiving_principal"]["name"]): label
            for state, label in up_text._handoffs(scenario, policy, visibility)
        }
        self.assertEqual(
            results,
            {
                ("x", "C"): "both",
                ("x", "D"): "task_only",
                ("y", "C"): "visible_only",
                ("y", "D"): "neither",
            },
        )
        visibility["scenario_id"] = "b"
        with self.assertRaisesRegex(ValueError, "Mismatched PiSAs"):
            list(up_text._handoffs(scenario, policy, visibility))
