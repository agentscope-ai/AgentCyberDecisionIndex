"""Build the standalone public leaderboard from reviewed sources, entirely offline."""

import argparse
import base64
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.pages import APPROVED

RELEASE = "v1.0.0"
CURRENT = RELEASE
MODULES = (
    "leaderboard",
    "catalog",
    "security",
    "risk",
    "efficiency",
    "article",
    "scenarios",
    "navigation",
)
MIME = {".woff2": "font/woff2", ".webp": "image/webp", ".gif": "image/gif", ".svg": "image/svg+xml"}


def read(name):
    path = HERE / name
    if not path.resolve().is_relative_to(HERE):
        raise ValueError("Unexpected site input")
    return path.read_text(encoding="utf-8")


def load(name):
    return json.loads(read(name))


def encode(value, *, compact=True):
    # A literal closing script tag inside a translation would terminate the script.
    return json.dumps(
        value, ensure_ascii=False, allow_nan=False, separators=(",", ":") if compact else None
    ).replace("<", r"\u003c")


def fields(row, expected):
    if not isinstance(row, dict) or set(row) != set(expected):
        raise ValueError("Unexpected fields in website data")


def check_summary(row, scenes):
    fields(row["scenes"], scenes)
    for score in (row["index"], *row["scenes"].values()):
        if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 100:
            raise ValueError("Expected numeric aggregate scores")


def check_board(board, metrics=None):
    fields(board, ("public", "private"))
    public, private = board["public"], board["private"]
    fields(private, ("version", "metric_version", "scoring_policy", "models"))
    if public["version"] != RELEASE or any(
        public[k] != private[k] for k in ("version", "metric_version", "scoring_policy")
    ):
        raise ValueError("Inconsistent release versions")
    roster = {m["id"]: m["name"] for m in public["models"]}
    scenes = set(public["scenes"])
    if (
        len(scenes) != 6
        or len(roster) != len(public["models"])
        or len(roster) != len(private["models"])
    ):
        raise ValueError("Inconsistent public roster or pillars")
    for view in (public, private):
        scores = [m["index"] for m in view["models"]]
        if scores != sorted(scores, reverse=True):
            raise ValueError("Leaderboard order differs from primary scores")
    remaining = dict(roster)
    for row in private["models"]:
        fields(row, ("id", "name", "coverage", "scenes", "index"))
        if row["id"] not in remaining or row["name"] != remaining.pop(row["id"]):
            raise ValueError("Unexpected model in held-out aggregates")
        check_summary(row, scenes)
        value = row["coverage"]
        if type(value) not in (float, int) or not 0 <= value <= 1 or round(value, 4) != value:
            raise ValueError("Only rounded coverage may be published")
    if metrics is not None:
        check_current_metrics(metrics, public, roster, scenes)


def check_current_metrics(metrics, public, roster, scenes):
    fields(metrics, ("public", "private"))
    for split, panel in metrics.items():
        fields(panel, ("ranking", "confidence"))
        if panel["ranking"] is not None:
            raise ValueError("MCPTox has an unsupported class on this release")
        fields(panel["confidence"], roster)
        for row in panel["confidence"].values():
            keys = ("index", "scenes")
            fields(row, keys if split == "private" else (*keys, "benchmarks"))
            check_summary(row, scenes)
            if not math.isclose(
                row["index"], sum(row["scenes"].values()) / len(scenes), abs_tol=1e-8
            ):
                raise ValueError("Inconsistent confidence aggregate")
            if split == "private":
                continue
            parts = row["benchmarks"]
            fields(parts, public["benchmarks"])
            for item in parts.values():
                fields(item, ("method", "chance", "index", "raw"))
                if (
                    item["method"] != "top_choice_brier"
                    or item["chance"] != 0
                    or type(item["raw"]) not in (int, float)
                    or not 0 <= item["raw"] <= 1
                    or type(item["index"]) not in (int, float)
                    or not math.isclose(item["index"], 100 * (1 - item["raw"]), abs_tol=1e-8)
                ):
                    raise ValueError("Invalid Brier score")
            for scene, names in public["scenes"].items():
                mean = sum(parts[b]["index"] for b in names) / len(names)
                if not math.isclose(mean, row["scenes"][scene], abs_tol=1e-8):
                    raise ValueError("Inconsistent Public confidence score")


def check_ranking_panel(panel, public):
    """The site-only diagnostic excludes one fixed benchmark across all models."""
    fields(panel, ("excluded_benchmarks", "public", "private"))
    if panel["excluded_benchmarks"] != ["MCPTox"]:
        raise ValueError("Unexpected exclusions from Risk Ranking")
    roster = {m["id"] for m in public["models"]}
    scenes = public["scenes"]
    included = set(public["benchmarks"]) - {"MCPTox"}
    if len(included) != 15 or sum(public["benchmarks"][b]["n"] for b in included) != 8139:
        raise ValueError("Unexpected Risk Ranking sample")
    for split in ("public", "private"):
        fields(panel[split], roster)
        for row in panel[split].values():
            fields(row, ("index", "scenes", "coverage" if split == "private" else "benchmarks"))
            check_summary(row, scenes)
            if not math.isclose(row["index"], sum(row["scenes"].values()) / 6, abs_tol=1e-8):
                raise ValueError("Inconsistent Risk Ranking total")
            if split == "private":
                coverage = row["coverage"]
                if (
                    type(coverage) not in (float, int)
                    or not 0 <= coverage <= 1
                    or round(coverage, 4) != coverage
                ):
                    raise ValueError("Expected rounded coverage")
                continue
            parts = row["benchmarks"]
            fields(parts, included)
            for part in parts.values():
                fields(part, ("method", "chance", "index", "raw"))
                raw, chance, index = part["raw"], part["chance"], part["index"]
                if (
                    part["method"] != "macro_ap"
                    or any(type(x) not in (int, float) for x in (raw, chance, index))
                    or not 0 <= raw <= 1
                    or chance not in (1 / 2, 1 / 3, 1 / 4)
                    or not math.isclose(
                        index, 100 * max(0, (raw - chance) / (1 - chance)), abs_tol=1e-8
                    )
                ):
                    raise ValueError("Invalid Risk Ranking AP")
            for scene, names in scenes.items():
                scores = [parts[b]["index"] for b in names if b in included]
                if not scores or not math.isclose(
                    row["scenes"][scene], sum(scores) / len(scores), abs_tol=1e-8
                ):
                    raise ValueError("Inconsistent Risk Ranking scene")


def guide_examples(guide, public):
    """Join teaching material to Public aggregates, never serialize the selection."""
    data = ROOT / "cyber_decision_index/data/v1.0"
    selection = json.loads((data / "selection.json").read_bytes())
    corrections = json.loads((data / "corrections.json").read_bytes())
    examples = load(f"data/{CURRENT}/examples.json")
    fields(selection, guide)
    fields(examples, guide)
    for name, spec in guide.items():
        rows = selection[name]
        board = public["benchmarks"][name]
        if (
            spec["units"] != len(rows)
            or len(rows) != board["n"]
            or spec["chance"] != board["chance"]
            or name not in public["scenes"][spec["scene"]]
        ):
            raise ValueError(f"Inconsistent Public guide for {name}")
        example = examples[name]
        rule = example.get("rule")
        if (
            not isinstance(rule, list)
            or len(rule) != 2
            or not all(isinstance(text, str) and text.strip() for text in rule)
        ):
            raise ValueError(f"Incomplete rule for {name}")
        prompts, options = example["prompts"], example["options"]
        if not prompts or len(options) not in (1, len(prompts)):
            raise ValueError(f"Incomplete illustration for {name}")
        for i, prompt in enumerate(prompts):
            states = prompt.get("state")
            if (
                not isinstance(states, list)
                or len(states) != 2
                or not all(
                    (isinstance(value, str) and value.strip())
                    or (isinstance(value, dict) and value)
                    for value in states
                )
            ):
                raise ValueError(f"Incomplete state for {name}")
            if prompt["answer"] not in options[i % len(options)]:
                raise ValueError(f"Unknown example answer for {name}")
        # The source register retains the full terms. The interactive guide displays attribution.
        example.pop("terms", None)
        example["requests"] = sum(len(row[2]) for row in rows)
        example["revised"] = sum(key in corrections for row in rows for key in row[2])
    if sum(e["revised"] for e in examples.values()) != len(corrections):
        raise ValueError("Unmatched Public corrections")
    return examples


def renderer():
    base = f"data/{CURRENT}"
    board = load(f"{base}/leaderboard.json")
    values = {k: load(f"{base}/{k}.json") for k in ("guide", "diagnostics", "risk", "efficiency")}
    values["profiles"] = load("data/profiles.json")
    values["metrics"] = load(f"{base}/metrics.json")
    check_board(board, values["metrics"])
    values["examples"] = guide_examples(values["guide"], board["public"])
    values["riskpanel"] = load(f"data/{CURRENT}/ranking-panel.json")
    check_ranking_panel(values["riskpanel"], board["public"])
    if set(values["guide"]) != set(board["public"]["benchmarks"]):
        raise ValueError("Guide must reference only Public benchmarks")
    if any(values[k]["split"] != "public" for k in ("diagnostics", "risk")):
        raise ValueError("Detailed diagnostics must use Public")
    if any("known" in row for row in values["efficiency"]):
        raise ValueError("Use rounded billing coverage")
    code = "".join(read(f"src/{CURRENT}/{name}.js") for name in MODULES)
    code = re.sub(r"__([A-Z]+)__", lambda m: encode(values.pop(m[1].lower())), code)
    if values:
        raise ValueError("Unused renderer inputs")
    return encode(board), code


def media():
    fonts, figures = {}, {}
    for name, digest in load("assets.json").items():
        path = ROOT / name
        if path.resolve().parent not in (HERE / "assets", ROOT / "docs/assets"):
            raise ValueError("Unexpected asset path")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Unreviewed asset: {name}")
        target = fonts if path.suffix == ".woff2" else figures
        target[path.stem] = f"data:{MIME[path.suffix]};base64," + base64.b64encode(raw).decode()
    return fonts, figures


def panels(lang):
    return [
        [
            p["title"],
            read("blog/panels/" + p["style"]),
            read("blog/panels/" + p["markup"]),
            p["duration"],
            p["frames"],
        ]
        for p in load(f"blog/{lang}.json")
    ]


def render():
    fonts, figures = media()
    styles = re.sub(r"@@([a-z-]+)@@", lambda m: fonts[m[1]], read("src/styles.css"))
    release, current = renderer()
    articles = {lang: read(f"blog/{lang}.html").removesuffix("\n") for lang in ("zh", "en")}
    parts = {
        "release": release,
        "current": current,
        "styles": styles,
        "efficiency": read("src/efficiency.css").removesuffix("\n"),
        "licenses": read("assets/fonts-LICENSE.txt").removesuffix("\n"),
        "figures": encode(figures),
        "articles": encode(articles),
        "panels": encode({lang: panels(lang) for lang in ("en", "zh")}, compact=False),
    }
    result = re.sub(r"@@([a-z]+)@@", lambda m: parts.pop(m[1]), read("src/index.html"))
    if parts:
        raise ValueError("Unused template inputs")
    return result.encode("utf-8")


def build(out, tag, archive=None):
    page = render()
    digest = hashlib.sha256(page).hexdigest()
    if tag is not None and APPROVED.get(tag) != digest:
        raise ValueError(f"Website differs from the approved release ({digest})")
    files = {"index.html": page, ".nojekyll": b""}
    out.mkdir(parents=True, exist_ok=True)
    if any(p.name not in files or p.is_symlink() for p in out.iterdir()):
        raise ValueError("Use a dedicated, empty website output directory")
    for name, data in files.items():
        (out / name).write_bytes(data)
    if archive:
        if tag is None or archive.resolve().is_relative_to(out.resolve()):
            raise ValueError("Keep the reviewed archive outside the site directory")
        archive.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(archive, "w") as z:
            for name, data in files.items():
                entry = ZipInfo(name)
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, data, compress_type=ZIP_DEFLATED)
    return digest


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--release", choices=APPROVED, default=RELEASE)
    mode.add_argument(
        "--preview", action="store_true", help="Local review only, skip the release digest"
    )
    cli.add_argument("--out", type=Path, default=ROOT / "dist/site")
    cli.add_argument("--archive", type=Path, help="Optionally produce the reviewed Pages ZIP")
    args = cli.parse_args()
    if args.preview and args.archive:
        cli.error("Cannot archive a preview")
    print(
        build(args.out, None if args.preview else args.release, args.archive),
        args.out / "index.html",
    )
