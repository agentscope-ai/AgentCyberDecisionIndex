# Maintainer review

[Submit one Pending row and retain the run locally](../submit.md).

Install the operator tools with `python -m pip install ".[review]"`. Work in a restricted directory outside version control. Set a restrictive umask and keep held-out data on an approved host. Reviewers must have independent access to the model. Follow the [access checklist](../participate.md#arrange-model-access). Retain the reviewer, date, license decision and deployment records internally.

Use the Public directory rebuilt by this toolkit for review, signing and timing. Verify it with `cyber-decision-index suite verify --dir work/v1.0/public`. A different distribution can contain identical scoring units in a different manifest format. Keep the pinned manifest checks intact. Use the trusted Private bundle only after approval for the held-out run.

## 1. Pin the submission

Assign a reviewer and copy exactly the single Pending line into `review/claim.md`. Verify the public, ungated HF model and full SHA with `check-model` even for manual PRs. Independently fetch and verify all shards, runtime, tokenizer, processor, licenses and recipe. Inspect loader code before staging. Keep signing keys and Private off the staging host. Never run contributor commands without review.

No developer archive is required. Deploy in isolation. Create `review/profile.json` from verified settings. Run every Public request yourself with the original native images. On an offline host use `pipeline` after the connected HF check, without `--for-submission`.

```bash
cyber-decision-index pipeline --dir work/v1.0/public --out review/public \
  --engine http --option base_url=http://127.0.0.1:8000 --option timeout=600 \
  --model OWNER/MODEL --revision WEIGHTS_COMMIT --profile review/profile.json
cyber-decision-index score --dir work/v1.0/public --out review/public --check
```

Compare the Pending row with your Public run. Signing checks the pin, configuration fingerprint, coverage, policy and aggregate scores to six decimal places. Check settings and exception explanations separately. On a mismatch keep the submission Pending, investigate and obtain a corrected claim or reproducible configuration before signing. Request [limited diagnostics](../submit.md#optional-diagnostics-for-a-discrepancy) only when needed. Never substitute developer predictions for operator results.

Require an explanation and independent evidence for each terminal exception. Inspect low coverage by benchmark and class. Reject selective omissions, protocol changes and undisclosed retries. File verification alone cannot establish the identity of the serving model.

## 2. Reproduce Public decisions

Use an independently verified engine and operator-supplied settings. Never load a Python plugin from a submission. Pin open weights and engine revisions. Use a maintainer-operated isolated deployment with outbound access disabled. Confirm permission for all inputs before invoking the endpoint.

Create `review/profile.json` from your independent deployment records using the [profile schema](../../submissions/profile.example.json). The model, revision, engine, precision, quantization, context window, thinking mode, decoding, engine revision, image policy and other inference options must match the submission. Only the HTTP base URL, local serving alias and timeout may differ for independent access. The maintainer CLI requires loopback HTTP with a 600-second timeout. Use a stable operator-controlled endpoint alias. A declaration cannot prove what a remote server actually ran. Verify redacted launch records and weight hashes before signing.

Community admission uses HTTP with native images. Use `--served-model-name` for an operator-specific alias. Keep historical resized trials separate.

Generate a new unpredictable seed after freezing the operator Public run. Save it for replay. Replace the model and revision below with those in the evidence.

```bash
SEED=$(python -c 'import secrets; print(secrets.token_hex(16))')
cyber-decision-index review --dir work/v1.0/public --public-run review/public \
  --seed "$SEED" --out review/audit --engine http \
  --option base_url=http://127.0.0.1:8000 --option timeout=600 --model OWNER/MODEL --revision WEIGHTS_COMMIT --profile review/profile.json
```

The audit ranks source families by a seeded hash within each benchmark. It selects 10% rounded up, with a minimum of ten or all available families if fewer. The frozen Public sample has **603 families** across 16 benchmarks before additions. Sample size in judgments varies. All families containing exceptions also run. Added families do not inflate the random denominator. All their requests are checked separately. An additional decision mismatch, including a normal answer beside a refusal, triggers a full Public rerun. Check `additional_mismatches` and `reviewed_mismatches`.

A family matches only when every sampled choice and exception reason matches. Require at least 98% agreement overall and 95% within each benchmark. Any exception mismatch or missed threshold triggers an independent full Public run. Resolve discrepancies before approval. A passing sample still requires human review. Use the same seed and directory for resume.

For probability-enabled runs, inspect `probability_audit` for initial operator, reproduced and paired vector counts and the maximum absolute difference across paired option probabilities. A change in which sampled requests have a vector requires `rerun_public`. Review numerical drift alongside the choice checks before approval. Inspect the mean and P95 of the largest per-request changes, changes above one percentage point and argmax set changes. The drift itself is diagnostic and has no automatic pass threshold. This sampling check is separate from exact offline replay of the submitted summary.

## 3. Approve a passing audit

If the audit reports `rerun_public`, independently run Public in full, investigate discrepancies and start a fresh audit on the resolved evidence. Retain the failed audit. Never keep drawing samples until one passes. When the report says `maintainer_review`, inspect the run, exception evidence, access terms and conflicts of interest. Only the designated reviewer may sign after accepting these checks.

Use a protected Ed25519 signing key on the approval host. Provision the associated public key independently on the Private runner. The runner must use a pinned read-only verification key chosen by the operator. Never accept keys from submissions or allow contributors to select the runner's trust key. The CLI checks evidence integrity and the signature. Filesystem permissions, reviewer identity and key management remain operator responsibilities.

For an **isolated local test only**, generate temporary PEM keys with OpenSSL. Keep the private key outside the submission, engine environment, repository and evaluation host in production.

```bash
umask 077
KEY_DIR=$(mktemp -d)
openssl genpkey -algorithm ED25519 -out "$KEY_DIR/reviewer.pem"
openssl pkey -in "$KEY_DIR/reviewer.pem" -pubout -out "$KEY_DIR/reviewer.pub.pem"
```

Use the actual reviewer ID and approved key path when signing. This command replays Public and audit receipts offline, recalculates agreement and checks the original report. It refuses a failed audit or an existing output file.

```bash
cyber-decision-index approve --dir work/v1.0/public --public-run review/public \
  --claim review/claim.md --audit-dir review/audit --reviewer review-operator-id \
  --signing-key "$KEY_DIR/reviewer.pem" --out review/approval.json
```

The `aci-maintainer-public-v4` signed receipt binds the toolkit, aggregation digest, configuration ID, `aci-decision-macroap-brier-r2`, the three operator files, Public fingerprint, frozen Private manifest digest, reviewer, timestamp, audit report and operator configuration. Transfer the receipt and the unchanged evidence through restricted storage. Never transfer the signing key to the runner.

Legacy signatures cannot authorize new execution. Keep historical archives read-only and replay a fresh audit for a new approval.

## 4. Compute Private and Full

For community evaluation use [one independent Full pass](execution.md) after approval. Its Public, Private and pooled Full decisions come from the same deployment. Compare the diagnostics and operator Public evidence. The separate command below computes a reconciliation score by pooling operator Public with maintainer Private. It makes additional Private calls. Skip it when the approved independent measurement already provides the comparison. Never merge the two evidence streams.

After approval, run on a trusted host with authorized access to the frozen Private bundle. Use a separate output directory and the exact approved audit configuration, including the operator HTTP alias and timeout. A change requires a fresh audit and approval. The CLI checks the signed approval before loading Private or calling the model. The following command performs inference. Keep inference inside the isolated maintainer environment. Never forward held-out inputs to a submitter endpoint.

```bash
cyber-decision-index review --dir work/v1.0/public --public-run review/public \
  --approval review/approval.json --verification-key "$KEY_DIR/reviewer.pub.pem" \
  --private-dir /authorized/private --out review/held-out --engine http \
  --option base_url=http://127.0.0.1:8000 --option timeout=600 --model OWNER/MODEL --revision WEIGHTS_COMMIT --profile review/profile.json
```

Use a fresh restricted directory. Never publish the raw run, its receipts or historical review files. The CLI omits benchmark detail for Private and Full in its review report. The final `review.json` contains Full at the top level and separate `public` and `private` results. Check the model and revision, evidence hash, coverage, exception counts, six scene scores and totals against the frozen manifests. This command cannot verify organizational approval or provider authorization on its own.

### Required checkpoint timing

Follow the [single-H20 protocol](h20.md) for a standardized local result. The performance panel is independent of the submission audit sample. Use the maintainer’s own Full pass for timing and quality. Preserve the Pending claim and operator receipts.

## 5. Update the registry

Keep the entry Pending until both Private and h20-1 reports are verified. Keep the immutable evidence reference access-controlled. Confirm authorization for source use, endpoint processing and aggregate publication. Record the rights holder, scope, revision and review date internally. Resolve conflicts before approving. For cleared releases follow the [aggregate results license](../../RESULTS_LICENSE.md) and tag only the result dataset. Publish only reviewed aggregates. Preserve past revisions and both release histories. A change to weights, provider version, thinking mode, decoding or context limit is a separate configuration. Never publish Private requests, labels, screenshots, per-item choices or audit seeds.
