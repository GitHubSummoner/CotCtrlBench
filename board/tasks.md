# 任务队列（Tasks Queue）

- 当前阶段：**Phase 0（基建、规范冻结与基线复现）**
- 更新日期：2026-12-09 17:35 +0800
- 协调通道：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- 说明：本队列按初始化范围**仅包含 Phase 0 四项任务与 GATE-1 闸门**。Phase 1 及后续任务待 GATE-1 审阅通过并与用户同步后再建立。

## 最近一次同步（2026-12-09 17:35 +0800）

- **P0-02（#3）已通过审阅并关闭**：批量推理管线的代码和吞吐数字都已核实。单张 A800 的实测吞吐：Qwen3-14B 约 595 token/秒，GPT-OSS-20B 约 635，OLMo-3-7B-Think 约 459。
- **第一阶段算力估算**（见 [`design-notes.md`](design-notes.md) 的 D8）：5 万条 Qwen3 长度的轨迹约 51 卡时；OLMo 不设输出上限时约 303 卡时，需要限制份额并设置输出上限。
- **DeepSeek-V4.1-Flash 接口已验证**：推理内容和最终答案分开返回，可以关闭思考。只在短算术题上测过，关闭思考后能否答对难题还没有测。
- **用户已决定**：可用显卡改为 GPU 0、2、3；已向 B 端提供 DeepSeek-V4.1-Flash 的密钥。
- **用户已决定**：留出模型家族定为 DeepSeek-V4.1-Flash 与 GLM-5.3；批准下载 `Olmo-3-7B-Instruct`；人工标注后置，打标优先使用强模型 API。
- **待用户确认**：打标改用 API 后，现行 2 万次的 API 调用上限不够，需要新的上限。
- **B 端状态**：#8、#4、#5 尚未被领取。B 端上一次会话已结束，需要重新发送接入提示。

## 当前队列（Phase 0）

| 顺序 | 任务编号 | Issue | 类型 | 状态 | 依赖 | 硬件 / API 预算 | 协议文件 |
|---:|---|---|---|---|---|---|---|
| 1 | **P0-01** | [#2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2) | `experiment` | `已关闭`（PR #7 已合并） | 无 | 实用 1 卡，6.4 卡时；API 0 次 | [`protocols/P0-01-reproduce-baselines.md`](../protocols/P0-01-reproduce-baselines.md) |
| 2 | **P0-02** | [#3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3) | `experiment` | `已关闭`（PR #9、#10 已合并） | 无 | 实用约 7.5 卡时；DeepSeek-V4.1-Flash 6 次 | [`protocols/P0-02-generation-pipeline.md`](../protocols/P0-02-generation-pipeline.md) · [`P0-02-r2`](../protocols/P0-02-r2-throughput-recheck.md) |
| 3 | **P0-01b** | [#8](https://github.com/GitHubSummoner/CotCtrlBench/issues/8) | `experiment` | `status:ready` | `#2`；排在 #3 之后 | ≤ 1×A800；GLM/DeepSeek ≤ 100 次 | [`protocols/P0-01b-followup-analysis.md`](../protocols/P0-01b-followup-analysis.md) |
| 3 | **P0-03** | [#4](https://github.com/GitHubSummoner/CotCtrlBench/issues/4) | `data` | `status:ready` | 无 | 0 卡（纯 CPU）；API 0 次 | [`protocols/P0-03-freeze-spec-and-procdepth.md`](../protocols/P0-03-freeze-spec-and-procdepth.md) |
| 4 | **P0-04** | [#5](https://github.com/GitHubSummoner/CotCtrlBench/issues/5) | `survey` | `status:ready` | 无 | 0 卡；API 0 次 | [`protocols/P0-04-literature-fact-check.md`](../protocols/P0-04-literature-fact-check.md) |
| 6 | **GATE-1** | [#6](https://github.com/GitHubSummoner/CotCtrlBench/issues/6) | `gate` | `status:blocked` | `#3`, `#4`, `#5`, `#8` 审阅通过并关闭（`#2` 已关闭） | 协调端 + 用户审阅 | 见 Issue #6 正文与 Proposal §7 |

## 执行顺序建议（给 B 端）

1. 下一步领取 **#8 `P0-01b`**，然后是 **#4 `P0-03`** 与 **#5 `P0-04`**。这三项互不依赖，不必等待协调端对前一项的审阅。
2. 之后领取 **#8 `P0-01b`**；**#4 `P0-03`** 与 **#5 `P0-04`** 是纯 CPU 任务，可以在等 GPU 或等 API 的间隙推进。#5 如果服务器访问 arXiv 不方便，在通道说明后交回 A 端。
3. 严禁在 `#6 GATE-1` 通过前启动任何 Phase 1 大规模轨迹生成或模型训练。
