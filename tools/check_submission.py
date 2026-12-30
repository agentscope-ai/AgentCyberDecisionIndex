"""Validate a one-row contribution from a trusted checkout. Never import PR code."""

import argparse
import re
import subprocess

from cyber_decision_index.metric_versions import PUBLISHED
from cyber_decision_index.model_access import check_model, validate_pin
from cyber_decision_index.proposal import field

REGISTRY = "submissions/README.md"
ANCHOR = "\n\nThe [validation snapshot]"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate(old, new, online=False):
    require(old.count(ANCHOR) == 1, "Unknown base registry format")
    before, after = old.split(ANCHOR)
    require(
        new.startswith(before + "\n") and new.endswith(ANCHOR + after),
        "Keep existing entries and append one row",
    )
    line = new[len(before) + 1 : -len(ANCHOR + after)]
    require(
        "\n" not in line and "\r" not in line and line.startswith("| ") and line.endswith(" |"),
        "Expected a single row",
    )
    fields = line[2:-2].split(" | ")
    require(len(fields) == 10, "Expected ten columns")
    name, link, settings, configuration, coverage, policy, score, ranking, confidence, status = (
        fields
    )
    field(name)
    field(settings)
    pin = re.fullmatch(
        r"\[`([0-9a-f]{40})`\]\(https://huggingface\.co/([\w.-]+/[\w.-]+)/tree/\1\)", link
    )
    require(pin, "Use the canonical checkpoint link")
    validate_pin(pin[2], pin[1])
    require(f"| {name} | {link} | {settings} |" not in old, "Duplicate configuration")
    require(
        re.fullmatch(r"`[0-9a-f]{64}`", configuration) and configuration not in old,
        "Invalid or duplicate configuration fingerprint",
    )
    count = int(coverage.split(" / ")[0].replace(",", ""))
    require(0 < count <= 8676 and coverage == f"{count:,} / 8,676", "Invalid coverage")
    require(policy == f"`{PUBLISHED}`", "Unexpected policy")
    for v in (score, confidence):
        if v == "N/A" and v != score:
            continue
        require(re.fullmatch(r"(?:0|[1-9]\d{0,2})\.\d{6}", v) and float(v) <= 100, "Invalid score")
    require(ranking == "N/A", "MCPTox has an unsupported reference class on this suite")
    require(
        re.fullmatch(
            r"Pending(?: \(\[predictions\]\(https://huggingface\.co/datasets/[\w.-]+/[\w.-]+/resolve/[0-9a-f]{40}/public-v0\.3\.4/[0-9a-f]{64}\.jsonl\)\))?",
            status,
        )
        and ".." not in status,
        "Invalid status or public link",
    )
    if online:
        check_model(pin[2], pin[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("head")
    args = parser.parse_args()

    def git(*cmd):
        return subprocess.check_output(["git", *cmd])

    for rev in (args.base, args.head):
        require(re.fullmatch("[0-9a-f]{40}", rev), "Expected a commit SHA")
    base = git("merge-base", args.base, args.head).decode().strip()
    files = git("diff", "--no-renames", "--name-only", "-z", base, args.head).split(b"\0")[:-1]
    if REGISTRY.encode() not in files:
        return
    require(files == [REGISTRY.encode()], "Separate code changes from submissions")

    def registry(rev):
        obj = rev + ":" + REGISTRY
        require(
            git("ls-tree", rev, REGISTRY).startswith(b"100644 blob ")
            and int(git("cat-file", "-s", obj)) < 2_000_000,
            "Expected a regular registry",
        )
        return git("show", obj).decode()

    require(registry(args.base) == registry(base), "Registry changed. Rebase and validate again.")
    validate(registry(base), registry(args.head), online=True)


if __name__ == "__main__":
    main()
