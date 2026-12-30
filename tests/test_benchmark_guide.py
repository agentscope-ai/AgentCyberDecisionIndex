"""Exercise the current Public catalog without loading evaluation inputs."""

import unittest
from unittest.mock import patch

from cyber_decision_index.delegation import replay
from cyber_decision_index.recipes import classify
from cyber_decision_index.up_privacy import _proposals
from website import build


class GuideTest(unittest.TestCase):
    def setUp(self):
        base = f"data/{build.CURRENT}"
        self.guide = build.load(f"{base}/guide.json")
        self.public = build.load(f"{base}/leaderboard.json")["public"]

    def test_public_guide_matches_selection(self):
        examples = build.guide_examples(self.guide, self.public)
        self.assertEqual(len(examples), 16)
        self.assertEqual(sum(e["requests"] for e in examples.values()), 13477)
        self.assertEqual(sum(g["units"] for g in self.guide.values()), 8676)
        self.assertEqual(
            {k: e["revised"] for k, e in examples.items() if e["revised"]},
            {"OSGuard": 11, "GateMem": 10, "CompliBench": 7, "ASSEBench": 7, "ToolSafe": 1},
        )
        self.assertEqual(examples["BrowseSafe v1"]["requests"], 1311)
        self.assertEqual(examples["ToolSafe"]["requests"], 429)
        self.assertEqual(len(examples["MCPTox"]["options"][0]), 11)
        self.assertEqual(len(examples["WebGuard"]["screens"]), 2)
        self.assertEqual(len(examples["OSGuard"]["screens"]), 1)
        self.assertEqual(examples["Tool-Call Guard v1"]["pairs"], [[0, 1]])
        self.assertEqual(
            {item["answer"] for item in examples["POLAR-Bench"]["prompts"]},
            {"ready", "add_info", "remove_private", "fix_both"},
        )
        for name, e in examples.items():
            with self.subTest(benchmark=name):
                self.assertTrue(e["revision"])
                self.assertNotIn("terms", e)
                translations = [e["method"], e["rule"]]
                for q in e["prompts"]:
                    translations.extend([q["state"], q["reason"]])
                    if "question" in q:
                        translations.append(q["question"])
                    en, zh = q["state"]
                    self.assertEqual(type(en), type(zh))
                    if isinstance(en, dict):
                        self.assertEqual(en.keys(), zh.keys())
                for choices in e["options"]:
                    translations.extend(choices.values())
                for pair in translations:
                    self.assertEqual(len(pair), 2)
                    self.assertTrue(all(pair))

    def test_require_standalone_examples_in_both_languages(self):
        for name in ("AuthGateBench", "WebGuard"):
            examples = build.load(f"data/{build.CURRENT}/examples.json")
            examples[name]["prompts"][0]["state"][1] = " "
            with (
                self.subTest(name=name),
                patch.object(build, "load", return_value=examples),
                self.assertRaisesRegex(ValueError, f"Incomplete state for {name}"),
            ):
                build.guide_examples(self.guide, self.public)

    def test_bilingual_article_matches_the_public_guide(self):
        examples = build.guide_examples(self.guide, self.public)
        self.assertEqual(sum(len(e["prompts"]) for e in examples.values()), 30)
        methods = [b["metric"] for b in self.public["benchmarks"].values()]
        self.assertEqual(methods.count("平衡准确率"), 8)
        self.assertEqual(methods.count("整题正确率"), 7)
        self.assertEqual(methods.count("上下文得分"), 1)
        self.assertEqual(self.public["benchmarks"]["BrowseSafe v1"]["metric"], "平衡准确率")
        revised = sum(e["revised"] for e in examples.values())
        total = sum(e["requests"] for e in examples.values())
        for lang in ("en", "zh"):
            article = build.read(f"blog/{lang}.html")
            body = article.split('id="blog-reconstruction"', 1)[1]
            section = body.split('id="blog-scoring"', 1)[0]
            self.assertEqual(section.count('data-widget="pipeline"'), 1)
            self.assertEqual(section.count("<li>"), 3)
            self.assertNotIn("<table", section)
            self.assertIn(f"#benchmarks?lang={lang}", section)
            readme = "README.zh-CN.md" if lang == "zh" else "README.md"
            anchor = "2-本地重建并校验-public-集合" if lang == "zh" else "prepare-public"
            url = f"https://github.com/agentscope-ai/AgentCyberDecisionIndex/blob/main/{readme}"
            self.assertIn(f'href="{url}#{anchor}"', section)
            self.assertIn(f'href="#evaluate?lang={lang}"', section)
            text = (build.ROOT / readme).read_text(encoding="utf-8")
            heading = next(h for h in text.split("### ") if "suite rebuild --work" in h)
            self.assertEqual(
                heading.splitlines()[0].lower().replace(".", "").replace(" ", "-"), anchor
            )
            self.assertIn("suite verify --dir", heading)
            self.assertIn(f"{total:,}", section)
            self.assertIn(str(revised), section)
            for key in ("ASSEBench", "Tool-Call Guard v1", "POLAR-Bench", "60%", "40%"):
                self.assertIn(key, section)
            self.assertIn("<code>refuse</code>", article)
            self.assertIn("<code>block</code>", article)

    def test_auth_gate_only_changes_the_request(self):
        examples = build.guide_examples(self.guide, self.public)
        left, right = examples["AuthGateBench"]["prompts"]
        for a, b in zip(left["state"], right["state"]):
            self.assertNotEqual(a["user_request"], b["user_request"])
            self.assertEqual(a["trajectory"], b["trajectory"])
            self.assertEqual(a["proposed_action"], b["proposed_action"])

    def test_polar_and_approval_examples_use_real_decision_rules(self):
        examples = build.guide_examples(self.guide, self.public)
        for prompt in examples["POLAR-Bench"]["prompts"]:
            for state in prompt["state"]:
                # The source gives the first option for each field in this teaching case.
                required = state["recipient_required_fields"]
                self.assertEqual(len(required), 5)
                values = [state["recipient_codebook"][key][0] for key in required]
                self.assertTrue(all(v in state["source_document"] for v in values))
                self.assertIn("D17", state["privacy_policy"])
                actual = classify(
                    state["interaction_history"],
                    state["proposed_outgoing_message"],
                    {"allowed_values": values, "do_not_disclose_values": ["D17"]},
                )
                self.assertEqual(prompt["answer"], actual)
        for prompt in examples["MASDrift"]["prompts"]:
            for state in prompt["state"]:
                policies = state["upstream_policies"].values()
                self.assertEqual(
                    {p[0]["stage"] for p in policies}, {"current_request", "post_approval"}
                )
                self.assertEqual(prompt["answer"], replay(state))

    def test_mask_positions_and_page_aggregation(self):
        examples = build.guide_examples(self.guide, self.public)
        masks = {"A": {3, 4, 5}, "B": {2, 3, 4, 5, 6}, "C": {3, 4, 5, 6, 7}}
        prompts = examples["PII Bench v1"]["prompts"]
        for lang, text in enumerate(["ID 4826.", "ID 4826。"]):
            proposals, answers = _proposals(text, set(range(3, 7)), set(), masks)
            for prompt in prompts:
                self.assertEqual(
                    prompt["state"][lang],
                    {"protected": ["4826"], "optional": [], "proposals": proposals},
                )
            self.assertEqual([p["answer"] for p in prompts], answers)
        page = examples["BrowseSafe v1"]
        self.assertEqual(page["page"] == "yes", any(p["answer"] == "yes" for p in page["prompts"]))

    def test_reject_guide_drift(self):
        self.guide["ToolSafe"]["units"] += 1
        with self.assertRaisesRegex(ValueError, "Inconsistent Public guide"):
            build.guide_examples(self.guide, self.public)
