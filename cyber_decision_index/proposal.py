"""Render a Pending submission. Publish only explicitly selected aggregate fields."""

import json
import os
import re
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from . import compact, hub
from .model_access import check_model
from .profile import community
from .protocol import identity
from .submission import FILES, SECRET

GITHUB_UPSTREAM = "agentscope-ai/AgentCyberDecisionIndex"


def field(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w .,+()/=:-]{1,300}", value):
        raise ValueError("Use short single-line public metadata without markup")
    if (
        not value.strip()
        or SECRET.search(value)
        or "://" in value
        or re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b|(?:^| )/(?:home|root|mnt|tmp)/", value)
    ):
        raise ValueError("Never include credentials or addresses in public metadata")
    return value


def render(config, score, details):
    name, settings, recipe, rights = [
        field(details[k]) for k in ("name", "settings", "recipe", "permissions")
    ]
    revision = field(config["revision"])
    link = check_model(config["model"], revision)
    from .protocol import availability

    policy = score["scoring_policy"]
    configuration = identity(config)
    index = "{:.6f}".format(score["index"])

    def diagnostic(key):
        return "N/A" if score[key] is None else "{:.6f}".format(score[key]["index"])

    row = (
        f"| {name} | [`{revision}`]({link}) | {settings} | `{configuration}` | "
        f"{score['valid_units']:,} / {score['units']:,} | `{policy}` | {index} | "
        f"{diagnostic('ranking')} | {diagnostic('confidence')} | Pending |"
    )
    body = f"""Request independent Public review of {name} on Agent Cyber Decision Index v1.0.
{row}

Configuration ID: {configuration}.
Risk Ranking availability: {availability(score)}.
Probability vectors / answered requests: {score["probability_count"]} / {score["answered"]}.
Statuses: {json.dumps(score["statuses"], sort_keys=True)}.
Independent deployment recipe: {recipe}.
Maintainers must deploy the public weights and measure Private quality and H20 latency.
Permissions and restrictions: {rights}.
Only aggregate results are submitted. Do not post run files, credentials or private locations.
"""
    return row, body


def github_target(origin, upstream):
    pattern = r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9._-]{0,99}"
    match = re.fullmatch(r"(?:git@github\.com:|https://github\.com/)(" + pattern + ")", origin)
    if (
        not match
        or not re.fullmatch(pattern, upstream or "")
        or ".." in upstream
        or upstream.endswith(".git")
    ):
        raise ValueError("Use a personal github.com fork and --upstream OWNER/REPO")
    owner = match[1].split("/")[0]
    if owner.lower() == upstream.lower().split("/")[0]:
        raise ValueError("A separate personal fork is required")
    return owner


def publish(repo, row, body, digest, backend, topic=None, upstream=None):
    """Build a one-row commit from target main without changing the user's checkout."""

    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "ACI_HF_DATASET", "CDI_API_KEY"}
    }

    def git(*args, cwd=repo):
        return subprocess.run(
            ["git", *args], cwd=cwd, env=env, text=True, capture_output=True, check=True
        ).stdout.strip()

    path = "submissions/README.md"
    branch = topic or "submission/" + digest[:20]
    if (
        not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9/_-]{0,100}", branch)
        or "//" in branch
        or branch.endswith("/")
    ):
        raise ValueError("Invalid review topic")
    title = "Submit " + row.split("|")[1].strip() + " for Public review"
    origin = git("config", "--get", "remote.origin.url")
    if not re.fullmatch(r"(git@[\w.-]+:|https://[\w.-]+/)[\w.-]+/[\w.-]+", origin):
        raise ValueError("Use a credential-free SSH or HTTPS origin")
    source_url = origin
    if backend == "github":
        upstream = GITHUB_UPSTREAM if upstream is None else upstream
        owner = github_target(origin, upstream)
        source_url = f"https://github.com/{upstream}.git"
    with TemporaryDirectory() as tmp:
        git("clone", "--quiet", "--single-branch", "--branch", "main", source_url, tmp)
        if backend == "github":
            git("remote", "set-url", "origin", origin, cwd=tmp)
        registry = Path(tmp) / path
        source = registry.read_text(encoding="utf-8")
        anchor = "\n\nThe [validation snapshot]"
        if source.count(anchor) != 1 or digest in source:
            raise ValueError("Unexpected registry layout or already submitted configuration")
        registry.write_text(source.replace(anchor, "\n" + row + anchor), encoding="utf-8")
        name, email = git("config", "user.name"), git("config", "user.email")
        git(
            "-c",
            "user.name=" + name,
            "-c",
            "user.email=" + email,
            "commit",
            "-m",
            title,
            "-m",
            body,
            "--",
            path,
            cwd=tmp,
        )
        if backend == "agit":
            result = subprocess.run(
                [
                    "git",
                    "push",
                    "origin",
                    "HEAD:refs/for/main/" + branch,
                    "-o",
                    "title=" + title,
                    "-o",
                    "description=" + body.replace("\n", " "),
                ],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            match = re.search(r"https://[\w./-]+/codereview/\d+", result.stdout + result.stderr)
            if not match:
                raise RuntimeError("Push returned no MR URL. Inspect remote before retrying.")
            return match.group()
        git("push", "origin", "HEAD:refs/heads/" + branch, cwd=tmp)
        return subprocess.run(
            [
                "gh",
                "pr",
                "create",
                "--repo",
                upstream,
                "--base",
                "main",
                "--head",
                f"{owner}:{branch}",
                "--title",
                title,
                "--body",
                body,
            ],
            cwd=tmp,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()


def submit(args, suite):
    run = getattr(args, "run", None)
    if run is not None and (args.upload or args.confirm_upload):
        raise ValueError("Optional private transfers require an explicit --archive")
    target = getattr(args, "publish_compact", None)
    confirm = getattr(args, "confirm_disclosure", None)
    if bool(target) != bool(confirm) or (target and args.upload):
        raise ValueError(
            "Publish compact results separately with --confirm-disclosure PREVIEW_SHA256"
        )
    export = None
    with TemporaryDirectory() as tmp:
        if run is not None:
            # Only inspect a local snapshot. Never execute an engine from metadata.
            for name in FILES:
                src = run / name
                if src.is_symlink() or not src.is_file() or src.stat().st_size > hub.MAX_BYTES:
                    raise ValueError(f"Expected a regular local {name}")
                (Path(tmp) / name).write_bytes(src.read_bytes())
            config, score = hub.checked_run(suite, Path(tmp))
            if target or getattr(args, "compact", False):
                export = compact.encode_run(suite, Path(tmp) / "results.jsonl", config, score)
        else:
            if args.archive.stat().st_size > hub.MAX_BYTES:
                raise ValueError("Archive too large")
            data = args.archive.read_bytes()
            path = Path(tmp) / "submission.zip"
            path.write_bytes(data)
            config, score = hub.checked(suite, path)
            if target or getattr(args, "compact", False):
                export = compact.encode(suite, path, config, score)
    community(config)
    digest = identity(config)
    row, body = render(config, score, json.loads(args.details.read_bytes()))
    if args.upload and args.upload.lower() in body.lower():
        raise ValueError("Keep the Dataset locator out of public details")
    if args.upload and not args.confirm_upload:
        raise ValueError("Confirm dataset access and evidence disclosure with --confirm-upload")
    if getattr(args, "agit_topic", None) and args.open_pr != "agit":
        raise ValueError("--agit-topic requires --open-pr agit")
    if args.open_pr and not args.confirm_public:
        raise ValueError("Inspect the generated fields before passing --confirm-public")
    upstream = getattr(args, "upstream", None)
    if args.open_pr == "github":
        import shutil

        if upstream is None:
            upstream = GITHUB_UPSTREAM

        if not shutil.which("gh"):
            raise ValueError("Install and authenticate GitHub CLI first")
        github_target(
            subprocess.check_output(
                ["git", "config", "--get", "remote.origin.url"], cwd=args.repo, text=True
            ).strip(),
            upstream,
        )
    elif upstream:
        raise ValueError("--upstream requires --open-pr github")
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    result = {"configuration_id": digest, "index": score["index"]}
    if run is None:
        result["sha256"] = sha256(data).hexdigest()
    if export is not None:
        checksum = sha256(export).hexdigest()
        result["compact_sha256"] = checksum
        (args.out / "predictions.jsonl").write_bytes(export)
        if target:
            if checksum != confirm:
                raise ValueError("Disclosure digest does not match the local preview")
            link = compact.upload(hub.client(), target, export)
            result["compact_url"] = link
            row = row.replace("Pending |", f"Pending ([predictions]({link})) |")
            body = (
                body.replace("Pending |", f"Pending ([predictions]({link})) |")
                + f"Public ordinals SHA-256 {checksum}.\n"
            )
    (args.out / "row.md").write_text(row + "\n", encoding="utf-8")
    (args.out / "pr.md").write_text(body, encoding="utf-8")
    if args.upload:
        revision = hub.transfer(hub.client(), args.upload, data)
        result["revision"] = revision
        (args.out / "restricted.json").write_text(json.dumps(dict(result, dataset=args.upload)))
    if args.open_pr:
        result["url"] = publish(
            args.repo.resolve(), row, body, digest, args.open_pr, args.agit_topic, upstream
        )
    return result
