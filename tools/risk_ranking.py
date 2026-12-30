"""Reproduce the v1.0 leaderboard's supplemental Risk Ranking on a complete local run."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

from cyber_decision_index import review, scoring, suite


def ranking_panel(bundle, choices, probabilities):
    """Keep one fixed exclusion for every model. Never change the original suite or scores."""
    spec = {b: v for b, v in bundle.manifest["benchmarks"].items() if b != "MCPTox"}
    if "MCPTox" not in bundle.labels or len({v["scene"] for v in spec.values()}) != 6:
        raise ValueError("Expected the six-scenario v1.0 suite with MCPTox")
    if not choices or choices.keys() != probabilities.keys():
        raise ValueError("Risk Ranking needs probabilities for every returned decision")
    subset = replace(
        bundle,
        manifest={**bundle.manifest, "benchmarks": spec},
        requests={k: v for k, v in bundle.requests.items() if k[0] in spec},
        labels={b: bundle.labels[b] for b in spec},
    )
    result = scoring.score(
        subset,
        {k: v for k, v in choices.items() if k in subset.requests},
        {k: v for k, v in probabilities.items() if k in subset.requests},
    )
    if result["ranking"] is None:
        raise ValueError("A remaining benchmark has undefined Risk Ranking")
    return result["ranking"]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dir", type=Path, required=True, help="Rebuilt Public suite")
    cli.add_argument("--run", type=Path, required=True, help="Local evaluation directory")
    args = cli.parse_args()
    public = suite.load(args.dir)
    probabilities = {}
    choices, _ = review.answers(public, args.run, probabilities)
    result = ranking_panel(public, choices, probabilities)
    print(json.dumps({"excluded_benchmarks": ["MCPTox"], "public": result}, allow_nan=False))


if __name__ == "__main__":
    main()
