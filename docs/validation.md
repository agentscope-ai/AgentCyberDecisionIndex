# Release checks

See the [source and wheel release checklist](maintainers/release.md) for distribution controls.

The v1.0 Public rebuild from a pinned source cache reproduces 8,676 scoring units and 13,477 requests. The SHA-256 of `units.jsonl` is `48538048d676fae07ac83fef7df44bcd6d2888973215afdb3101e3150cbe4121`. Verify all image hashes before inference. Source hosts may require separate access. A cached rebuild checks integrity independently of current download availability.

Use the [source register](../THIRD_PARTY_DATASETS.md) before rebuilding. The selection fixes the input serialization, group membership and request order. Reviewed corrections apply only when both request ID and original label match. MCPTox retains eleven response options and ten scored reference classes.

The Public and Private splits are disjoint within `v1.0`. Do not treat any score as evidence of unseen performance for models exposed to evaluation materials or prior drafts; report any such exposure. Missing responses remain in the denominator. Compare unrounded Decision scores under the same release version and scoring policy.

## Metric parity

The release name changes the manifest fingerprints. The ordered inputs, labels and Metric 2.0.0 scoring functions remain fixed. Compare the exact ordered requests, final choices, reference counts, availability, per-benchmark metrics, pillar values and unrounded totals. Validate archived receipts against their original manifests with the matching toolkit. For cross-release comparison, verify input and unit hashes before replaying exported predictions. This comparison cannot authorize a submission. Use a fresh output directory and renew approval for new inference.

MCPTox has 11 output options. Only 10 appear as reference answers. With no positives for `instruction`, full-suite Risk Ranking remains `null` for Public, Private and Full. The website reports a separate [Risk Ranking diagnostic](methodology.md#5-availability--v10-limitation) with MCPTox omitted for every model. The standard CLI and submission files retain the full suite. The five binary benchmarks in Security Detection form a separate analysis.

Public CI checks synthetic examples, contributor metadata, package inventory, restricted rubric fingerprints, links and wheel integrity without accessing restricted data. Authorized maintainers separately exercise the pinned source cache, full manifests, controlled receipts and independently deployed checkpoint. Neither a demo nor a green public build implies complete release approval.
