# Agent Cyber Decision Index releases

## v1.0.0

The first public release covers six agent security scenarios. The Index and benchmark share one version. The evaluation toolkit is version `0.3.14` and the scoring metric is version `2.0.0`.

- [Rebuild Public](docs/suite.md) from pinned upstream sources and verify 8,676 scoring units, 13,477 requests and 627 unique screenshots.
- Run a local model or an HTTP endpoint, resume interrupted runs and [replay predictions](docs/format.md) offline.
- Compare Decision Index, confidence and risk ranking using the [published methodology](docs/methodology.md). The risk ranking diagnostic excludes MCPTox for every model.
- [Submit a model](docs/submit.md) from a personal fork. Maintainers independently reproduce Public and perform the held-out evaluation.
- [Build the bilingual leaderboard](website/README.md) locally from reviewed aggregate results.

See the [release notes](docs/release-v1.0.0.md) and [third-party dataset terms](THIRD_PARTY_DATASETS.md).
