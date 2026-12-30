"""Check repository-local inline Markdown links and explicit section references."""

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]


def check_figure(path, board):
    """Read the two reviewed charts in rank order, including their rounded Public scores."""
    labels = [e.text or "" for e in ElementTree.parse(path).iter() if e.tag.endswith("}text")]
    rows = [i for i, label in enumerate(labels) if re.match(r"^\s*\d+\.\s+\S", label)]
    public = {m["id"]: m["index"] for m in board["public"]["models"]}
    models = board["private"]["models"]
    if len(rows) != len(models) or len(public) != len(models):
        raise ValueError(f"Wrong leaderboard size in {path.name}")
    for rank, (offset, model) in enumerate(zip(rows, models), 1):
        name = (
            model["name"]
            .replace("Cloudflare Clef", "Clef")
            .replace("Microsoft Decision", "MS Decision")
            .replace("Guardian 1 Decider", "Guardian 1")
            .replace("Decider Flash", "Flash")
            .replace("Luna Decisions", "Luna")
        )
        if " ".join(labels[offset].split()) != f"{rank}. {name}" or labels[
            offset + 1 : offset + 3
        ] != [f"{model['index']:.2f}", f"{public[model['id']]:.1f}"]:
            raise ValueError(f"Stale leaderboard in {path.name} at rank {rank}")


def release_docs(root):
    """Check the Public unit counts and the tracked README assets without network access."""
    spec = root / "cyber_decision_index/data/v1.0/public.json"
    spec_fields = json.loads(spec.read_bytes())
    official = spec_fields["benchmarks"]
    expected = {name: b["units"] for name, b in official.items()}
    for doc, column, count in [("docs/methodology.md", 2, 4), ("THIRD_PARTY_DATASETS.md", 1, 2)]:
        rows = {}
        for line in (root / doc).read_text(encoding="utf-8").splitlines():
            fields = [f.strip() for f in line.split("|")]
            if line.startswith("|") and len(fields) > count and fields[column] in expected:
                name = fields[column]
                if name in rows:
                    raise ValueError(f"Duplicate benchmark in {doc}")
                rows[name] = int(fields[count].replace(",", ""))
        if rows != expected:
            raise ValueError(f"Public inventory mismatch in {doc}")
    reporting = (
        "https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/"
        "configure-vulnerability-reporting/configure-for-a-repository"
    )
    checklist = (root / "docs/maintainers/release.md").read_text(encoding="utf-8")
    if f"[private reporting]({reporting})" not in checklist:
        raise ValueError("Check the GitHub private reporting link")
    if spec_fields["version"] != "v1.0.0":
        raise ValueError("Public must use the published Index release")
    for doc in ("README.md", "README.zh-CN.md", "docs/suite.md"):
        if spec_fields["version"] not in (root / doc).read_text(encoding="utf-8"):
            raise ValueError(f"Missing release version in {doc}")
    credit = "Agent Cyber Decision Index Team"
    if f'name: "{credit}"' not in (root / "CITATION.cff").read_text(encoding="utf-8"):
        raise ValueError("Check the author in CITATION.cff")
    board = json.loads((root / "website/data/v1.0.0/leaderboard.json").read_bytes())
    for doc in ("README.md", "README.zh-CN.md"):
        text = (root / doc).read_text(encoding="utf-8")
        if "{{" + credit + "}}" not in text or ".[rebuild,review,dev]" not in text:
            raise ValueError(f"Check author and development instructions in {doc}")
        for ref in re.findall(r'<img src="([^"]+)"', text):
            path = (root / ref).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"Unexpected or missing image in {doc}")
        if (
            text.count("<!-- external-board:start -->") != 1
            or text.count("<!-- external-board:end -->") != 1
        ):
            raise ValueError(f"Missing reviewed leaderboard in {doc}")
        block = text.split("<!-- external-board:start -->")[1].split("<!-- external-board:end -->")[
            0
        ]
        suffix = "_en" if doc == "README.md" else ""
        asset = f"docs/assets/fig00_hero_leaderboard_v10{suffix}.svg"
        if re.findall(r'<img src="([^"]+)"', block) != [asset]:
            raise ValueError(f"Unexpected leaderboard image in {doc}")
        check_figure(root / asset, board)
    target = "agentscope-ai/AgentCyberDecisionIndex"
    pages = "https://agentscope-ai.github.io/AgentCyberDecisionIndex/"
    for doc in (
        "README.md",
        "README.zh-CN.md",
        "CITATION.cff",
        "pyproject.toml",
        "docs/release-v1.0.0.md",
    ):
        text = (root / doc).read_text(encoding="utf-8")
        if pages not in text or f"https://github.com/{target}" not in text:
            raise ValueError(f"Wrong release links in {doc}")
    if f"--upstream {target}" not in (root / "docs/submit.md").read_text(encoding="utf-8"):
        raise ValueError("Missing official PR target")
    for doc, example in [("CITATION.cff", "<ORG>"), ("SECURITY.md", "<your-domain>")]:
        if example in (root / doc).read_text(encoding="utf-8"):
            raise ValueError(f"Replace publishing placeholder in {doc}")


def check():
    release_docs(ROOT)
    paths = list(ROOT.glob("*.md"))
    for folder in ("docs", "submissions", ".github", "website"):
        paths.extend((ROOT / folder).rglob("*.md"))
    errors = []
    for page in paths:
        body = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.DOTALL)
        for match in re.finditer(r"\[[^]\n]*\]\(([^)\s]+)\)", body):
            link = urlsplit(match[1])
            if link.scheme or link.netloc:
                continue
            dest = (page.parent / unquote(link.path)).resolve() if link.path else page
            if not dest.is_relative_to(ROOT) or not dest.exists():
                errors.append((page.relative_to(ROOT), match[1]))
            elif link.fragment and dest.suffix == ".md":
                headings = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.MULTILINE)
                if unquote(link.fragment) not in {
                    re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings
                }:
                    errors.append((page.relative_to(ROOT), match[1]))
    if errors:
        raise SystemExit("\n".join(f"{page} -> {link}" for page, link in errors))
    print(f"Checked relative links in {len(paths)} pages")


if __name__ == "__main__":
    check()
