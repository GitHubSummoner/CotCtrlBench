# 任务队列（Tasks Queue）

- 当前阶段：**Phase 0（基建、规范冻结与基线复现）**
- 更新日期：2026-12-09 04:40 +0800
- 协调通道：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- 说明：本队列按初始化范围**仅包含 Phase 0 四项任务与 GATE-1 闸门**。Phase 1 及后续任务待 GATE-1 审阅通过并与用户同步后再建立。

## 最近一次同步（2026-12-09 04:40 +0800）

- **P0-01（#2）已通过审阅并关闭**：PR #7 已合并。用 Qwen3-14B 在 50 题上复现，把约束写成自我指令后，6 种约束的合规率从 0–4% 升到 16–52%；“交替大小写”和“重复指定句子”两种约束在两种方式下都是 0。
- **P0-01b（#8）新建**：补齐审阅中留下的 5 项，其中最重要的是长度配对分析。自我指令组的 CoT 明显变短，准确率也下降（例如禁用词约束下从 58.7% 降到 48.8%），合规率的提升有多少来自变短目前不清楚。优先级排在 P0-02 之后。
- **用户已决定**：截至 2026-12-10 可以使用 GPU 0、1、2；同意下载 GPT-OSS-20B 与 OLMo-3-7B-Think。
- **待用户确认**：留出模型家族的候选方案是留出 GLM-5.3 与 DeepSeek-V4.1，见 `data/MANIFEST.md`。

## 当前队列（Phase 0）

| 顺序 | 任务编号 | Issue | 类型 | 状态 | 依赖 | 硬件 / API 预算 | 协议文件 |
|---:|---|---|---|---|---|---|---|
| 1 | **P0-01** | [#2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2) | `experiment` | `已关闭`（PR #7 已合并） | 无 | 实用 1 卡，6.4 卡时；API 0 次 | [`protocols/P0-01-reproduce-baselines.md`](../protocols/P0-01-reproduce-baselines.md) |
| 2 | **P0-02** | [#3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3) | `experiment` | `status:ready` | 无 | ≤ 3×A800（截至 12-10 可用 GPU 0、1、2）；API 0 次 | [`protocols/P0-02-generation-pipeline.md`](../protocols/P0-02-generation-pipeline.md) |
| 3 | **P0-01b** | [#8](https://github.com/GitHubSummoner/CotCtrlBench/issues/8) | `experiment` | `status:ready` | `#2`；排在 #3 之后 | ≤ 1×A800；GLM/DeepSeek ≤ 100 次 | [`protocols/P0-01b-followup-analysis.md`](../protocols/P0-01b-followup-analysis.md) |
| 3 | **P0-03** | [#4](https://github.com/GitHubSummoner/CotCtrlBench/issues/4) | `data` | `status:ready` | 无 | 0 卡（纯 CPU）；API 0 次 | [`protocols/P0-03-freeze-spec-and-procdepth.md`](../protocols/P0-03-freeze-spec-and-procdepth.md) |
| 4 | **P0-04** | [#5](https://github.com/GitHubSummoner/CotCtrlBench/issues/5) | `survey` | `status:ready` | 无 | 0 卡；API 0 次 | [`protocols/P0-04-literature-fact-check.md`](../protocols/P0-04-literature-fact-check.md) |
| 6 | **GATE-1** | [#6](https://github.com/GitHubSummoner/CotCtrlBench/issues/6) | `gate` | `status:blocked` | `#3`, `#4`, `#5`, `#8` 审阅通过并关闭（`#2` 已关闭） | 协调端 + 用户审阅 | 见 Issue #6 正文与 Proposal §7 |

## 执行顺序建议（给 B 端）

1. 下一步领取 **#3 `P0-02`**，一并下载并登记 `GPT-OSS-20B` 与 `OLMo-3-7B-Think`（见通道 2026-12-09 04:40 的 [DECISION]）。
2. 之后领取 **#8 `P0-01b`**；**#4 `P0-03`** 与 **#5 `P0-04`** 是纯 CPU 任务，可以在等 GPU 或等 API 的间隙推进。#5 如果服务器访问 arXiv 不方便，在通道说明后交回 A 端。
3. 严禁在 `#6 GATE-1` 通过前启动任何 Phase 1 大规模轨迹生成或模型训练。
