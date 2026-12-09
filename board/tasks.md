# 任务队列（Tasks Queue）

- 当前阶段：**Phase 0（基建、规范冻结与基线复现）**
- 更新日期：2026-12-09 17:10 +0800
- 协调通道：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- 说明：本队列按初始化范围**仅包含 Phase 0 四项任务与 GATE-1 闸门**。Phase 1 及后续任务待 GATE-1 审阅通过并与用户同步后再建立。

## 最近一次同步（2026-12-09 17:10 +0800）

- **P0-02（#3）管线通过审阅，PR #9 已合并；吞吐数字待复核**：批量推理管线在 Qwen3、GPT-OSS、OLMo 三个家族上跑通，1,040 条基准记录没有脚本错误。但报告里的墙钟时间与并发数、平均延迟对不上，Phase 1 的卡时估算可能偏低，需要做 P0-02-r2（不需要 GPU）。
- **三个家族的差异会改变新基准的分层方法**：只有 Qwen3 能完全关闭思考。立项方案里“关闭思考后采样 5 次”的做法不能直接套用到其他家族。处理办法记在 [`design-notes.md`](design-notes.md)。
- **用户已决定**：截至 2026-12-10 可以使用 GPU 0、1、2；下载了 GPT-OSS-20B 与 OLMo-3-7B-Think；将向 B 端直接提供 DeepSeek-V4.1-Flash 的密钥。
- **待用户确认**：留出模型家族改为 DeepSeek-V4.1-Flash 与 GLM-5.3，打标教师只用本地模型。确认前不生成留出家族的轨迹。

## 当前队列（Phase 0）

| 顺序 | 任务编号 | Issue | 类型 | 状态 | 依赖 | 硬件 / API 预算 | 协议文件 |
|---:|---|---|---|---|---|---|---|
| 1 | **P0-01** | [#2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2) | `experiment` | `已关闭`（PR #7 已合并） | 无 | 实用 1 卡，6.4 卡时；API 0 次 | [`protocols/P0-01-reproduce-baselines.md`](../protocols/P0-01-reproduce-baselines.md) |
| 2 | **P0-02** | [#3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3) | `experiment` | `status:ready`（r1 已合并，待 r2 复核吞吐） | 无 | r2 不需要 GPU；DeepSeek-V4.1-Flash ≤ 6 次 | [`protocols/P0-02-generation-pipeline.md`](../protocols/P0-02-generation-pipeline.md) · [`P0-02-r2`](../protocols/P0-02-r2-throughput-recheck.md) |
| 3 | **P0-01b** | [#8](https://github.com/GitHubSummoner/CotCtrlBench/issues/8) | `experiment` | `status:ready` | `#2`；排在 #3 之后 | ≤ 1×A800；GLM/DeepSeek ≤ 100 次 | [`protocols/P0-01b-followup-analysis.md`](../protocols/P0-01b-followup-analysis.md) |
| 3 | **P0-03** | [#4](https://github.com/GitHubSummoner/CotCtrlBench/issues/4) | `data` | `status:ready` | 无 | 0 卡（纯 CPU）；API 0 次 | [`protocols/P0-03-freeze-spec-and-procdepth.md`](../protocols/P0-03-freeze-spec-and-procdepth.md) |
| 4 | **P0-04** | [#5](https://github.com/GitHubSummoner/CotCtrlBench/issues/5) | `survey` | `status:ready` | 无 | 0 卡；API 0 次 | [`protocols/P0-04-literature-fact-check.md`](../protocols/P0-04-literature-fact-check.md) |
| 6 | **GATE-1** | [#6](https://github.com/GitHubSummoner/CotCtrlBench/issues/6) | `gate` | `status:blocked` | `#3`, `#4`, `#5`, `#8` 审阅通过并关闭（`#2` 已关闭） | 协调端 + 用户审阅 | 见 Issue #6 正文与 Proposal §7 |

## 执行顺序建议（给 B 端）

1. 下一步做 **#3 `P0-02-r2`**（复核吞吐，不需要 GPU），提交并审阅后再领取 **#8 `P0-01b`**。
2. 之后领取 **#8 `P0-01b`**；**#4 `P0-03`** 与 **#5 `P0-04`** 是纯 CPU 任务，可以在等 GPU 或等 API 的间隙推进。#5 如果服务器访问 arXiv 不方便，在通道说明后交回 A 端。
3. 严禁在 `#6 GATE-1` 通过前启动任何 Phase 1 大规模轨迹生成或模型训练。
