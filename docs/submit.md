# Submit a Public result

Run the [Public pipeline](../README.md#evaluate-your-model) with `--for-submission`, then `score --check`. Use the same verified suite directory on every command. A PR contains aggregate claims only. No ZIP, evidence ID, storage link or file transfer is required. Maintainers reproduce Public in full on their own deployment and use only their own independent scores for ranking.

## Model eligibility

Follow the [public HF checkpoint requirement](participate.md#arrange-model-access). This is the only submission path. The CLI anonymously checks the pinned HF model before preparing a PR or transferring evidence. Result visibility is a separate choice.

## 1. Preview locally

Copy [details.example.json](../submissions/details.example.json) to `runs/details.json`. Replace all four values with **shareable** information. Include the model mode, hardware, exact engine and decoding settings, image processing, a recipe pointing to reproducible deployment instructions under the pinned HF revision and any publication restrictions. Only use plain text. The revision and numbers come from the checked run. The settings text is a declaration to check against your deployment profile.

```bash
cyber-decision-index submit --dir work/v1.0/public --run runs/my-model-r1 \
  --details runs/details.json --out runs/preview
```

Inspect `row.md` and `pr.md`. This queries Hugging Face for model availability. It does not upload results, push, or modify a checkout. Each invocation needs a fresh output directory.

## Independent review

After preview, [open the review](#open-the-review). The configuration fingerprint binds model revision, deployment profile and inference options, excluding local routing and timeout. CI checks syntax and duplicate configurations. Reviewers verify the fingerprint and aggregate claims against their run. If they differ, first reconcile the checkpoint, protocol, configuration and any exceptions. Keep the entry Pending. A verified reviewer may request limited diagnostics privately if permitted. Never post full records or their storage links.

## Optional public predictions

Maintainers deploy the public checkpoint independently. Declare the Public inference environment, hardware, runtime revision, batch size, concurrency, image handling, timeout and timing boundary. Report remote round trips separately from single-device measurements. Keep hostnames, keys and internal paths private.

The default workflow keeps predictions restricted. If you have permission to release individual choices, preview a separate file locally. No archive is required. Keep any troubleshooting material private.

```bash
cyber-decision-index submit --dir work/v1.0/public --run runs/my-model-r1 \
  --details runs/details.json --out runs/preview-public --compact
cyber-decision-index score-predictions --dir work/v1.0/public --compact \
  --predictions runs/preview-public/predictions.jsonl
```

For v1.0, sort Public requests by (benchmark name, request ID) using Python string order. Each line contains a zero-based row number and a zero-based pick in the sorted criterion keys, or null for a missing choice. The final validated decision counts once per request. Anyone with the same suite can recover the choices and recompute the Public Index. Confidence, latency and exception review still require restricted evidence.

Review the file, [source terms](../THIRD_PARTY_DATASETS.md), model and provider permissions and any disclosure restrictions. These predictions have no automatic project license. If uncertain, skip publication. Public files may be copied permanently. Install the Hub extra and authenticate with `hf auth login`. Create a **separate public ungated** HF Dataset with an initial commit. Use the exact compact_sha256 returned by the preview after inspection. Keep the same suite, model, archive and details.

```bash
cyber-decision-index submit --dir work/v1.0/public --run runs/my-model-r1 \
  --details runs/details.json --out runs/public-transfer \
  --publish-compact OWNER/PUBLIC-DATASET --confirm-disclosure PREVIEW_SHA256
```

The CLI regenerates the ordinals from the checked run, verifies the preview digest, uploads only that JSONL and verifies an anonymous download by commit. Share the pinned link in the generated row and PR. Verify the filename SHA-256 before replay. Reviewers can rescore this optional file independently. To automate the PR in the same command append the PR flags below. If opening manually, copy the generated row and description. Check remote history before retrying an interrupted transfer. Never use the private upload flag in the same invocation.

## Open the review

Run from an authenticated clone with Git identity configured. Check your public author name and email before pushing. For `github`, verify the official target before confirming and use a personal fork as origin.

### Submit from a GitHub fork

1. Fork [the official repository](https://github.com/agentscope-ai/AgentCyberDecisionIndex/fork) and create a branch from its current main. Run the local preview above. Keep generated files outside Git.
2. Copy the single generated row from `row.md` into the [registry](../submissions/README.md). Commit only `submissions/README.md` and push your branch to your fork.
3. Open a pull request targeting the official repository’s main branch. Copy the reviewed `pr.md` text into the description and complete the [GitHub checklist](../.github/pull_request_template.md).
4. For updates, push to the same branch. Keep the status Pending until maintainer review finishes.

### Automatic PR from a personal GitHub fork

Use a personal fork as `origin`. Authenticate Git and the [GitHub CLI](https://cli.github.com/manual/gh_pr_create). The default target is [`agentscope-ai/AgentCyberDecisionIndex`](https://github.com/agentscope-ai/AgentCyberDecisionIndex) on `main`. The example pins it explicitly. Check `git remote get-url origin` and `gh auth status` first. The command clones upstream main, commits one row, pushes to the fork and specifies the fork owner as the PR head. Check the target, preview and permissions first. For organization-owned forks use the manual procedure. Never include the evidence locator or attach a ZIP.

```bash
cyber-decision-index submit --dir work/v1.0/public --run runs/my-model-r1 \
  --details runs/details.json --out runs/github-proposal \
  --open-pr github --upstream agentscope-ai/AgentCyberDecisionIndex --confirm-public
```

A failed network operation may already have created a branch, PR or dataset revision. Inspect remotes before retrying.

## Optional diagnostics for a discrepancy

Only if needed and authorized, prepare a local archive of the [three files](format.md). First agree on a restricted channel and retention period with the assigned reviewer. Never grant access to other submissions. A dedicated private HF Dataset with an initial commit is optional. Install `.[hub]` and grant only the assigned reviewer read access. Verify privacy and pin the resulting revision and ZIP digest privately.

```bash
cyber-decision-index package --dir work/v1.0/public --out runs/my-model-r1 --archive runs/my-model-r1.zip
cyber-decision-index submit --dir work/v1.0/public --archive runs/my-model-r1.zip \
  --details runs/details.json --out runs/transfer \
  --upload OWNER/DATASET --confirm-upload
```

Retain `restricted.json` outside Git. This path cannot replace independent evaluation.

### Optional retrieval for investigation

Obtain the approved Dataset locator privately. Confirm the digest through the agreed restricted channel. Do not use this directory as the operator Public run. With your own read credentials and a verified local suite, supply the full 40-character commit and 64-character archive digest.

```bash
umask 077
cyber-decision-index fetch-evidence --dir work/v1.0/public --dataset OWNER/DATASET \
  --revision COMMIT_SHA --sha256 ZIP_SHA256 --out review/submitted
```

This checks the digest, archive membership, and Public score before writing the three files into a new read-only directory. Continue the [independent audit](maintainers/review.md). Only the designated reviewer may approve. No held-out data belongs on the Hub.
