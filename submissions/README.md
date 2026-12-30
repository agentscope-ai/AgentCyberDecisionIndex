# Submit or update a model

1. Use [public, ungated HF weights](../docs/participate.md) pinned to a commit. Check [source terms](../THIRD_PARTY_DATASETS.md). Provide reproducible settings, deployment instructions and permission limits.
2. Run Public under the submission profile. Verify with `score --check`. Use [submit --run](../docs/submit.md) to generate the row, including a configuration fingerprint, coverage, policy and diagnostics. Report exceptions by benchmark.
3. Append only one Pending row. Complete the [PR checklist](../.github/pull_request_template.md). No ZIP, storage URL or evidence ID is required. Keep local results private. Authorized compact predictions are optional.
4. Maintainers [deploy independently](../docs/maintainers/review.md), check Public and complete Private and single-H20 timing before listing. The PR score is a claim, never a ranking input.

| Model and mode | Immutable revision | Engine and settings | Configuration fingerprint | Valid units / 8,676 | Scoring policy | Public Index | Risk Ranking | Confidence Reliability | Status |
| --- | --- | --- | --- | ---: | --- | ---: | ---: | ---: | --- |

The [validation snapshot](../docs/validation.md) is maintained separately from this registry. A pull request does not automatically modify the live leaderboard.
