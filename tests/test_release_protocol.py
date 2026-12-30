"""Synthetic regression checks. No network, credentials, released records or GPU."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cyber_decision_index import (
    approval,
    cli,
    engines,
    h20_run,
    measurement,
    proposal,
    protocol,
    review,
    suite,
)
from cyber_decision_index.demo import FirstChoice, demo
from cyber_decision_index.submission import SECRET
from tools.check_submission import ANCHOR, validate

ROOT = Path(__file__).resolve().parents[1]
PIN = "a" * 40
CONFIG = {
    "model": "user/example",
    "revision": PIN,
    "engine": "http",
    "options": {"base_url": "http://localhost:8000", "timeout": "600"},
    "profile": json.loads((ROOT / "submissions/profile.example.json").read_bytes()),
}


class ReleaseTests(unittest.TestCase):
    def test_extra_family_is_audited(self):
        s = demo()
        s.labels = {
            "task": [
                (str(i), [(("task", 2 * i), ["yes"]), (("task", 2 * i + 1), ["no"])])
                for i in range(11)
            ]
        }
        s.requests = {("task", i): {} for i in range(22)}
        random, _ = review.sample(s, "test", set())
        k, j = sorted(s.requests.keys() - random.requests.keys())
        audit, groups = review.sample(s, "test", {k})
        orig = {x: "yes" for x in audit.requests if x != k}
        exceptions = {k: "context_limit"}
        result = review.agreement(groups, (orig, exceptions), ({**orig, j: "no"}, exceptions))
        self.assertEqual((result["matched"], result["sampled"]), (10, 10))
        self.assertEqual(result["additional_mismatches"], 1)
        self.assertEqual(result["next"], "rerun_public")

    def test_preflight_rejects_before_inference(self):
        args = [
            "cli",
            "pipeline",
            "--for-submission",
            "--profile",
            str(ROOT / "submissions/profile.example.json"),
            "--out",
            "unused",
            "--model",
            "user/model",
            "--revision",
            PIN,
            "--option",
            "base_url=http://localhost",
        ]
        from contextlib import redirect_stderr
        from io import StringIO

        with (
            patch.object(sys, "argv", args),
            patch.object(cli, "load", return_value=demo()),
            patch.object(cli, "evaluate") as evaluate,
            patch(
                "cyber_decision_index.model_access.check_model", side_effect=ValueError("gated")
            ) as preflight,
            redirect_stderr(StringIO()),
            self.assertRaises(SystemExit),
        ):
            cli.main()
        preflight.assert_called_once()
        evaluate.assert_not_called()

    def test_independent_execution_and_legacy_replay(self):
        from cyber_decision_index.runner import environment, write

        s = demo()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = environment(s, root, CONFIG)
            b = environment(s, root, CONFIG)
            self.assertNotEqual(a["execution"]["id"], b["execution"]["id"])
            write(root / "environment.json", a)
            self.assertEqual(environment(s, root, CONFIG), a)
            with patch("cyber_decision_index.runner.runtime", return_value={}):
                with self.assertRaises(ValueError):
                    environment(s, root, CONFIG)
                self.assertEqual(environment(s, root, None), a)
            a["execution"]["protocol"]["toolkit_version"] = "0.3.13"
            a["execution"]["runtime"]["toolkit"] = "0.3.13"
            write(root / "environment.json", a)
            self.assertEqual(environment(s, root, None), a)
            with self.assertRaisesRegex(ValueError, "fresh run"):
                environment(s, root, CONFIG)
            a["execution"]["protocol"]["aggregation"] = {}
            write(root / "environment.json", a)
            with self.assertRaisesRegex(ValueError, "fresh run"):
                environment(s, root, None)
            a.pop("execution")
            write(root / "environment.json", a)
            self.assertEqual(environment(s, root, None), a)

    def test_community_deployment(self):
        from cyber_decision_index.profile import community

        community(CONFIG, operator=True)
        with self.assertRaises(ValueError):
            community({**CONFIG, "engine": "python:call"})
        with self.assertRaises(ValueError):
            community({**CONFIG, "options": {**CONFIG["options"], "image_policy": "fit-1568"}})
        with self.assertRaises(ValueError):
            community({**CONFIG, "options": {"base_url": "https://example.org"}}, operator=True)

    def test_identity(self):
        alt = {**CONFIG, "options": {**CONFIG["options"], "served_model_name": "local"}}
        self.assertEqual(protocol.identity(CONFIG), protocol.identity(alt))
        review.match_config(CONFIG, alt)
        self.assertNotEqual(
            protocol.identity(CONFIG), protocol.identity({**CONFIG, "revision": "f" * 40})
        )
        eng = engines.build(alt)
        self.addCleanup(eng.close)
        self.assertEqual(eng.model, "local")
        self.assertEqual(protocol.protocol()["aggregation"]["exclusive"], 0.4)
        self.assertFalse(SECRET.search("risk-ranking-under-incomplete-coverage"))
        self.assertTrue(SECRET.search("hf_" + "z" * 24))

    def test_phase_isolation_and_replay(self):
        s = demo()
        jobs = [("public", b, i) for b, i in s.requests]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)

            def call(stage, eng=None):
                return h20_run.phase(
                    p, stage, jobs, {"public": s}, {"evaluation_id": "example"}, eng
                )

            for stage in ("a", "b"):
                _, data = call(stage, FirstChoice("demo"))
                self.assertEqual(data, call(stage)[1])
            (p / "b" / "attempts.jsonl").write_bytes((p / "a" / "attempts.jsonl").read_bytes())
            with self.assertRaisesRegex(ValueError, "Wrong phase"):
                call("b")

    def test_first_attempt(self):
        rows = [
            {"status": "error", "reason": "ReadTimeout", "elapsed_ms": 600000},
            {"status": "ok", "elapsed_ms": 120001},
            {"status": "ok", "elapsed_ms": 150},
        ]
        r = measurement.stats(rows)
        self.assertEqual((r["planned"], r["late"], r["on_time"], r["mean_ms"]), (3, 1, 1, 150))

    def test_h20_interruption(self):
        import httpx

        s = demo()
        b, k = next(iter(s.requests))
        jobs = [("public", b, k)]

        def fail(*args):
            raise httpx.ConnectError("offline")

        with tempfile.TemporaryDirectory() as tmp:

            def run(engine):
                return h20_run.phase(
                    Path(tmp), "full-0", jobs, {"public": s}, {"evaluation_id": "a"}, engine
                )

            with self.assertRaisesRegex(ValueError, "Retryable"):
                run(fail)
            (first, last), report = run(FirstChoice("demo"))
            self.assertEqual(first[jobs[0]]["reason"], "ConnectError")
            self.assertEqual(last[jobs[0]]["status"], "ok")
            self.assertEqual(report["attempts"]["retries"], 1)
            self.assertEqual(run(None)[1], report)

    def test_gpu_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "samples.jsonl"
            path.write_text(
                "".join(
                    json.dumps(
                        {"utc": t, "gpu": "GPU-h20, H20, 98000, 3000", "processes": "1, 3000"}
                    )
                    + "\n"
                    for t in [0, 5, 25]
                )
            )
            self.assertEqual(
                h20_run.resource_summary(path, "GPU-h20")["review_intervals_over_15s"], 1
            )
            with self.assertRaises(ValueError):
                h20_run.resource_summary(path, "GPU-other")

    def test_local_only(self):
        with self.assertRaises(ValueError):
            h20_run.check_config(
                {**CONFIG, "options": {"base_url": "https://example.org", "timeout": "600"}}
            )

    def test_readable_approval_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for f in approval.FILES:
                (p / f).write_text("{}")
            bound = approval.binding(demo(), p, CONFIG)
            self.assertEqual(bound["protocol"]["aggregation"]["id"], "private-40-v1")
            self.assertEqual(bound["protocol"]["metric_version"], "2.0.0")

    def test_local_personal_fork(self):
        digest = "d" * 64
        score = {
            "index": 5,
            "valid_units": 8676,
            "units": 8676,
            "confidence": None,
            "ranking": None,
            "version": suite.VERSION,
            "scoring_policy": protocol.PUBLISHED,
            "probability_count": 0,
            "answered": 1,
            "statuses": {"ok": 1},
        }
        with patch.object(
            proposal, "check_model", return_value="https://huggingface.co/user/example/tree/" + PIN
        ):
            row, body = proposal.render(
                CONFIG,
                score,
                {
                    "name": "Example",
                    "settings": "BF16",
                    "recipe": "Readme",
                    "permissions": "Research",
                },
            )
        base = (ROOT / "submissions/README.md").read_text()
        new = base.replace(ANCHOR, "\n" + row + ANCHOR)
        validate(base, new)
        from cyber_decision_index.review import check_claim

        self.assertEqual(len(check_claim(row, CONFIG, score)), 64)
        self.assertNotIn("ACI-", row)
        with self.assertRaises(ValueError):
            check_claim(row.replace("5.000000", "6.000000"), CONFIG, score)
        with self.assertRaises(ValueError):
            check_claim(row.replace(PIN, "b" * 40), CONFIG, score)
        for text in [
            new.replace("Pending", "Approved"),
            new + "\n",
            new.replace("5.000000", "105.000000"),
            new.replace("Pending", "Pending (private)"),
        ]:
            with self.assertRaises(ValueError):
                validate(base, text)
        with self.assertRaises(ValueError):
            proposal.github_target("git@github.com:org/base.git", "org/base")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            # Even if URL rewriting breaks, git may only use file transports.
            env = {
                "HOME": tmp,
                "GIT_ALLOW_PROTOCOL": "file",
                "GIT_CONFIG_NOSYSTEM": "1",
                "PATH": tmp + os.pathsep + os.environ["PATH"],
            }
            with patch.dict(os.environ, env, clear=True):

                def git(*args):
                    return subprocess.check_output(["git", *args], cwd=p, text=True).strip()

                git("init", "-q", "-b", "main")
                git("config", "user.name", "Example")
                git("config", "user.email", "dev@example.org")
                (p / "submissions").mkdir()
                (p / "submissions/README.md").write_text(base)
                git("add", "submissions")
                git("commit", "-qm", "base")
                git("init", "--bare", "-q", "fork")
                git("remote", "add", "origin", "git@github.com:person/fork.git")
                git("config", "--global", f"url.{p}/.insteadOf", "https://github.com/org/base.git")
                official = "agentscope-ai/AgentCyberDecisionIndex"
                git(
                    "config",
                    "--global",
                    "--add",
                    f"url.{p}/.insteadOf",
                    f"https://github.com/{official}.git",
                )
                git(
                    "config",
                    "--global",
                    f"url.{p}/fork.insteadOf",
                    "git@github.com:person/fork.git",
                )
                (p / "gh").write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
                (p / "gh").chmod(0o700)
                default = proposal.publish(
                    p, row, body, digest, "github", topic="test-default"
                ).splitlines()
                self.assertEqual(default[default.index("--repo") + 1], official)
                self.assertEqual(default[default.index("--base") + 1], "main")
                self.assertEqual(default[default.index("--head") + 1], "person:test-default")
                with self.assertRaisesRegex(ValueError, "separate personal fork"):
                    proposal.github_target(f"https://github.com/{official}.git", official)
                args = proposal.publish(
                    p, row, body, digest, "github", upstream="org/base"
                ).splitlines()
                self.assertEqual(args[args.index("--repo") + 1], "org/base")
                self.assertEqual(args[args.index("--head") + 1], "person:submission/" + digest[:20])
                self.assertEqual(
                    git(
                        "--git-dir=fork",
                        "show",
                        "submission/" + digest[:20] + ":submissions/README.md",
                    ),
                    new.strip(),
                )
                self.assertEqual((p / "submissions/README.md").read_text(), base)
