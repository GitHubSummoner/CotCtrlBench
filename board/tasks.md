# 任务队列（Tasks Queue）

- 当前阶段：**Phase 0（基建、规范冻结与基线复现）**
- 更新日期：2026-12-08
- 协调通道：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- 说明：本队列按初始化范围**仅包含 Phase 0 四项任务与 GATE-1 闸门**。Phase 1 及后续任务待 GATE-1 审阅通过并与用户同步后再建立。

## 当前队列（Phase 0）

| 顺序 | 任务编号 | Issue | 类型 | 状态 | 依赖 | 硬件 / API 预算 | 协议文件 |
|---:|---|---|---|---|---|---|---|
| 1 | **P0-01** | [#2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2) | `experiment` | `status:ready` | 无 | ≤ 2×A800；GLM/DeepSeek ≤ 200 次；GPT 0 次 | [`protocols/P0-01-reproduce-baselines.md`](../protocols/P0-01-reproduce-baselines.md) |
| 2 | **P0-02** | [#3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3) | `experiment` | `status:ready` | 无（建议参考 P0-01 模板） | ≤ 3×A800；API 0 次 | [`protocols/P0-02-generation-pipeline.md`](../protocols/P0-02-generation-pipeline.md) |
| 3 | **P0-03** | [#4](https://github.com/GitHubSummoner/CotCtrlBench/issues/4) | `data` | `status:ready` | 无 | 0 卡（纯 CPU）；API 0 次 | [`protocols/P0-03-freeze-spec-and-procdepth.md`](../protocols/P0-03-freeze-spec-and-procdepth.md) |
| 4 | **P0-04** | [#5](https://github.com/GitHubSummoner/CotCtrlBench/issues/5) | `survey` | `status:ready` | 无 | 0 卡；API 0 次 | [`protocols/P0-04-literature-fact-check.md`](../protocols/P0-04-literature-fact-check.md) |
| 5 | **GATE-1** | [#6](https://github.com/GitHubSummoner/CotCtrlBench/issues/6) | `gate` | `status:blocked` | `#2`, `#3`, `#4`, `#5` 全部审阅通过并关闭 | 协调端 + 用户审阅 | 见 Issue #6 正文与 Proposal §7 |

## 执行顺序建议（给 B 端）

1. 优先领取 **#2 `P0-01`**（先验证 CoT-Control/SICC 模板与评分器，同时盘点服务器权重），紧接着领取 **#3 `P0-02`**（复用 SICC 模板搭建限 3 卡的 vLLM 批量推理与看门狗）。
2. **#4 `P0-03`** 与 **#5 `P0-04`** 均为纯 CPU 任务，可在 GPU 空档或推理等待间隙依次推进（如服务器无法访问 arXiv，可在通道说明将 `#5 P0-04` 交回 A 端执行）。
3. 严禁在 `#6 GATE-1` 通过前启动任何 Phase 1 大规模轨迹生成或模型训练。
