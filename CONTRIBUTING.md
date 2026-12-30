# Contributing

For model results, follow the [submission checklist](submissions/README.md). New model revisions get separate rows. Do not edit the reference scores or replace another contributor's row. Submit aggregates using `submit --run` and keep the run directory local.

For code changes, use Python 3.10 or newer. Install and run the [development checks](README.md#development). Include focused regression tests, document score impact and preserve offline operation. A change to prompts, assignments, labels, weights or metrics requires a new release proposal. Do not update the pins to make a failing test pass.

CI uses synthetic fixtures. When authorized, run the offline integration tests with `CDI_PUBLIC` and `CDI_PRIVATE` pointing at the two extracted directories. Set `CDI_SOURCES` to the verified v1.0 source cache to run the complete offline reconstruction test with the rebuild and review extras installed. Never put datasets, generated suites, model weights, run logs, submission archives or held-out materials in Git. Review [source terms](NOTICE.md) before use.

Read the [code of conduct](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md). Keep model submissions separate from software changes. See [release controls](docs/maintainers/release.md) for validation and versioning. Use synthetic reproductions in public discussions.
