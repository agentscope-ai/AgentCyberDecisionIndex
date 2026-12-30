## Model submission or code change

For a v1.0 model submission, add a new registry row and complete this checklist. Link the prior row if this supersedes a revision.

- [ ] Checked source permissions, provider processing and restricted reviewer access. Disclosed any limits on publishing aggregates.
- [ ] Generated the Pending row with `submit --run`. Recorded the configuration fingerprint and coverage. Kept local run files and storage links private. No ZIP handoff is required.

- [ ] Linked public ungated HF weights at the exact commit, weight hashes, license and reproducible offline deployment recipe. Maintainers can run Private and single-H20 timing independently.
- [ ] Documented engine, hardware, precision, quantization, context length, thinking and decoding settings.
- [ ] Recorded scoring policy, Public Index, vector count / answered requests and both diagnostics where available.
- [ ] Public score checked locally. All exceptions disclosed by benchmark, reason and route.
- [ ] No training on evaluation items, answer lookup, task-specific routing or selective retries.
- [ ] No prompts, labels, secrets, personal data or private endpoints in submitted files.

For code changes, describe intent, tests and any impact on frozen scores.

- [ ] Identified configuration, toolkit and aggregation policy. Reported unavailable diagnostics explicitly.
- [ ] For community review, used the native-image Decision HTTP API (`POST /v1/systemone`) path and an independently deployable public checkpoint.
- [ ] Kept submission-only changes separate from software changes.
