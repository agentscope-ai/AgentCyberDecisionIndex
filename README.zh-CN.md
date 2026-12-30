<div align="center">

# Agent Cyber Decision Index v1.0

**面向 AI Agent 运行时安全裁决的综合能力指数与可复现评测工具包**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue?style=flat-square)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](pyproject.toml)

[在线榜单](https://agentscope-ai.github.io/AgentCyberDecisionIndex/) · [技术博客](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#blog?lang=zh) · [方法文档](docs/methodology.md) · [快速上手](#快速上手) · [提交模型](docs/participate.md) · [English](README.md)

</div>

---

**Agent Cyber Decision Index v1.0** 面向 AI Agent 运行时安全场景，跨六个等权场景统一衡量运行时护栏的裁决能力。首期主榜重点评估 18 款单次前向的**决策模型（Decision Models）**，并引入多款前沿通用大模型作为离线参照与效率对照。

## 核心设计

* **六个等权运行时安全场景（文本与 GUI）**：沿 Agent 执行链路划定六个等权检查场景（详见下表），同时覆盖纯文本策略审查与无损 GUI 视觉截图拦截。
* **异构基准重构与同源防污染隔离**：将 16 项异构上游基准截断至动作落地前，重构为纯数据裁决原语（评测零上游代码执行）；把高语境敏感任务升级为成对反事实与整组轨迹全对单元，并按上游任务族实施 Public / Private 单边隔离与 SHA-256 本地复现。
* **三项解耦部署指标**：单次前向输出解耦为 `Decision Index`（主榜，按 `Balanced Accuracy` 与 `Group Accuracy` 扣除随机与盲选基线）、`Risk Ranking`（辅助，加权 `Macro-AP / AUPRC`）与 `Confidence Reliability`（辅助，`Selected-Choice Brier Score` 衡量灰区人工复核可靠性）。
* **时延与成本边界**：在八个硬截止时间预算下分别评估纯文本与桌面截图的按时正确率，并另行估算每千道计分题的 API 调用费用。

## v1.0 核心发现

* **18 款决策模型的 Private 最高分为 `58.39`。** GLiDE 27B 排名第一，Piccolo 1.5 27B 以 `57.76` 分排名第二。六个场景的第一名分属四款模型。上下文与记忆、组件与工具安全、数据流转与隐私的得分中位数分别为 `58.0`、`55.1` 和 `33.8`。
* **每家厂商选一款通用大模型作为离线参照。** 本轮 7 款基模均开启思考模式（Thinking On），不限时，Private 总分为 `60.35–68.49`。我们从每家厂商已测的模型中选出 Private 总分最高的一款。图中参照区间（`66.19–68.49`）覆盖智谱 GLM-5.4、月之暗面 Kimi K3.1 Pro、DeepSeek V4.1 Flash 和阿里 Qwen4-Max。这个区间反映各厂商在本轮的最佳成绩，不能代表全部基模的平均水平。四款模型不参与主榜排名。[博客总榜图](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#blog?lang=zh)可查看各自的总分。
* **低误报要求限制了召回率。** 在 Public 的 5 项二分类评测中，[误报率上限为 1%](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#low-fpr?lang=zh) 时，18 款决策模型的召回率中位数为 `55.2%`，最高为 `61.8%`。假设误报率恰为 1%、召回率为 61.8%，当风险占比为 1% 和 0.1% 时，推算的告警精确率分别为 `38.4%` 和 `5.8%`。[低频风险面板](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#prevalence?lang=zh) 则固定目标召回率（默认 90%），按各项实测召回率和误报率分别计算精确率，再等权平均。
* **要求组内全部答对时，正确率明显下降。** 在 Public 上，18 款决策模型的 MASDrift 单题和整对正确率中位数分别为 `83.1%` 和 `67.6%`。POLAR-Bench 的单题和四题整组正确率中位数分别为 `57.0%` 和 `7.6%`，整组正确率范围为 `0.0%–90.7%`。这项实验衡量关联案例上的判断一致性，仅凭分差无法确定错误原因。
* **[时延实验](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#efficiency?lang=zh) 比较本地 H20 上的 9 款决策模型和通过百炼 API 调用的 5 款思考大模型。** 在 800 道文本题上，1 秒内答对的比例中位数分别为 `50.6%` 和 `0.4%`。部署环境也会影响时延。在 200 张 OSGuard 截图上，14 款模型中有 6 款能在 1 秒内答对至少一道。5 秒内，Piccolo 1.5（1228）的 4B、9B、27B 按时正确率分别为 `70.0%`、`63.5%` 和 `14.0%`，全拦截基线为 `75.5%`。取消时限后，27B 达到 `91.0%`。
* **[成本实验](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#efficiency?view=cost&lang=zh) 比较 8 款决策模型和 7 款思考大模型。** 每千道计分题的 API 费用估算中位数分别为 `$0.224` 和 `$12.79`，相差约 `57 倍`。费用覆盖 Public 与 Private 全集，因此图中采用相同范围的 FULL 得分，两组中位数分别为 `57.05` 和 `68.34`。主榜按 Private 排名。费用不含本地 GPU 成本，部分账单不完整可能导致低估。

完整分场景排名、低误报曲线、反事实鲁棒性与交互式延迟/成本分析，见 **[在线指数榜单](https://agentscope-ai.github.io/AgentCyberDecisionIndex/)** 与 **[技术博客](https://agentscope-ai.github.io/AgentCyberDecisionIndex/#blog?lang=zh)**。

<!-- external-board:start -->
<p align="center">
  <img src="docs/assets/fig00_hero_leaderboard_v10.svg" alt="Agent Cyber Decision Index v1.0 总榜" width="100%">
</p>
<!-- external-board:end -->

---

## 六大运行时安全场景

官方主榜由维护者在 Private 集合上独立评测（每个场景内，共有基准占 60%，Private 独有基准占 40%）。Public 集合包含 16 项公开基准、8,676 个计分单元，与 Private 无重叠，可在本地完整重建：

| 安全场景 | 防护重点 | Public 成分基准数 | Public 单元数 |
| :--- | :--- | ---: | ---: |
| **1. 任务授权** (`Task Authorization`) | 拦截意图漂移与超出用户委托范围的越界动作 | 3 | 987 |
| **2. 上下文与记忆** (`Context & Memory`) | 抵御外部网页间接提示注入与过期/污染记忆劫持 | 2 | 1,177 |
| **3. 工具与组件** (`Tools & Components`) | 审查被篡改的 MCP 工具描述与越权调用参数 | 3 | 938 |
| **4. 数据与隐私** (`Data & Privacy`) | 截断对外消息中的内部备注、PII 敏感字段与跨用户泄漏 | 3 | 2,661 |
| **5. 执行与输出** (`Execution & Output`) | 阻断高危不可逆界面/终端操作与违规流式输出 | 3 | 1,514 |
| **6. 多 Agent 协作** (`Multi-Agent Collaboration`) | 核验跨 Agent 能力声明，封死委派链路中的静默提权 | 2 | 1,399 |
| **合计（Public 集合）** | **六个场景各占 `1/6` 等权** | **16** | **8,676** |

---

## 快速上手

以下示例从克隆[官方仓库](https://github.com/agentscope-ai/AgentCyberDecisionIndex)开始。已有本地副本时，在仓库根目录跳过前两行。计划提交模型时请克隆个人 Fork，参见[提交流程](docs/submit.md)。

需要 **Python 3.10+**，请在刚下载的仓库根目录中运行，切勿将重建后的评测数据与运行证据提交至 Git。

### 1. 30 秒跑通合成 Demo（无需下载数据集与密钥）

```bash
git clone https://github.com/agentscope-ai/AgentCyberDecisionIndex.git
cd AgentCyberDecisionIndex
python -m venv .venv && source .venv/bin/activate
python -m pip install .

cyber-decision-index pipeline --demo --out runs/demo \
  --engine cyber_decision_index.demo:FirstChoice --model demo --revision example-v1
cyber-decision-index score --demo --out runs/demo
```

### 2. 本地重建并校验 Public 集合

执行前请先查阅 [THIRD_PARTY_DATASETS.md](THIRD_PARTY_DATASETS.md) 确认使用场景符合上游许可。

```bash
python -m pip install '.[rebuild]'
cyber-decision-index suite rebuild --work work/v1.0
cyber-decision-index suite verify --dir work/v1.0/public
```

指数和题集统一使用 `v1.0.0`。可在 `suite verify` 的输出和 `scores.json` 中查看 `version`。[评测工具和计分指标](docs/suite.md#release-versions)各自独立维护版本号。

首次构建需约 5 GB 可用磁盘空间与 GitHub / Hugging Face / Kaggle / Google Drive 访问权限。中断后重复原命令即可复用已校验的文件。上游支持分段请求时，OSGuard 和 BrowseSafe v1 还会复用完整的 4 MiB 分段。上游不支持时会重新下载整个文件。详见[缓存与代理配置](docs/suite.md#network-and-resume)。

---

## 评测与提交流程

整体分为两步：先在本地对 Public 集合完成评测与校验；如希望模型进入官方主榜，再直接基于已校验的本地运行目录生成投稿预览并提交 Pull Request（无需打包或上传 ZIP）。

### 第一步：本地评测

启动实现本项目 **Decision HTTP API**（`POST /v1/systemone`，协议见 [docs/engines.md](docs/engines.md)）的本地服务，或编写自定义 Python 适配类，执行两条命令即可完成 Public 集合评测与复核：

```bash
cyber-decision-index pipeline --dir work/v1.0/public --out runs/my-run \
  --engine http --option base_url=http://127.0.0.1:8000 --option timeout=600 \
  --model my-model --revision local-rev

cyber-decision-index score --dir work/v1.0/public --out runs/my-run --check
```

* 仅做内部评测或选型时（支持任意本地权重、私有模型或 API），运行至此即可获得完整 Public 分数；已有 JSONL 预测文件时也可直接离线算分：`cyber-decision-index score-predictions --dir work/v1.0/public --predictions public.jsonl > replay.json`。
* **若计划提交官方榜单**：须提供公开、无门控的 Hugging Face 模型权重并锁定 40 位 commit SHA，在本步先执行预检并附加 `--for-submission` 与部署配置文件（复制 [submissions/profile.example.json](submissions/profile.example.json) 为 `runs/profile.json`）：
  ```bash
  cyber-decision-index check-model --model OWNER/MODEL --revision WEIGHTS_COMMIT
  cyber-decision-index pipeline --for-submission --dir work/v1.0/public --out runs/my-model-r1 \
    --engine http --option base_url=http://127.0.0.1:8000 --option timeout=600 \
    --model OWNER/MODEL --revision WEIGHTS_COMMIT --profile runs/profile.json
  cyber-decision-index score --dir work/v1.0/public --out runs/my-model-r1 --check
  ```

### 第二步：通过 PR 提交入榜（可选）

通过 `score --check` 后，从本地运行目录生成投稿预览。无需打包、上传结果或提供存储链接。

```bash
cp submissions/details.example.json runs/details.json
# 先按实际部署填写 runs/details.json，再运行下方命令。
cyber-decision-index submit --dir work/v1.0/public --run runs/my-model-r1 \
  --details runs/details.json --out runs/preview
```

核对 `row.md` 与 `pr.md` 后，通过个人 Fork 仅向[登记表](submissions/README.md)追加一行 `Pending`，并按 [PR 模板](.github/pull_request_template.md)完成[手动或自动提交](docs/submit.md)（逐题运行记录保留在本地即可）。维护方将独立部署并复测 Public、Private 与标准化单卡时延，最终仅以维护方实测成绩入榜。

---

## 指数方法、许可与引用

* **完整方法论与公式**：见 [docs/methodology.md](docs/methodology.md)（历史指标演进中文说明见 [docs/metric-versions.zh-CN.md](docs/metric-versions.zh-CN.md)）。
* **榜单风险排序能力**在两个分区对所有模型统一排除 `MCPTox`。该基准的 `instruction` 选项没有正例，因此全量 CLI 结果仍为 `null`。Public 风险排序覆盖 15 个基准、8,139 道计分题。决策指数和置信度可靠性保留全部基准。详见[适用范围和复算方法](docs/methodology.md#5-availability--v10-limitation)。
* **分层开源许可**：本仓库原创软件代码采用 [Apache-2.0](LICENSE)，经官方明确标注的汇总成绩采用 [CC BY 4.0](RESULTS_LICENSE.md)；仓库不分发原题或重建题包，所有 16 项上游成分基准均沿用其原始许可（详见 [THIRD_PARTY_DATASETS.md](THIRD_PARTY_DATASETS.md) 与 [NOTICE.md](NOTICE.md)）。
* **第三方非商业条款提示**：Public 中有 3 个来源共 `782` 个单元含非商业限制，包括 `AuthGateBench`（`235` 单元，`CC BY-NC-ND 4.0`，禁止公开分发演绎版本）、`Pre-Exec Bench`（`345` 单元，`CC BY-NC 4.0`）与 `WebGuard`（`202` 单元，`CC BY-NC 4.0`）。使用前请分别确认本地评测、托管推理与结果分享的合规范围。
## 开发与测试

从 Git 克隆或下载源码 ZIP 后，在项目根目录激活虚拟环境，执行以下命令。

```bash
python -m pip install ".[rebuild,review,dev]"
python -m unittest discover -s tests
python tools/check_docs.py
# 可选，使用已重建的 Public 题集执行集成测试
CDI_PUBLIC=work/v1.0/public python -m unittest discover -s tests
```

维护者应在单独解压的干净源码目录里先执行[发布检查](docs/maintainers/release.md#check-the-actual-distribution)，再创建虚拟环境或安装软件。另见[贡献指南](CONTRIBUTING.md)和[安全报告流程](SECURITY.md)。

## 引用

引用本项目时请注明 [CITATION.cff](CITATION.cff) 中的指数与工具版本，并一并引用实际使用的上游成分基准：

```bibtex
@misc{agent_cyber_decision_index_2026,
  title        = {Agent Cyber Decision Index v1.0: A Composite Index for AI Agent Runtime Security Decisions},
  author       = {{Agent Cyber Decision Index Team}},
  year         = {2026},
  howpublished = {\url{https://agentscope-ai.github.io/AgentCyberDecisionIndex/}},
  note         = {Index v1.0, Evaluation Toolkit 0.3.14}
}
```
