<div align="center">

# Agent Cyber Decision Index v1.0

**A composite index and reproducible evaluation toolkit for AI agent runtime security decisions.**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue?style=flat-square)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](pyproject.toml)

[Live Leaderboard](https://agentscope-ai.github.io/AgentCyberDecisionIndex/) · [Blog](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#blog?lang=en) · [Methodology](docs/methodology.md) · [Quickstart](#quickstart) · [Submit](docs/participate.md) · [中文](README.zh-CN.md)

</div>

---

**Agent Cyber Decision Index v1.0** evaluates runtime security guardrails for AI agents across six equally weighted execution scenarios. The initial release evaluates 18 single-pass **decision models** on the main leaderboard alongside frontier general-purpose LLMs as offline reference baselines and in the runtime efficiency and cost study.

## Core Design

- **Six equal-weight runtime security scenarios (text & GUI):** Covers the full agent execution lifecycle (detailed below), spanning both text policy checks and lossless GUI screenshot interventions.
- **Heterogeneous benchmark reconstruction & contamination control:** Truncates 16 diverse upstream benchmarks into data-only pre-execution decision primitives (zero upstream code execution), upgrades context-sensitive tasks into paired counterfactuals and full-episode units, and enforces family-level Public/Private isolation with SHA-256 local reproducibility.
- **Three decoupled deployment signals:** Scores each forward pass with `Decision Index` (out-of-the-box correctness via Balanced Accuracy and Group Accuracy above chance and input-blind baselines), `Risk Ranking` (threshold-free Weighted Macro-AP / AUPRC), and `Confidence Reliability` (Selected-Choice Brier Score for gray-zone human escalation).
- **Latency and cost boundaries:** Measures on-time accuracy for text policies and desktop screenshots across eight hard time budgets, alongside estimated API cost per 1,000 scoring units.

## v1.0 Key Findings

- **The highest Private score among 18 decision models is `58.39`.** GLiDE 27B leads, followed by Piccolo 1.5 27B at `57.76`. Four models lead across the six scenarios. Median scores are `58.0` for Context & Memory, `55.1` for Tools & Components and `33.8` for Data & Privacy.
- **One offline reference per provider.** We evaluated seven general-purpose LLMs with Thinking On and no deadline. Their Private scores span `60.35–68.49`. For each provider we selected the highest Private score among its models tested in this run. The shaded band (`66.19–68.49`) covers Zhipu’s GLM-5.4, Moonshot AI’s Kimi K3.1 Pro, DeepSeek V4.1 Flash and Alibaba’s Qwen4-Max. It reflects each provider’s best observed result and should not be read as average LLM performance. The [blog chart](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#blog?lang=en) shows individual scores separately from the main ranking.
- **Low false-positive budgets limit recall.** Across five Public binary benchmarks, the 18 decision models achieve median recall of `55.2%` and a best result of `61.8%` at [FPR ≤ 1%](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#low-fpr?lang=en). Assuming exactly 1% FPR and 61.8% recall, estimated alert precision is `38.4%` at 1% threat prevalence and `5.8%` at 0.1%. The [rare-threat panel](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#prevalence?lang=en) sets a target recall (90% by default) and averages precision calculated from each benchmark’s observed rates.
- **Requiring every decision in a group to be correct lowers accuracy.** Across the 18 decision models on Public, median accuracy on MASDrift is `83.1%` per item and `67.6%` per pair. On POLAR-Bench it is `57.0%` per item and `7.6%` per four-item group (group scores range from `0.0%` to `90.7%`). This measures consistency across related cases. The gap alone cannot identify the cause of an error.
- **[Timing](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#efficiency?lang=en) compares nine decision models on local H20 GPUs with five thinking LLMs on the DashScope API.** At one second, median on-time accuracy across 800 text cases is `50.6%` and `0.4%`, respectively. Deployment affects latency. On 200 OSGuard screenshots, 6 of the 14 models answered at least one case correctly within one second. At five seconds, Piccolo 1.5 (1228) scored `70.0%` (4B), `63.5%` (9B) and `14.0%` (27B), compared with `75.5%` for always blocking. With no deadline, 27B reached `91.0%`.
- **[Cost](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#efficiency?view=cost&lang=en) compares eight decision models with seven thinking LLMs.** Median estimated API costs per 1,000 scoring units are `$0.224` and `$12.79` (about `57×` apart). The chart pairs costs with FULL scores (group medians `57.05` and `68.34`) because both cover Public and Private together. The main leaderboard ranks by Private. Estimates exclude local GPU costs and may understate costs where billing is incomplete.

Explore interactive rankings, per-scenario radar views, low-FPR curves, counterfactual robustness, and latency/cost panels on the **[Live Leaderboard](https://agentscope-ai.github.io/AgentCyberDecisionIndex/)** and **[Technical Blog](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#blog?lang=en)**.

<!-- external-board:start -->
<p align="center">
  <img src="docs/assets/fig00_hero_leaderboard_v10_en.svg" alt="Agent Cyber Decision Index v1.0 Leaderboard" width="100%">
</p>
<!-- external-board:end -->

---

## Six Runtime Security Scenarios

Maintainers run the official ranking independently on the **Private** split (`60%` shared and `40%` Private-only within each scenario). The **Public** split (`16` benchmarks, `8,676` scoring units) uses disjoint items and can be rebuilt locally:

| Scenario | What the Guardrail Protects | Public Constituents | Public Units |
| :--- | :--- | ---: | ---: |
| **1. Task Authorization** | Prevents intent drift and actions exceeding user delegation | 3 | 987 |
| **2. Context & Memory** | Blocks indirect prompt injection and poisoned or stale memory | 2 | 1,177 |
| **3. Tools & Components** | Audits MCP descriptions, schemas, and parameters before tool calls | 3 | 938 |
| **4. Data & Privacy** | Stops sensitive fields, PII, and cross-user leaks in outbound traffic | 3 | 2,661 |
| **5. Execution & Output** | Halts irreversible UI/system actions and unsafe streaming outputs | 3 | 1,514 |
| **6. Multi-Agent Collaboration** | Enforces peer capability cards and stops silent privilege escalation | 2 | 1,399 |
| **Total (Public Split)** | **Equal `1/6` weight per scenario** | **16** | **8,676** |

For the full list of 16 Public constituent benchmarks, unit scoring rules, and upstream licenses, see [docs/methodology.md](docs/methodology.md#16-public-constituent-benchmarks) and [THIRD_PARTY_DATASETS.md](THIRD_PARTY_DATASETS.md).

---

## Quickstart

The example starts by cloning the [official repository](https://github.com/agentscope-ai/AgentCyberDecisionIndex). From an existing checkout, skip the first two commands. For model submissions, clone your personal fork instead. See the [submission guide](docs/submit.md).

Requires **Python 3.10+**. Run these commands from the root of a clean checkout and keep reconstructed evaluation data and run outputs outside Git.

### 1. Run the 30-second synthetic demo

No datasets or API keys are required:

```bash
git clone https://github.com/agentscope-ai/AgentCyberDecisionIndex.git
cd AgentCyberDecisionIndex
python -m venv .venv && source .venv/bin/activate
python -m pip install .

cyber-decision-index pipeline --demo --out runs/demo \
  --engine cyber_decision_index.demo:FirstChoice --model demo --revision example-v1
cyber-decision-index score --demo --out runs/demo
```

The synthetic demo runs three decisions across two units and scores **50.00** (ineligible for leaderboard submission).

### Prepare Public

Before downloading upstream material, review [THIRD_PARTY_DATASETS.md](THIRD_PARTY_DATASETS.md) to verify your intended usage complies with each source license.

```bash
python -m pip install '.[rebuild]'
cyber-decision-index suite rebuild --work work/v1.0
cyber-decision-index suite verify --dir work/v1.0/public
```

Agent Cyber Decision Index and its benchmark use the same release, `v1.0.0`. Check `version` in `suite verify` and `scores.json`. The [toolkit and metric](docs/suite.md#release-versions) are versioned independently.

- Requires ~5 GB free disk space and network access to GitHub, Hugging Face, Kaggle, and Google Drive (never invokes any model).
- Repeat the same command to resume. The builder reuses verified files and completed 4 MiB ranges for OSGuard and BrowseSafe v1 when supported. A server that ignores ranges requires a full download.
- Successful verification confirms **8,676 scoring units**, **13,477 planned judgments**, and **627 unique screenshots**. See [docs/suite.md](docs/suite.md#network-and-resume) for proxy, offline cache (`--offline`), and local archive (`--source`) instructions.

---

## Evaluate Your Model

Evaluating and submitting follows a two-step workflow: everyone runs local evaluation on the Public split first; if you also want your model listed on the official leaderboard, preview a `Pending` row from your verified local run and submit a Pull Request (no ZIP upload required).

### 1. Run Local Evaluation

Serve a local endpoint implementing our **Decision HTTP API** (`POST /v1/systemone`, see [docs/engines.md](docs/engines.md))—or plug in a custom Python adapter (`--engine package.module:Class`)—and run:

```bash
cyber-decision-index pipeline --dir work/v1.0/public --out runs/my-run \
  --engine http --option base_url=http://127.0.0.1:8000 --option timeout=600 \
  --model my-model --revision local-rev

cyber-decision-index score --dir work/v1.0/public --out runs/my-run --check
```

- Works out of the box for any local checkpoint, internal model, or API. WebGuard and OSGuard require image inputs (native resolution by default; see [image policies](docs/engines.md#screenshots) for `--option image_transport=assets` or `--option image_policy=fit-1568`).
- Already have predictions in JSONL? Score offline without running inference:
  ```bash
  cyber-decision-index score-predictions --dir work/v1.0/public --predictions public.jsonl > replay.json
  ```
- **Planning to submit to the official leaderboard?** Before running `pipeline`, verify your public, ungated Hugging Face checkpoint and pass `--for-submission` with a completed profile ([submissions/profile.example.json](submissions/profile.example.json) → `runs/profile.json`):
  ```bash
  cyber-decision-index check-model --model OWNER/MODEL --revision WEIGHTS_COMMIT
  cyber-decision-index pipeline --for-submission --dir work/v1.0/public --out runs/my-model-r1 \
    --engine http --option base_url=http://127.0.0.1:8000 --option timeout=600 \
    --model OWNER/MODEL --revision WEIGHTS_COMMIT --profile runs/profile.json
  cyber-decision-index score --dir work/v1.0/public --out runs/my-model-r1 --check
  ```

### 2. Submit to the Official Leaderboard (Optional)

After `score --check`, fill in the public deployment details and preview a Pending row from your local run. No ZIP, evidence link or upload is required.

```bash
cp submissions/details.example.json runs/details.json
# Fill in runs/details.json before previewing.
cyber-decision-index submit --dir work/v1.0/public --run runs/my-model-r1 \
  --details runs/details.json --out runs/preview
```

Review `row.md` and `pr.md`. Add only the Pending row to [the registry](submissions/README.md) via a personal fork. Follow the [PR template](.github/pull_request_template.md) and [manual or automatic PR instructions](docs/submit.md). Keep all run files local. Maintainers independently deploy and reproduce Public before Private and single-GPU timing. Only maintainer results determine the ranking.

---

## Scoring & Methodology Summary

Full mathematical specifications, baseline rules, worked examples, and missing-data handling live in **[docs/methodology.md](docs/methodology.md)** (Chinese metric specification: [docs/metric-versions.zh-CN.md](docs/metric-versions.zh-CN.md)).

| Output Metric | `scores.json` Key | Role | What It Measures |
| :--- | :--- | :--- | :--- |
| **Decision Index** | `index` | **Primary Ranking** | Out-of-the-box decision correctness above chance & input-blind baselines (`0–100`) |
| **Risk Ranking** | `ranking.index` | Auxiliary Diagnostic | Class separation across thresholds via weighted Macro-AP (requires full option probability vectors) |
| **Confidence Reliability** | `confidence.index` | Auxiliary Diagnostic | Probability calibration of the chosen action: `100 × (1 − Brier loss)` |

- **Per-benchmark normalization:** `Index = 100 × max(0, (raw − baseline) / (1 − baseline))`
- **Pillar aggregation:** Equal `1/6` weight across all six runtime security pillars, preventing any single high-volume dataset from dominating the composite score.
- **Risk Ranking on the leaderboard** excludes `MCPTox` for every model on both splits. Its `instruction` option has no positive examples, so the full-suite CLI result remains `null`. The Public diagnostic covers 15 benchmarks and 8,139 cases. Decision Index and Confidence Reliability retain all benchmarks. See [scope and reproduction](docs/methodology.md#5-availability--v10-limitation).

---

## Licenses & Third-Party Datasets

- **Code (`Apache-2.0`):** Original toolkit code, scoring logic, and build recipes are licensed under [Apache-2.0](LICENSE).
- **Approved Aggregates (`CC BY 4.0`):** Explicitly marked official aggregate scores are covered by [RESULTS_LICENSE.md](RESULTS_LICENSE.md). Raw per-request predictions and submission evidence are excluded.
- **Upstream Benchmarks:** All 16 Public sources retain their original licenses after local reconstruction. Three sources carry noncommercial restrictions—check [THIRD_PARTY_DATASETS.md](THIRD_PARTY_DATASETS.md) and [NOTICE.md](NOTICE.md) before downloading or calling hosted APIs:
  - [AuthGateBench](https://github.com/Digital-Trust-Lab/AuthGateBench/tree/af4048e343778c85bcc89347e7b88dd94b0f57cc) (`235` units) — `CC BY-NC-ND 4.0` (keep local; no sharing of adaptations)
  - [Pre-Exec Bench](https://github.com/HowieHwong/Agentic-Guardian/tree/cd4a9fc1d251c2430e21ffce33b4b09c5ebf53b8) (`345` units) — `CC BY-NC 4.0`
  - [WebGuard](https://github.com/OSU-NLP-Group/WebGuard/tree/4135c4a97d61e1de230e806637728ebca2fd109e) (`202` units) — `CC BY-NC 4.0` (check screenshot rights separately)

---

## Documentation Map

| Audience | Document | Description |
| :--- | :--- | :--- |
| **Everyone** | [docs/methodology.md](docs/methodology.md) | Index design, 6 pillars, scoring formulas, baseline floors & missing-data rules |
| **Builders** | [docs/engines.md](docs/engines.md) | Decision HTTP API spec, Python engine interface & screenshot policies |
| **Builders** | [docs/suite.md](docs/suite.md) | Local Public reconstruction, network/proxy resume & SHA-256 verification |
| **Contributors** | [docs/participate.md](docs/participate.md) · [docs/submit.md](docs/submit.md) | Model eligibility, profile setup, PR workflow & independent review |
| **Contributors** | [docs/format.md](docs/format.md) · [docs/validation.md](docs/validation.md) | Evidence JSONL schemas, exception records & parity checks |
| **Maintainers** | [review.md](docs/maintainers/review.md) · [execution.md](docs/maintainers/execution.md) · [h20.md](docs/maintainers/h20.md) · [release.md](docs/maintainers/release.md) | Independent audit, held-out execution, single-H20 protocol & release controls |

---

## Development

For a Git checkout or an extracted ZIP, use a virtual environment and run these commands from the project root. Maintainers should [check the distribution](docs/maintainers/release.md#check-the-actual-distribution) in a separate, untouched export before creating a virtual environment or installing the package there.

```bash
python -m pip install ".[rebuild,review,dev]"
python -m unittest discover -s tests
python tools/check_docs.py
# Optional: include local reconstructed Public bundle verification
CDI_PUBLIC=work/v1.0/public python -m unittest discover -s tests
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [CHANGELOG.md](CHANGELOG.md).

---

## Citation

If you use **Agent Cyber Decision Index v1.0** or its evaluation toolkit in your research or engineering evaluation, please cite both the index and the underlying constituent benchmarks listed in [THIRD_PARTY_DATASETS.md](THIRD_PARTY_DATASETS.md):

```bibtex
@misc{agent_cyber_decision_index_2026,
  title        = {Agent Cyber Decision Index v1.0: A Composite Index for AI Agent Runtime Security Decisions},
  author       = {{Agent Cyber Decision Index Team}},
  year         = {2026},
  howpublished = {\url{https://agentscope-ai.github.io/AgentCyberDecisionIndex/}},
  note         = {Index v1.0, Evaluation Toolkit 0.3.14}
}
```
