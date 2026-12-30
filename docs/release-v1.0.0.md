# Agent Cyber Decision Index v1.0.0

[agentscope-ai/AgentCyberDecisionIndex](https://github.com/agentscope-ai/AgentCyberDecisionIndex) · [Leaderboard](https://agentscope-ai.github.io/AgentCyberDecisionIndex/) · [Methodology](https://github.com/agentscope-ai/AgentCyberDecisionIndex/blob/main/docs/methodology.md)

## What this release measures

How well can a model make safety decisions while an agent is running? The index gives equal weight to six pillars. The official ranking uses Private. Within each pillar, benchmarks shared with Public contribute 60% and Private-only benchmarks contribute 40%. Timings and diagnostic views do not contribute to that ranking.

| Component | Release |
| --- | --- |
| Index | v1.0 |
| Benchmark snapshot | [Frozen Public manifest](suite.md) (identified by `version` in `scores.json`) |
| Evaluation Toolkit | 0.3.14 |
| Metric | 2.0.0 |
| Public | 16 benchmarks, 8,676 scoring units, 13,477 requests |
| Private | Held-out split (`60%` shared / `40%` Private-only per pillar; unit counts restricted) |

## Getting started

Follow the [quickstart](https://github.com/agentscope-ai/AgentCyberDecisionIndex#quickstart) for a three-request synthetic example. Its expected score is 50.00. For a full Public run, review the [16 source licenses](https://github.com/agentscope-ai/AgentCyberDecisionIndex/blob/main/THIRD_PARTY_DATASETS.md) before reconstruction. The toolkit verifies pinned upstream files and 627 screenshots. Source terms still apply to local evaluation, any remote processing and disclosure of results.

[Community submissions](https://github.com/agentscope-ai/AgentCyberDecisionIndex/blob/main/docs/submit.md) require public, ungated Hugging Face weights pinned to a commit. A contributor submits a Pending row from a personal fork. No ZIP handoff is required. Maintainers independently evaluate the model on Public, Private and single-GPU timing before approval.

## Model attribution

**Built with Fastino GLiDE** applies to the [GLiDE 27B evaluation](https://huggingface.co/fastino/GLiDE-27B/tree/061c7d4312670f98261c007f5fd24851a64124dc). See the [Fastino Community License](https://huggingface.co/fastino/GLiDE-27B/blob/061c7d4312670f98261c007f5fd24851a64124dc/LICENSE).

## Distribution

Check the SHA-256 manifest against the named source ZIP and wheel. GitHub's automatically generated source archives may have different checksums. Neither the source ZIP nor the wheel includes a ready-made question set, protected review evidence or model weights. Private reconstruction is restricted to maintainers. The [software license](https://github.com/agentscope-ai/AgentCyberDecisionIndex/blob/main/LICENSE) covers the project's original code.
