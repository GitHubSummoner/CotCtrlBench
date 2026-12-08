# 调研核对协议 P0-04：核对立项方案与精读报告中的全部关键文献数字

- 任务类型：`survey`
- 对应阶段：Phase 0（证据基线校验）
- 对应 Proposal：[`proposal/cot_control_eval_and_scorer_proposal.md`](../proposal/cot_control_eval_and_scorer_proposal.md) §1、§2 及 [`board/claims.md`](../board/claims.md) 第三节（L1–L5）
- 依赖：无（纯文献核对任务，不占 GPU、不消耗闭源 API；可由 B 端在空档期执行，或由 A 端接手完成）

---

## 1. 要回答的问题

[`proposal/cot_control_eval_and_scorer_proposal.md`](../proposal/cot_control_eval_and_scorer_proposal.md)（尤其是 §1 与 §2 对比表）、[`literature/cot_controllability_literature_survey.md`](../literature/cot_controllability_literature_survey.md) 以及 `literature/paper_reports/` 中 6 篇精读报告所引用的全部关键数字、arXiv 编号、链接与实验口径，是否 100% 与各篇论文原文（含最新版本 PDF/HTML 及其附录）一致？是否存在未核实项、版本更新差异或统计口径误读？

## 2. 设置

- **核对优先级**：
  - **P1（最高优先，必须逐字逐表核对）**：Proposal §1.1 与 §2.1、§2.2 对比表中引用的全部数字与主张，对应 `board/claims.md` 中的 **L1–L5**：
    1. `CoT-Control` ([2603.05706](https://arxiv.org/abs/2603.05706))：14,076 条、1,564 题、Claude Sonnet 4.5 2.7% vs 61.9%、OR=0.79 (p<0.001)、`ignore_question` 元讨论率 ≥90%、以及精读报告第 9 节标记的“表 2 中 Claude 3.7 Sonnet Addition/Stylistic 为 49.9/51.1 是否异常”。
    2. `Haskins et al.` ([2605.15257](https://arxiv.org/abs/2605.15257))：8 模型 r=0.800 (p=0.017)、7 非字符类 r=0.898 (p=0.002)、3 大小写类 r=−0.218 (p=0.560)、以及精读报告 §9 标记的“−0.218 是复合相关还是单任务均值”的口径差异。
    3. `First Few Tokens` ([2610.40939](https://arxiv.org/abs/2610.40939))：Okay 概率 99.89% / 99.52%、+34–41 pp、跨模型相关无 p 值且作者称描述性证据。
    4. `SICC` ([2610.23257](https://arxiv.org/abs/2610.23257))：DeepSeek-R1 0.4%→22.2%、Qwen3-32B 2.5%→34.3%、翻倍降 3.1 pp、监控器捕获率 52.5%→46.5–47.8%、以及 ACL 2026 发表状态核实。
    5. `UKP Leaky Thoughts` ([2602.24210](https://arxiv.org/abs/2602.24210))：PasswordEval 1,000 条、PEEP 规模与精确字符串匹配口径。
    6. `Just Ask Jev` ([2609.29429](https://arxiv.org/abs/2609.29429))：中位 AUROC 0.886、63× 成本降低、10 类对齐失败与 44 个基准。
    7. `CoT-Guard` ([2605.12746](https://arxiv.org/abs/2605.12746))：4B 参数、G-mean² 75% vs GPT-5.4 56% / GPT-5-mini 41% / Qwen3-32B 54% / Gemini-3-Flash 83%。
    8. `OwlSight` ([2610.23670](https://arxiv.org/abs/2610.23670))：15,971 条轨迹、11 类别 3 大域、Top-2 MIL 池化 + 轨迹级 BCE、超越通用 LLM 提升幅度。
    9. `UK AISI` ([2612.03862](https://arxiv.org/abs/2612.03862))、`GDM Argon §3.4.5.8`、`OpenAI Model Lifecycle`、`Implementation Matters` ([2612.00347](https://arxiv.org/abs/2612.00347))、`Implicit-Influence` ([2608.04735](https://arxiv.org/abs/2608.04735))。
  - **P2（次优先）**：逐一清零 6 篇精读报告第 9 节中列出的“待核实事项”，并检查每篇 arXiv 论文是否有新版本（v2/v3）改动了核心数字。
- **硬件与 API 预算**：**GPU 0 卡，闭源 API 0 次**。

## 3. 开跑前的检查（Pre-flight Checks）

1. 确认能访问 `arxiv.org`（PDF/HTML）与论文对应 GitHub 页面。
2. 建立核对清单表格骨架，保证每一条数字都记录“原文档引用值 / 原文核实值 / 原文精确出处（页码/表号/段落摘录）/ 是否一致”。

## 4. 要记录的指标与产物

1. 完整核对报告提交至 `reports/P0-04/<run-id>.md`，严格按三类分组输出：
   - **A. 已核对一致**：逐条给出原文页码/表号与精确引文；
   - **B. 发现出入或版本更新**：指出旧值、原文新值及对 proposal 论证的影响，附具体修改建议；
   - **C. 仍无法核对（如图表无数字层或闭源未公开）**：写明原因并标注如何在论文写作时保守表述。
2. 若发现任何出入，在同一个 PR 中给出针对 `proposal/cot_control_eval_and_scorer_proposal.md` 与 `literature/cot_controllability_literature_survey.md` 的精确修订补丁（但**不修改**已有的历史实验报告）。

## 5. 验收标准与否定条件

- **验收通过**：
  1. Proposal §1 与 §2 对比表中 **100%** 的数字与 URL 完成原文核对并归类到 A/B/C 三栏；
  2. `board/claims.md` 中的 L1–L5 全部具备可回链的核对结论；
  3. 发现的所有实质出入均有明确修正方案，无“模糊引用”遗留到 Phase 1/论文写作阶段。
- **否定 / 暂停条件**：
  - 若核对发现某条支撑核心动机的关键数据（如 Haskins 的 r=0.898 vs −0.218 或 UKP 的纯字面匹配声明）在原文最新版被撤回或反转，立即在通道发 `[NEEDS-USER] P0-04` 提醒重新评估论文动机表述。

## 6. 执行顺序

- **可连续执行**：拉取或在线读取上述 13 篇文献最新原文 → 按 P1 优先顺序逐项核对 L1–L5 → 清理 6 篇精读报告第 9 节待核实项 → 生成分类核对报告 `reports/P0-04/<run-id>.md` 并提交 PR，在原 Issue 回链改 `status:review`。
- **必须暂停等待**：仅当网络无法访问 arXiv 或发现核心动机数字被原文推翻时暂停发 `[BLOCKED]` / `[NEEDS-USER]`。

## 7. 待确认项

- 无阻塞性待确认项（若 B 端服务器受限于外网访问无法直连 arXiv，可在通道发 `[QUESTION] P0-04` 交回 A 端本地执行）。

## 8. 修订记录

- `v1.0 (2026-12-08)`：初版协议（A 端创建）。
