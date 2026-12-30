import argparse
import json
import subprocess
from pathlib import Path
from zipfile import BadZipFile

from .demo import demo
from .metric_versions import CURRENT_VERSION, VERSIONS, resolve
from .runner import evaluate, score_predictions
from .scoring import LEGACY_POLICY, SCORING_POLICY
from .suite import load


def main():
    parser = argparse.ArgumentParser(prog="cyber-decision-index")
    commands = parser.add_subparsers(dest="command", required=True)
    access = commands.add_parser(
        "check-model", help="check anonymous HF access before running Public"
    )
    access.add_argument("--model", required=True)
    access.add_argument("--revision", required=True)
    source = argparse.ArgumentParser(add_help=False)
    group = source.add_mutually_exclusive_group()
    group.add_argument(
        "--dir", type=Path, default=Path("work/v1.0/public"), help="Public bundle directory"
    )
    group.add_argument("--demo", action="store_true", help="use synthetic examples only")

    def metric_options(cmd, legacy=False):
        group = cmd.add_mutually_exclusive_group()
        group.add_argument("--metric-version", choices=VERSIONS, help=f"default: {CURRENT_VERSION}")
        group.add_argument(
            "--scoring-policy",
            choices=[*VERSIONS.values()] + ([LEGACY_POLICY] if legacy else []),
            help="explicit protocol ID for offline replay",
        )

    commands.add_parser("metric-versions", help="list the available scoring protocols")
    offline = commands.add_parser(
        "score-predictions",
        parents=[source],
        help="rescore a complete prediction JSONL offline without submitting it",
    )
    offline.add_argument(
        "--compact", action="store_true", help="read v1.0 Public decision ordinals"
    )
    metric_options(offline)
    offline.add_argument("--predictions", required=True, type=Path)
    suite = commands.add_parser("suite", help="check the frozen Public bundle")
    actions = suite.add_subparsers(dest="action", required=True)
    actions.add_parser("verify", parents=[source])
    build = actions.add_parser(
        "rebuild", help="rebuild Public from pinned upstream files or a local ZIP"
    )
    build.add_argument("--work", type=Path, default=Path("work/v1.0"))
    build.add_argument(
        "--source", type=Path, help="install a local v1.0 Public ZIP instead of rebuilding"
    )
    build.add_argument(
        "--offline", action="store_true", help="read verified upstream files only from cache"
    )
    build.add_argument("--cache", type=Path, help="source cache (default: WORK/sources)")
    build.add_argument(
        "--workers",
        type=int,
        choices=range(1, 17),
        metavar="N",
        default=4,
        help="parallel downloads, 1–16 (default: 4)",
    )
    submit = commands.add_parser(
        "package", parents=[source], help="check and package Public evidence for review"
    )
    submit.add_argument("--out", required=True, type=Path, help="completed Public run directory")
    submit.add_argument(
        "--archive", required=True, type=Path, help="new output ZIP outside the run"
    )
    proposal = commands.add_parser(
        "submit", parents=[source], help="check a local Public run and prepare a Pending PR"
    )
    inputs = proposal.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--run", type=Path, help="completed local Public run directory")
    inputs.add_argument("--archive", type=Path, help="optional local ZIP instead of --run")
    proposal.add_argument("--details", type=Path, required=True)
    proposal.add_argument("--out", type=Path, required=True)
    proposal.add_argument(
        "--compact", action="store_true", help="preview minimal Public decisions locally"
    )
    proposal.add_argument("--publish-compact", metavar="OWNER/DATASET")
    proposal.add_argument("--confirm-disclosure", metavar="PREVIEW_SHA256")
    proposal.add_argument("--upload", metavar="OWNER/DATASET")
    proposal.add_argument("--confirm-upload", action="store_true")
    proposal.add_argument(
        "--upstream",
        help="GitHub target for a personal fork (default: agentscope-ai/AgentCyberDecisionIndex)",
    )
    proposal.add_argument("--open-pr", choices=["agit", "github"])
    proposal.add_argument("--agit-topic", help="existing Agit topic for updating this submission")
    proposal.add_argument("--repo", type=Path, default=Path("."))
    proposal.add_argument("--confirm-public", action="store_true")
    fetch = commands.add_parser(
        "fetch-evidence", parents=[source], help="verify a pinned private Dataset ZIP"
    )
    fetch.add_argument("--dataset", required=True)
    fetch.add_argument("--revision", required=True)
    fetch.add_argument("--sha256", required=True)
    fetch.add_argument("--out", type=Path, required=True)
    approve = commands.add_parser(
        "approve", parents=[source], help="replay and sign a passing Public audit"
    )
    approve.add_argument(
        "--public-run",
        dest="submission",
        type=Path,
        required=True,
        help="maintainer full Public run",
    )
    approve.add_argument(
        "--claim", type=Path, required=True, help="Pending registry row as plain text"
    )
    approve.add_argument("--audit-dir", type=Path, required=True)
    approve.add_argument("--reviewer", required=True)
    approve.add_argument("--signing-key", type=Path, required=True, help="protected Ed25519 PEM")
    approve.add_argument("--out", type=Path, required=True, help="new approval JSON file")
    for name, help_text in [
        ("run", "run or resume inference"),
        ("score", "validate and rescore saved results offline"),
        ("pipeline", "run and score"),
        ("review", "independently audit Public or run maintainer-only Private"),
    ]:
        cmd = commands.add_parser(name, parents=[source], help=help_text)
        cmd.add_argument("--out", required=True, type=Path)
        if name == "review":
            cmd.add_argument(
                "--public-run",
                dest="submission",
                type=Path,
                required=True,
                help="maintainer full Public run",
            )
            cmd.add_argument("--approval", type=Path, help="signed Public approval for Private")
            cmd.add_argument("--verification-key", type=Path, help="trusted reviewer public PEM")
            mode = cmd.add_mutually_exclusive_group(required=True)
            mode.add_argument("--seed", help="sample after pinning the submission")
            mode.add_argument("--private-dir", type=Path, help="trusted frozen Private bundle")
        if name == "score":
            metric_options(cmd, legacy=True)
            cmd.add_argument(
                "--check",
                action="store_true",
                help="check Public evidence without granting approval",
            )
        else:
            cmd.add_argument(
                "--profile",
                type=Path,
                help="deployment profile JSON required for submission and review",
            )
            cmd.add_argument(
                "--served-model-name", help="Local HTTP routing alias, separate from HF identity"
            )
            if name != "review":
                cmd.add_argument(
                    "--for-submission",
                    action="store_true",
                    help="Check HF and the submission profile before inference",
                )
            cmd.add_argument("--engine", default="http", help="http or module:Class")
            cmd.add_argument("--model", required=True)
            cmd.add_argument("--revision", required=True, help="immutable model revision")
            cmd.add_argument(
                "--option",
                action="append",
                default=[],
                metavar="KEY=VALUE",
                help="public engine setting, recorded verbatim",
            )
    args = parser.parse_args()
    if args.command == "metric-versions":
        print(
            json.dumps(
                {
                    "published": SCORING_POLICY,
                    "metric_version": CURRENT_VERSION,
                    "versions": VERSIONS,
                },
                indent=2,
            )
        )
        return
    if args.command in ("score", "score-predictions"):
        args.scoring_policy = resolve(args.metric_version or args.scoring_policy or SCORING_POLICY)
    try:
        if args.command == "check-model":
            from .model_access import check_model

            print(check_model(args.model, args.revision))
            return
        if args.command == "suite" and args.action == "rebuild":
            from .build import rebuild

            print(
                json.dumps(
                    rebuild(
                        args.work,
                        args.source,
                        offline=args.offline,
                        cache=args.cache,
                        workers=args.workers,
                    ),
                    indent=2,
                )
            )
            return
        if args.command in ("review", "approve") and args.demo:
            raise ValueError("Community review requires the complete Public suite")
        package = demo() if args.demo else load(args.dir)
        if (
            args.command in ("score", "score-predictions")
            and not args.demo
            and args.scoring_policy != SCORING_POLICY
        ):
            raise ValueError(
                "This frozen release has revised baselines and ten MCPTox reference classes. Use the archived suite and matching toolkit for historical policies."
            )
        if args.command == "score-predictions" and args.compact:
            from .compact import rescore

            if args.demo or args.scoring_policy != SCORING_POLICY:
                raise ValueError("Compact replay requires the published Public suite and policy")
            result = rescore(package, args.predictions.read_bytes())
        elif args.command == "score-predictions":
            result = score_predictions(
                package, args.predictions, scoring_policy=args.scoring_policy
            )
        elif args.command in ("submit", "fetch-evidence"):
            from . import hub, proposal

            if args.demo:
                raise ValueError("Only a verified Public run can be submitted")
            result = (
                proposal.submit(args, package)
                if args.command == "submit"
                else hub.fetch(args, package)
            )
        elif args.command == "approve":
            from .model_access import validate_pin

            # Keep the signing host offline. The reviewer verifies access before staging.
            from .profile import community
            from .review import approve as sign

            community(
                json.loads((args.audit_dir / "environment.json").read_bytes())["config"],
                operator=True,
            )
            pin = json.loads((args.submission / "environment.json").read_bytes())["config"]
            community(pin, operator=True)
            validate_pin(pin["model"], pin["revision"])

            result = sign(
                package,
                args.submission,
                args.audit_dir,
                args.reviewer,
                args.signing_key,
                args.out,
                claim=args.claim,
            )
        elif args.command == "package":
            from .submission import package as archive

            result = archive(package, args.out.resolve(), args.archive.resolve())
        elif args.command == "suite":
            result = {
                k: package.manifest[k]
                for k in ("scope", "version", "scoring_units", "planned_judgments")
            }
        else:
            config = None
            if args.command != "score":
                options = dict(item.split("=", 1) for item in args.option)
                if len(options) != len(args.option) or any(not key.strip() for key in options):
                    parser.error("Each option must have a unique nonempty key")
                if not all(s.strip() for s in (args.model, args.revision, args.engine)):
                    parser.error("Model, revision and engine must be nonempty")
                if args.engine == "http" and not options.get("base_url"):
                    parser.error("http requires --option base_url=URL")
                if "served_model_name" in options:
                    parser.error("Use --served-model-name for HTTP routing")
                if args.served_model_name is not None:
                    if args.engine != "http" or not args.served_model_name.strip():
                        parser.error("Serving aliases require HTTP and a nonempty name")
                    options["served_model_name"] = args.served_model_name
                config = {
                    "engine": args.engine,
                    "model": args.model,
                    "revision": args.revision,
                    "options": options,
                }
                if args.profile:
                    from .profile import validate_profile

                    config["profile"] = json.loads(args.profile.read_bytes())
                    validate_profile(config["profile"])
                if getattr(args, "for_submission", False):
                    from .model_access import check_model
                    from .profile import community

                    if args.demo:
                        parser.error("Community runs require Public")
                    community(config)
                    check_model(args.model, args.revision)
            if args.command == "review":
                from .model_access import validate_pin
                from .profile import community
                from .review import review

                community(config, operator=True)
                validate_pin(config["model"], config["revision"])
                result = review(
                    package,
                    args.submission,
                    args.out,
                    config,
                    seed=args.seed,
                    private_dir=args.private_dir,
                    approval=args.approval,
                    verification_key=args.verification_key,
                    maintainer=True,
                )
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return
            result = evaluate(
                package,
                args.out,
                config,
                rescore=args.command != "run",
                check=args.command == "score" and args.check,
                scoring_policy=getattr(args, "scoring_policy", SCORING_POLICY),
            )
        if args.command in ("score", "pipeline", "score-predictions") and result.get(
            "metric_version"
        ):
            from .protocol import availability

            if result["ranking"] is None:
                import sys

                print("Risk Ranking: " + availability(result), file=sys.stderr)
    except subprocess.CalledProcessError as exc:
        parser.error(
            f"Git or PR command failed ({exc.returncode}). Check access and remote history."
        )
    except (BadZipFile, OSError, KeyError, TypeError, ValueError, ImportError, RuntimeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
