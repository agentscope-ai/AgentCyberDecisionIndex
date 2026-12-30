# Enter a model in Agent Cyber Decision Index

[Generate a PR, preview locally or publish optional Public predictions](submit.md).

Start with the [synthetic demo](../README.md#quickstart). Decide who can legally run each split and confirm the [source terms](../THIRD_PARTY_DATASETS.md) and service policies before sending real inputs. A model revision and its inference settings form one entry.

## Submit your Public run

1. [Fix the configuration](#fix-the-configuration) and [arrange reviewer access](#arrange-model-access).
2. [Build and verify Public](../README.md#prepare-public), then [run the full evaluation](../README.md#evaluate-your-model), check the score and preview from `submit --dir work/v1.0/public --run runs/my-model-r1` with your details and output directory.
3. Add a Pending row to the [registry](../submissions/README.md). Open a pull request using the [model checklist](../.github/pull_request_template.md). If the template is unavailable, paste it into the description.
4. Keep run files local. No archive transfer is required. Maintainers independently verify the submission and review exceptions before deciding on approval.

## Fix the configuration

Copy [profile.example.json](../submissions/profile.example.json) and replace all example values. Specify the immutable serving engine revision, precision, quantization (or `none`), positive token limit, thinking mode and exact decoding policy. Record sampling parameters, seed, generation limits and other relevant switches in the decoding string. Include a pinned runtime and a reproducible offline launch command.

Pass the file with `--profile` on the initial run and every resume. The CLI records declarations in the run ID. It does not configure or inspect the server. Configure the engine separately, then supply redacted deployment evidence to the reviewer. Retain the hardware and launch recipe. The [engine guide](engines.md) describes HTTP and Python access. WebGuard and OSGuard require images.

For the main score return an explicit decision. To provide evidence for probability diagnostics, expose a [full probability distribution](engines.md#http) for every valid decision. Record how the engine produces the probabilities and chooses the action. Keep the same procedure during independent review and held-out evaluation.

## Arrange model access

Community submissions have one route. Provide complete, anonymously downloadable weights in a public Hugging Face model repository with gating disabled. Gated models, private repositories, temporary access, adapter-only artifacts requiring restricted bases and API-only submissions are ineligible. A local Decision HTTP API process (`POST /v1/systemone`) is a supported inference interface. Maintainers must be able to start it themselves without contacting the contributor.

1. Use the canonical `OWNER/MODEL` as `--model` and the full lowercase 40-character commit SHA as `--revision` throughout. Use `--served-model-name` for a local HTTP alias. Run `pipeline --for-submission` with the Public profile, HTTP and native images. The anonymous preflight runs before inference and again on resume. Include the license, all shard hashes, tokenizer, processor, runtime lock, launch command, engine commit and resource requirements in the pinned repository. Confirm that independent evaluation and reporting are permitted.
2. Run `cyber-decision-index check-model --model OWNER/MODEL --revision WEIGHTS_COMMIT`. This anonymous preflight checks the exact revision, visibility, gating and a HEAD request for the largest recognized weight file. It cannot prove checkpoint completeness or identify the loaded weights. Retry network errors after restoring access. No exception is granted on lookup failure.
3. Run Public. `submit` repeats the online check with the identity in the checked run, including for previews. A model alias or moving branch in an earlier run cannot be relabeled. Keep older evidence intact. Run again with the pinned identity.
4. Supply the pinned deployment instructions in the PR. Only authorized [Public ordinals](submit.md#optional-public-predictions) may be linked publicly. Keep the ZIP, credentials, operational URLs and review material restricted.
5. Maintainers independently download and verify the weights, deploy in isolation, reproduce Public, obtain signed approval and complete Private and standardized [latency measurement](maintainers/h20.md). A submission stays Pending until both checks are complete.
