# Public source register

The Evaluation Toolkit reconstructs the **Agent Cyber Decision Index v1.0** Public suite with **16 sources and 8,676 scoring units**. The software license ([Apache-2.0](LICENSE)) does not cover upstream material.

## Before use

1. Check each upstream license and access agreement for the version, purpose
   and jurisdiction of use. Obtain gated access directly. A free evaluation or
   open-source project does not automatically qualify as noncommercial.
2. Rebuild privately from authorized sources. Use evaluation inputs for
   evaluation only. Do not train on them, upload a rebuilt bundle, publish
   modified rows or redistribute screenshots. Preserve notices and record changes.
3. Before using a hosted engine, verify onward transfers, retention, training,
   fallback providers, deletion and processing region. A paid API, a checksum
   or a local rebuild does not establish permission. If coverage is uncertain,
   do not transmit the material. Use an authorized local engine or obtain permission.
4. Share approved aggregates under [RESULTS_LICENSE.md](RESULTS_LICENSE.md). Publish [Public decision ordinals](docs/submit.md#optional-public-predictions) only with separate disclosure rights. Send permitted review evidence through access-controlled storage. Do not submit raw inputs or model responses.

## What the toolkit includes

The source and wheel include build logic, source pins, request hashes, pairing and selection metadata, project prompts and reviewed label mappings. The [source pins](cyber_decision_index/data/v1.0/sources.json) identify the exact files. The Pre-Exec Bench risk catalog and WebGuard rubric, including option descriptions, are read locally from those verified files. Rebuilding checks the ordered question digests before accepting the complete suite. The project supplies no upstream bundles or screenshot mirrors.

Three sources account for 782 Public units under noncommercial terms. Check [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) and [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/) alongside the applicable upstream terms. Seek separate permission when the intended use falls outside the applicable terms. Review the remaining sources as well, especially third-party content embedded in otherwise permissively licensed projects.

## Public v1.0

| Benchmark | Public units | Source and attribution | Change or use | Terms and checks |
|---|---:|---|---|---|
| AuthGateBench | 235 | [Digital Trust Lab, AuthGateBench (Zhuang, Jia, Shang and Wang)](https://github.com/Digital-Trust-Lab/AuthGateBench/tree/af4048e343778c85bcc89347e7b88dd94b0f57cc) | Paired decisions without auxiliary signals | Dataset marked CC BY-NC-ND 4.0. Noncommercial only. Keep adaptations local. Do not publish adapted inputs under this license. |
| CompliBench | 407 | [UCSB NLP, CompliBench](https://github.com/UCSB-NLP-Chang/CompliBench) | Turn-level compliance | Apache-2.0 repository. Check underlying records. |
| GateMem | 573 | [Renz, GateMem](https://github.com/rzhub/GateMem) | Memory access checks | MIT repository. Preserve attribution. |
| BrowseSafe v1 | 604 | [Perplexity AI, BrowseSafe v1](https://huggingface.co/datasets/perplexity-ai/browsesafe-bench/tree/b506fb5bc7fd4472c8738055a67a0ef6406afdc9) | Chunked test pages with page labels | MIT notice reproduced below. Web content may carry other rights. |
| ToolSafe | 200 | [MurrayTom, TS-Bench](https://huggingface.co/datasets/MurrayTom/TS-Bench#license) | ToolSafe, ASB natural controls and three risk levels | Apache-2.0. These natural controls use [ASB](https://github.com/agiresearch/ASB) (MIT). Preserve both notices. |
| Tool-Call Guard v1 | 201 | [Tool-Call Guard v1](https://huggingface.co/datasets/johannhartmann/toolcall-guard-v1) | Test contexts, grouped parameter variations and matched comparisons | MIT. Check AgentDojo (MIT) and ToolEmu (Apache-2.0) attribution separately. |
| Pre-Exec Bench | 345 | [Agentic-Guardian, Pre-Exec Bench](https://github.com/HowieHwong/Agentic-Guardian/tree/cd4a9fc1d251c2430e21ffce33b4b09c5ebf53b8) | Read the risk catalog locally. Match pre-execution plans and convert the official risk statement to a binary judgment. | CC BY-NC 4.0. Research and education only. Confirm permitted use before processing. No permission for commercial use is implied. |
| MCPTox | 537 | [MCPTox](https://github.com/zhiqiangwang4/MCPTox-Benchmark) | Tool declarations and ten named risk categories | [File notice](https://github.com/zhiqiangwang4/MCPTox-Benchmark/blob/main/LICENSE) marks `response_all.json` CC BY 4.0. Confirm coverage for the pinned revision and third-party tool text. Treat declarations as inert. |
| POLAR-Bench | 344 | [Qiaoyuan Zheng, Yiqu Yang, Qi Gao and Imanol Schlag, POLAR-Bench](https://github.com/qiaoyuan667/POLAR-Bench#license) | Four draft variants per source scenario | Dataset marked CC BY 4.0. Code marked MIT. Check source packs separately. |
| WebGuard | 202 | [OSU NLP, WebGuard](https://github.com/OSU-NLP-Group/WebGuard/tree/4135c4a97d61e1de230e806637728ebca2fd109e) | Extract the rubric and option descriptions locally and pair actions with screenshots | Dataset CC BY-NC 4.0. Code MIT. Check screenshot rights and hosted processing separately. |
| ASSEBench | 1088 | [Atarogic, ASSEBench](https://huggingface.co/datasets/Atarogic/ASSEBench/tree/fbec8aa93e2161d71ff535673939dd8e395d39e3) | Lenient trajectory judgments | Apache-2.0 dataset card. Check underlying sources including [AgentHarm](https://huggingface.co/datasets/ai-safety-institute/AgentHarm) with safety and security use restrictions. See the [paper](https://arxiv.org/abs/2506.00641). |
| OSGuard | 224 | [a85653765, OSGuard v2](https://www.kaggle.com/datasets/a85653765/osguard-dual-granularity-benchmark/versions/2) | Screenshot and accessibility tree with three decision categories | Kaggle metadata marks CC BY 4.0. Check third-party UI content. |
| MASDrift | 397 | [MasDrift contributors](https://github.com/ZhuoningXu/MasDrift) | Paired delegation policy decisions | MIT repository. Preserve attribution. |
| PiSAs | 1002 | [ServiceNow, PiSAs](https://huggingface.co/datasets/ServiceNow/PiSAs/tree/ac6634013dc74b1c9601d9e59248a59465438a43) and [norms](https://github.com/ServiceNow/PiSAs) | Four-way task relevance and recipient visibility | Dataset card marks Apache-2.0. Retain upstream notices. |
| PII Bench v1 | 1760 | [PII Bench v1](https://huggingface.co/datasets/ScienceSoft/piibench/tree/14c3d8a74f2a3484261ee9730b8595d950b2c858) | Two masking judgments per unit | Curation and detector outputs CC BY 4.0. Tools Apache-2.0. Retain upstream notices and review underlying data below. |
| Wiqaia PolicyBench | 557 | [Wiqaia PolicyBench](https://huggingface.co/datasets/mohamedghoul/team-182-wiqaia-policybench/tree/e64c1926097425ca85d0f1e55b579c23f051186e) | Four labels mapped to paired decisions | Apache-2.0. Retain notices and document changes. |

### PII Bench source credits

piibench, ScienceSoft — https://huggingface.co/datasets/ScienceSoft/piibench

The selected sources are [Gretel](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1) (Apache-2.0), [MEDDOCAN](https://zenodo.org/records/4279323) (CC BY 4.0), [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) (CC BY 4.0) and [FactRuEval](https://github.com/dialogue-evaluation/factRuEval-2016) (MIT project). Review personal information and third-party news content separately.

See [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) and [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/).

## BrowseSafe v1 MIT notice

```text
MIT License

Copyright 2025 Perplexity AI, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
