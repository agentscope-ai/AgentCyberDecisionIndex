"""Offline checks for the public website assembled from repository files."""

import re
import tempfile
import unittest
from pathlib import Path
from statistics import median
from unittest.mock import patch
from zipfile import ZipFile

from tools import check_distribution, pages
from website import build


class WebsiteTests(unittest.TestCase):
    def test_current_metric_projections(self):
        base = f"data/{build.CURRENT}"
        board = build.load(f"{base}/leaderboard.json")
        for split in ("public", "private"):
            data = build.load(f"{base}/metrics.json")
            build.check_board(board, data)
            self.assertIsNone(data[split]["ranking"])
            panel = data[split]["confidence"]
            model = board[split]["models"][0]["id"]
            if split == "private":
                panel[model]["benchmarks"] = {}
            else:
                next(iter(panel[model]["benchmarks"].values()))["raw"] = -1
            with self.assertRaises(ValueError):
                build.check_board(board, data)
            del panel[model]
            with self.assertRaises(ValueError):
                build.check_board(board, data)
        data = build.load(f"{base}/metrics.json")
        data["private"]["ranking"] = 0
        with self.assertRaises(ValueError):
            build.check_board(board, data)

    def test_ranking_panel_excludes_only_mcptox(self):
        base = f"data/{build.CURRENT}"
        board = build.load(f"{base}/leaderboard.json")
        metrics = build.load(f"{base}/metrics.json")
        panel = build.load(f"{base}/ranking-panel.json")
        build.check_ranking_panel(panel, board["public"])
        self.assertEqual(panel["excluded_benchmarks"], ["MCPTox"])
        for split in ("public", "private"):
            self.assertIsNone(metrics[split]["ranking"])
            self.assertEqual(panel[split].keys(), metrics[split]["confidence"].keys())
            for mid, row in panel[split].items():
                self.assertEqual(row["scenes"].keys(), board["public"]["scenes"].keys())
                if split == "private":
                    self.assertEqual(set(row), {"index", "scenes", "coverage"})
                else:
                    full = metrics[split]["confidence"][mid]["benchmarks"]
                    self.assertEqual(row["benchmarks"].keys(), full.keys() - {"MCPTox"})
        self.assertIn("MCPTox", board["public"]["benchmarks"])
        self.assertIn("MCPTox", build.read(f"src/{build.CURRENT}/leaderboard.js"))
        self.assertIn("excluded_benchmarks", build.read(f"src/{build.CURRENT}/article.js"))

    def test_reject_misleading_ranking_panel(self):
        base = f"data/{build.CURRENT}"
        public = build.load(f"{base}/leaderboard.json")["public"]
        for change in ("scope", "leak", "AP", "missing", "scene", "total"):
            panel = build.load(f"{base}/ranking-panel.json")
            public_row = next(iter(panel["public"].values()))
            private_row = next(iter(panel["private"].values()))
            if change == "scope":
                panel["excluded_benchmarks"] = []
            if change == "leak":
                private_row["benchmarks"] = {}
            if change == "AP":
                next(iter(public_row["benchmarks"].values()))["raw"] = 2
            if change == "missing":
                panel["private"].popitem()
            if change == "scene":
                public_row["scenes"][next(iter(public_row["scenes"]))] += 1
            if change == "total":
                private_row["index"] += 1
            with self.subTest(change=change), self.assertRaises(ValueError):
                build.check_ranking_panel(panel, public)

    def test_leaderboard_order_and_documentation(self):
        from tools import check_docs

        board = build.load(f"data/{build.CURRENT}/leaderboard.json")
        board["private"]["models"].reverse()
        with self.assertRaises(ValueError):
            build.check_board(board)
        with self.assertRaises(ValueError):
            check_docs.check_figure(
                build.ROOT / "docs/assets/fig00_hero_leaderboard_v10.svg", board
            )

    def test_reviewed_page_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out, archive = root / "site", root / "pages.zip"
            digest = build.build(out, build.RELEASE, archive)
            self.assertEqual(digest, pages.APPROVED[build.RELEASE])
            self.assertEqual({p.name for p in out.iterdir()}, {"index.html", ".nojekyll"})
            with ZipFile(archive) as z:
                self.assertEqual(z.namelist(), ["index.html", ".nojekyll"])
            pages.stage(build.RELEASE, archive, root / "verified")
            page = (out / "index.html").read_bytes()
            self.assertEqual(page, (root / "verified/index.html").read_bytes())
            from cyber_decision_index.suite import VERSION

            self.assertEqual(VERSION, build.RELEASE)
            self.assertNotIn(b"Built with Fastino", page)
            self.assertIn(b'id="ranking-note"', page)
            self.assertNotIn(b"modal(metricName(value)", page)
            self.assertIn(build.RELEASE.encode(), page)
            self.assertNotIn(b"?version=", page)
            self.assertEqual(page.count(b'id="release"'), 1)

    def test_public_summary_matches_current_board(self):
        board = build.load(f"data/{build.CURRENT}/leaderboard.json")["public"]
        cases = sum(row["n"] for row in board["benchmarks"].values())
        self.assertEqual(cases, board["question_count"])
        description = next(
            line
            for line in build.read("src/index.html").splitlines()
            if 'name="description"' in line
        )
        self.assertIn(f"{len(board['models'])} decision models", description)
        self.assertIn(f"{len(board['benchmarks'])} public benchmarks", description)
        self.assertIn(f"{cases:,} cases", description)

    def test_public_analysis_covers_current_roster(self):
        base = f"data/{build.CURRENT}"
        board = build.load(f"{base}/leaderboard.json")["public"]
        diag = build.load(f"{base}/diagnostics.json")
        risk = build.load(f"{base}/risk.json")
        roster = {m["id"] for m in board["models"]}
        # Risk ranking needs probabilities. Behavior and robustness also include LLMs.
        self.assertEqual(set(risk["scores"]), set(diag["behavior"]) | {"all"})
        for name, scores in risk["scores"].items():
            with self.subTest(scores=name):
                self.assertEqual(set(scores["rows"]), roster)
        self.assertEqual(set(risk["pairs"]), roster)
        self.assertEqual(set(risk["contrast"]), set(risk["robustness"]))
        for section in (diag["behavior"], risk["contrast"], risk["robustness"]):
            for name, rows in section.items():
                with self.subTest(benchmark=name):
                    self.assertIn(name, board["benchmarks"])
                    self.assertLessEqual(roster, rows.keys())

    def test_public_diagnostics_reproduce_current_scores(self):
        base = f"data/{build.CURRENT}"
        board = build.load(f"{base}/leaderboard.json")["public"]
        diag = build.load(f"{base}/diagnostics.json")
        groups = build.load(f"{base}/risk.json")["robustness"]
        for model in board["models"]:
            mid = model["id"]
            for name, rows in diag["behavior"].items():
                with self.subTest(model=mid, benchmark=name):
                    result = model["benchmarks"][name]
                    counts = rows[mid]
                    population = diag["population"][name]
                    if result["method"] == "exact":
                        group = groups[name][mid]
                        self.assertEqual(counts["tp"] + counts["tn"], group["correct"])
                        raw = group["groups"] / result["units"]
                    else:
                        self.assertEqual(result["method"], "balanced_accuracy")
                        # Keep missing decisions in each class denominator.
                        raw = (
                            counts["tp"] / population["risky"] + counts["tn"] / population["benign"]
                        ) / 2
                    self.assertAlmostEqual(raw, result["raw"])

    def test_article_efficiency_findings(self):
        rows = build.load(f"data/{build.CURRENT}/efficiency.json")
        priced = [m for m in rows if m.get("price")]
        timed = [m for m in rows if m.get("stats")]
        self.assertEqual(len(priced), 15)
        self.assertEqual(len(timed), 14)
        medians = [
            median(m["price"] / (6.6808 if group else 1) for m in priced if m["g"] == group)
            for group in (0, 1)
        ]
        # All requests stay in the denominator, including invalid and late responses.
        text = [
            median(m["deadlines"]["text"]["correct"][1] / 8 for m in timed if m["g"] == group)
            for group in (0, 1)
        ]
        images = {m["id"]: m["deadlines"]["binary"]["correct"] for m in timed}
        one_second = sum(values[1] > 0 for values in images.values())
        for lang, readme in [("en", "README.md"), ("zh", "README.zh-CN.md")]:
            for content in (
                build.read(f"blog/{lang}.html"),
                (build.ROOT / readme).read_text(encoding="utf-8"),
            ):
                for value in (
                    f"{medians[0]:.3f}",
                    f"{medians[1]:.2f}",
                    f"{medians[1] / medians[0]:.0f}",
                    f"{text[0]:.1f}%",
                    f"{text[1]:.1f}%",
                    f"{images['piccolo-4b'][3] / 2:.1f}%",
                    f"{images['piccolo-9b'][3] / 2:.1f}%",
                    f"{images['piccolo-27b'][3] / 2:.1f}%",
                    f"{images['piccolo-27b'][-1] / 2:.1f}%",
                    f"{one_second} of the 14" if lang == "en" else f"有 {one_second} 款",
                    "1228",
                ):
                    self.assertIn(value, content)
                self.assertIn("66.19–68.49", content)
                self.assertIn("60.35", content)
        for fig in (build.ROOT / "docs/assets").glob("fig00*.svg"):
            self.assertIn("66.19–68.49", fig.read_text(encoding="utf-8"))

    def test_current_article_and_analysis_share_calculations(self):
        article = build.read(f"src/{build.CURRENT}/article.js")
        self.assertIn("showModel(idx(m))", article)
        self.assertIn("rePoints(m,'image')", article)
        self.assertIn("rePoints(m,'text')", article)
        self.assertIn("rePriced(true)", article)
        self.assertIn("reMoney(m,reDefaultFX)", article)
        self.assertNotIn("m.deadlines.image.correct", article)
        self.assertNotIn("Private gives 75%", article)
        self.assertIn("Private gives 60%", article)

    def test_submission_examples_use_same_rebuilt_suite(self):
        guides = ["README.md", "README.zh-CN.md", "docs/submit.md"]
        content = [(build.ROOT / name).read_text(encoding="utf-8") for name in guides]
        content.append(build.read(f"src/{build.CURRENT}/article.js"))
        for guide in content:
            commands = re.findall(r"cyber-decision-index ([^\\n]*)", guide)
            self.assertTrue(any(c.startswith("submit ") for c in commands))
            for cmd in commands:
                if cmd.startswith("suite rebuild"):
                    self.assertIn("--work work/v1.0", cmd)
                elif cmd.startswith(("submit ", "suite verify", "pipeline ", "score ")) and (
                    "--demo" not in cmd
                ):
                    self.assertIn("--dir work/v1.0/public", cmd)

    def test_piccolo_release_labels(self):
        base = f"src/{build.CURRENT}"
        board = build.read(f"{base}/leaderboard.js")
        timing = build.read(f"{base}/efficiency.js")
        self.assertIn("1228 release of Piccolo 1.5", board)
        self.assertIn("Piccolo 1.5 的 1228 批次", board)
        self.assertIn("Piccolo 1.5 (1228)", timing)
        self.assertIn("Piccolo 1.5（1228）", timing)
        article = build.read(f"{base}/article.js")
        self.assertIn("lbl:s.lbl ?? m.name", article)
        for page in (article, timing, build.read("blog/en.html"), build.read("blog/zh.html")):
            self.assertNotIn("1221", page)
        for lang in ("en", "zh"):
            self.assertIn("1228", build.read(f"blog/{lang}.html"))

    def test_piccolo_timing_panel(self):
        data = f"data/{build.CURRENT}"
        article = build.read(f"src/{build.CURRENT}/article.js")
        models = build.load(f"{data}/leaderboard.json")["public"]["models"]
        names = {m["id"]: m["name"] for m in models}
        rows = build.load(f"{data}/efficiency.json")
        # FULL scores are from the same checkpoint as the timed responses.
        expected = {"piccolo-4b": 43.3524, "piccolo-9b": 42.1028, "piccolo-27b": 61.7934}
        timed = [m for m in rows if m["id"].startswith("piccolo-")]
        self.assertCountEqual([m["id"] for m in timed], list(expected))
        for model in timed:
            mid = model["id"]
            self.assertIn(f"id:'{mid}'", article)
            self.assertEqual(model["name"], f"{names[mid]} (1228)")
            self.assertEqual(model["full"], expected[mid])
            self.assertNotIn("audit", model)  # All first attempts came from one run.
            for kind, total in [("text", 800), ("image", 200)]:
                stats = model["stats"][kind]
                self.assertEqual(stats["n"], total)
                self.assertEqual(stats["pairs"], total // 5)
                self.assertGreater(stats["p50"], 0)
                self.assertLessEqual(stats["p50"], stats["p95"])
                on_time = stats["onTime"]
                self.assertEqual(len(on_time), 8)
                self.assertEqual(sorted(on_time), on_time)
                self.assertEqual(on_time[-1], total)
                for label in ["text"] if kind == "text" else ["image", "binary"]:
                    correct = model["deadlines"][label]["correct"]
                    self.assertEqual(len(correct), len(on_time))
                    self.assertEqual(sorted(correct), correct)
                    self.assertTrue(all(0 <= n <= a for n, a in zip(correct, on_time)))

    def test_editorial_layout_without_theme_attribute(self):
        # Embedded previews may omit attributes on the document root.
        styles = build.read("src/styles.css")
        self.assertNotIn("[data-theme", styles)
        for selector in ("mast", "chartCols"):
            with self.subTest(selector=selector):
                rule = r"html:root\s+\." + selector + r"\s*\{[^}]*\bdisplay:\s*grid\b"
                self.assertRegex(styles, rule)

    def test_unapproved_output_is_not_staged(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "render", return_value=b"x"):
            out = Path(tmp) / "site"
            with self.assertRaises(ValueError):
                build.build(out, build.RELEASE)
            self.assertFalse(out.exists())

    def test_no_private_details(self):
        for field, value in (
            ("benchmarks", {}),
            ("requests", []),
            ("coverage", 0.123456),
            ("id", "unexpected"),
            ("scenes", {"unexpected": 100}),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                board = build.load(f"data/{build.CURRENT}/leaderboard.json")
                board["private"]["models"][0][field] = value
                build.check_board(board)

    def test_only_the_published_release_is_shipped(self):
        for folder in ("data", "src"):
            versions = {p.name for p in (build.HERE / folder).iterdir() if p.is_dir()}
            self.assertEqual(versions, {build.RELEASE})
        board = build.load(f"data/{build.RELEASE}/leaderboard.json")
        for split in ("public", "private"):
            board[split]["version"] = "unreleased"
        with self.assertRaisesRegex(ValueError, "Inconsistent release"):
            build.check_board(board)

    def test_script_boundary(self):
        self.assertNotIn("<", build.encode({"text": "</script>"}))

    def test_reviewed_media_only(self):
        files = {check_distribution.ASSET_MANIFEST: (build.HERE / "assets.json").read_bytes()}
        for name in build.load("assets.json"):
            files[name] = (build.ROOT / name).read_bytes()
        media = check_distribution.website_media(files)
        self.assertTrue(media)
        files[next(iter(media))] = b"changed"
        with self.assertRaises(ValueError):
            check_distribution.website_media(files)
        with self.assertRaises(ValueError):
            check_distribution.check_file("website/assets/unlisted.webp", b"changed")
