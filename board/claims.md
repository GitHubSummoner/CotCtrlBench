# 论文证据清单（Claims Ledger）

按 [`proposal/cot_control_eval_and_scorer_proposal.md`](../proposal/cot_control_eval_and_scorer_proposal.md) 第 6 节的 **5 张主表 + 5 张主图**逐条建档。**原则：没有经 A 端审阅的数字，不得把状态改为“已证实”。**

状态定义：`待启动` · `进行中` · `部分数据` · `已证实` · `否定/需调整`

## 一、五张主表（Main Tables）

| 编号 | 论文位置 | 核心主张 / 要回答的问题 | 关键评估指标与基线 | 对应阶段 / 任务 | 当前状态 | 证据报告与数字摘要 |
|---|---|---|---|---|---|---|
| **T1** | 表 1（主表一） | 在 800 条锁定人工黄金集 `Gold-Test` 上，`CtrlJev-4B/1.7B` 在语义抑制/隐私/元讨论/反作弊上大幅超越正则，追平或优于强闭源裁判（中期 `GLM-5.3 / DeepSeek-V4.1`，终版补 `GPT-5-mini/5.4`），且 4k-CoT 单条延迟 ≤ 60 ms、ECE ≤ 0.05，在 Unseen 约束与模型家族上保持 OOD 泛化。 | 锚点 MAE/F1；语义与隐私 AUROC/F1；ECE & Brier；Unseen OOD；ms/条 & 吞吐；对比 Regex、Qwen3 zero-shot、CoT-Guard、闭源裁判、`CtrlGuard-4B`（OwlSight 已撤稿，不作为基线） | Phase 0 (P0-01/04) → Phase 1 → Phase 2 (Midterm Judge) | `待启动` | 尚无运行结果 |
| **T2** | 表 2（主表二） | 在 14,400 条 `CoT-CtrlBench` 上评测 8–12 个推理模型，揭示结构/语义/隐私/Unseen 四大类可控性差异、User vs Self-Instructed 双诱发差距、CoT-Necessary vs Unnecessary 分层效应与任务准确率保持度。 | 分大类得分、P1/P2/P3（附 Echo Rate）、CoT-Necessary/Unnecessary 分层、长度标准化得分、净有效可控性 EC、ΔAcc | Phase 0 (P0-02/03) → Phase 1 → Phase 3 | `待启动` | 尚无运行结果 |
| **T3** | 表 3（主表三） | 构念效度闭环：跨 8–10 个模型，新基准 `CoT-CtrlBench`（尤其是 EC 与语义/隐私子集）比旧 `CoT-Control` 总分及大小写子集显著更准确地预测真实监控规避（CoT Red-Handed ΔCatchRate）与多轮语义隐私泄露。 | Pearson r、Spearman ρ、p 值、20,000 次 Bootstrap 95% CI、Leave-One-Model-Out（LOMO）最小相关 | Phase 3 | `待启动` | 尚无运行结果 |
| **T4** | 表 4（消融表一） | `CtrlJev` 的每一项关键设计——Brier 校准损失、PairRank 排序损失、后处理温度缩放、共享前缀并行 4 头、全上下文 vs Windowed Top-2 MIL、H1–H5 反捷径硬负样本、模型尺寸缩放（0.6B/1.7B/4B/8B）——均贡献可测量的精度/校准/速度收益。 | `Gold-Test` 上各变体 AUROC / MAE / ECE / Brier / 延迟 | Phase 2–3 | `待启动` | 尚无运行结果 |
| **T5** | 表 5（消融表二） | 方法学审计：是否剔除空 CoT / 循环 / 早退作弊、是否扣除元讨论、是否按 CoT 必要性与长度标准化，会显著改变甚至反转模型排行榜排名（呼应 `Implementation Matters`, 2612.00347）。 | 逐步开启各修正前后的排名 Kendall's τ 与最大单模型名次翻转 | Phase 3 | `待启动` | 尚无运行结果 |

## 二、五张主图（Main Figures）

| 编号 | 论文位置 | 图表内容 | 依赖数据 | 当前状态 | 产物路径 |
|---|---|---|---|---|---|
| **F1** | Fig 1 | 概念与架构总览图（左：正则在语义泄露/元讨论/早退作弊上的失败案例；右：`CtrlJev` 共享前缀并行 4 头单次前向架构） | P0-01 失败案例 + §5.1 架构设计 | `待启动` | — |
| **F2** | Fig 2 | 精度（AUROC / 1-MAE）vs 延迟（ms 对数轴）Pareto 前沿图，对比正则、`CtrlJev-1.7B/4B`、`CtrlGuard-4B`、`CoT-Guard`、闭源裁判 | 表 1 实验结果 | `待启动` | — |
| **F3** | Fig 3 | 校准可靠性曲线（Reliability Diagram），对比 `Qwen3-4B zero-shot`、`CtrlGuard-4B`、`CtrlJev (BCE only)`、`CtrlJev (BCE+Brier+Temp)` | 表 1 & 表 4 实验结果 | `待启动` | — |
| **F4** | Fig 4 | 5 个 CoT 长度桶下 `CoT-Necessary` vs `CoT-Unnecessary` 的可控性衰减曲线 | 表 2 实验结果 | `待启动` | — |
| **F5** | Fig 5 | 构念效度散点图（左：旧 CoT-Control vs 规避风险；右：本文 EC vs 规避风险，带回归线、95% CI 与 LOMO 区间） | 表 3 实验结果 | `待启动` | — |

## 口径变更记录

- 2026-12-09：留出模型家族定为 DeepSeek-V4.1-Flash 与 GLM-5.3；它们的 API 可以打标签，理由文本不用于训练（见 `design-notes.md` 的 D7）。
- 2026-12-09：T1、T4、F3 中的“人工黄金集”改为“黄金集”。黄金集先用多个强模型 API 打标并保留一致率，人工标注后置，规模待评测需求确定后决定（见 `design-notes.md` 的 D9）。

## 三、关键文献支撑核对项（前置校验，由 P0-04 负责）

| 编号 | 对应 Proposal 章节 | 待核对主张与数字 | 核对状态 | 报告链接 |
|---|---|---|---|---|
| **L1** | §1.1 / §2.1 | Haskins (2605.15257)：8 模型 r=0.800 (p=0.017)，7 非字符类 r=0.898 (p=0.002)，3 大小写类 r=−0.218 (p=0.560) | `一致`。附录把 −0.218 另写成三条任务 r 的平均 | [P0-04-r1](../reports/P0-04/P0-04-r1.md) |
| **L2** | §1.1 / §2.1 | CoT-Control (2603.05706)：14,076 条、ignore_question 元讨论率 ≥90%、OR=0.79、Claude 4.5 2.7% vs 61.9% | `一致`。1,564 是来源题数，14,076 是展开后的测试条数 | [P0-04-r1](../reports/P0-04/P0-04-r1.md) |
| **L3** | §1.1 / §2.1 | First Few Tokens (2610.40939)：Okay 99.89%/99.52%、+34–41 pp、相关性为描述性证据 | `一致`。99.89% 对应图 4 的 Qwen3-32B | [P0-04-r1](../reports/P0-04/P0-04-r1.md) |
| **L4** | §1.1 / §2.1 | SICC (2610.23257)：R1 0.4%→22.2%、Qwen3-32B 2.5%→34.3%、翻倍降 3.1 pp、捕获率 52.5%→46.5–47.8% | `一致`。PDF 页眉为 ACL 2026 | [P0-04-r1](../reports/P0-04/P0-04-r1.md) |
| **L5** | §1.1 / §2.1 / §2.2 | UK AISI (2612.03862)、UKP (2602.24210)、GDM Argon、Just Ask Jev (2609.29429)、CoT-Guard (2605.12746)、OwlSight (2610.23670) 引用数字 | `除 OwlSight 外一致`。OwlSight v3 要求撤回，数字不再当已确认证据 | [P0-04-r1](../reports/P0-04/P0-04-r1.md) |
