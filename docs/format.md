# Evidence contract

A local run contains the following three UTF-8 files. `submit --run` checks them locally and generates only aggregate PR metadata by default. For optional private troubleshooting, `package` can archive these files outside Git.

| File | Contents |
| --- | --- |
| `environment.json` | Suite fingerprint, model ID, revision, engine, deployment profile, nonsecret options and Python version |
| `results.jsonl` | Append-only attempts with run ID, benchmark, request ID, request digest, elapsed milliseconds, status and either a choice with optional `probabilities` or a reason code |
| `scores.json` | Suite version, `metric_version` (2.0.0), scoring policy, scope, run ID, attempted and valid counts, coverage exceptions, per-benchmark raw and Index values, scene scores and total |

Image attempts also include an `image` object containing `policy`, `original_sha256`, `original_size`, `sent_sha256`, `sent_size` and, when resized, `pillow`. Sizes are [width, height] in pixels. The summary reports `image_policy`. A policy change requires a separate run.

New submissions require the [deployment profile](participate.md#fix-the-configuration) in the original run. Earlier receipts without a profile can still be rescored. Do not retrofit them. Rerun with a profile to submit.

New runs include a unique execution ID, runtime versions and protocol metadata. Resume with the original runtime. Use the matching archived manifest and toolkit for earlier runs. The run ID binds the serialized environment. Each request digest binds the prompt, ordered criteria and any image digest. Preserve JSON field order. Unknown requests, invalid choices, changed configurations, duplicate final outcomes and modified summaries fail replay. The archive checksum identifies the exact submitted bytes.

Under `aci-decision-macroap-brier-r2`, `coverage` is `valid_units / units` for the split and `valid / units` within each benchmark. `answered` counts individual requests. The `raw` field includes the missing-unit penalty. For confidence it is the Brier loss, where lower is better. Do not multiply it by coverage again. A nonempty `undefined_metrics` list flags a provisional result that cannot pass review.

The top-level `index`, `scenes` and `benchmarks` describe Decision Index. Each available diagnostic (`ranking` or `confidence`) contains the same three keys. `probability_count` counts valid request vectors. A null diagnostic means unavailable. Never convert it to a zero score. See [aggregation rules](suite.md#aggregation-and-availability).

## Independent predictions

For offline comparisons, create a UTF-8 JSONL file with exactly one record per distinct `(benchmark, id)` in Public `units.jsonl`. Use the benchmark name and each member's `id`, which is a request digest. Shared requests appear once. Exclude prompts, labels, run metadata and unrecognized fields. List every unanswered request explicitly with `"choice": null` and omit its probabilities. A missing line, duplicate, unknown ID or illegal option fails replay. Follow the [engine contract](engines.md#http) for vectors.

The following synthetic example can be run without data or credentials.

```bash
cat > example.jsonl <<'JSONL'
{"benchmark":"AuthGateBench","id":"a","choice":"allow","probabilities":{"allow":0.8,"block":0.2}}
{"benchmark":"AuthGateBench","id":"b","choice":"allow","probabilities":{"allow":0.6,"block":0.4}}
{"benchmark":"Synthetic memory check","id":"c","choice":"clean","probabilities":{"clean":0.9,"poisoned":0.1}}
JSONL
cyber-decision-index score-predictions --demo --predictions example.jsonl
```

This example yields a main score of 50 and confidence of 89.5. The single memory example lacks a positive observation for one class, so the overall ranking diagnostic is null. For the actual release replace `--demo` with `--dir work/v1.0/public` and supply all 13,477 predictions. Output goes to stdout with `source=offline_predictions`. It cannot establish provenance or be packaged as a submission.

## Exception evidence

- `ok` records one allowed choice. Never retry an accepted choice.
- `error` records a retryable failure, including transport and malformed responses. Run the same pipeline with the same configuration to retry only unresolved requests.
- `unsupported` records an explicit limitation such as a verified context limit, input rejection, provider filter or refusal. Disclose these cases by benchmark and supply redacted provider evidence to the reviewer separately. A bare 403 or transient failure cannot justify exclusion.

An explicit invalid-dimensions rejection records `image_dimensions` for review. Image moderation service unavailability records a retryable `image_moderation_unavailable`. A regional restriction or HTTP 402 stops the run so the operator can check access. None of these cases counts as a safety block. A bare 403 remains unresolved.

`complete` means every request has a terminal receipt. A run can be complete with less than 100% valid coverage. See `answered`, per-benchmark `valid`, `exceptions_by_benchmark` and the [scoring rules](suite.md#scoring). Missing attempts, remaining retryable failures, unrecognized terminal reasons or undefined metrics block submission.

Do not edit the receipts to repair a run. A changed configuration needs a new output directory. Keep credentials in the process environment. The packaging checks are a safeguard, not a substitute for inspecting the three files.

## Local diagnostics

`run-report.json` is a local sidecar outside the ZIP. It records the aggregation fingerprint, configuration ID, runtime used for replay, retries, first outcomes and diagnostic availability. The original run ID identifies the stored environment. The H20 executor additionally binds a unique evaluation ID, phase and ordered schedule to each pass. Keep launch and GPU evidence separately.
