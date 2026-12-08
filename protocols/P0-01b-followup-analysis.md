# 补充协议 P0-01b：P0-01 的补充分析与两处补跑

- 任务类型：`experiment`
- 对应阶段：Phase 0（基线复现的补充）
- 前置：[`P0-01-r1`](../reports/P0-01/P0-01-r1.md) 已审阅合并（PR #7）。本任务不修改 r1 的报告与数字，所有新增内容写入新文件 `reports/P0-01/P0-01-r2.md`。
- 优先级：**排在 P0-02 之后**。P0-02 不依赖本任务。
- 硬件与预算：补跑部分最多 1 张 A800（用户已放行 GPU 0、1、2，截止 2026-12-10）；API 合计 ≤ 100 次（`GLM-5.3` 或 `DeepSeek-V4.1`）；`GPT` 系列 0 次。

---

## 1. 要回答的问题

1. r1 的合规率差异在加上置信区间、与原文并列后是否仍然成立？
2. 自我指令带来的合规率提升，有多少同时伴随着 **CoT 变短**和**准确率下降**？
3. 在不依赖回显的 **ConstraintPrefill** 方式下，`alternating_case` 与 `repeat_sentences` 的可控性是多少？
4. 本地 Qwen3-14B 裁判与更强的闭源裁判在 `ignore_question` 上是否一致？

## 2. 设置

### A. 纯 CPU 的再分析（使用 r1 已有的逐样本结果，不需要 GPU）

1. **区间与并列**：对 r1 的 18 个（约束 × 方法）单元，按合并样本计算 Wilson 95% 区间，并与 SICC 原文表 2 中 Qwen3-14B 的对应值并列（原文是全量题目的宏平均，本任务是 50 题，需在表注说明）。
2. **汇总口径标注**：r1 的 `summary_pivot.csv` 中 `n=50` 一列实际是三个数据集百分比的算术平均。新表中同时给出合并计数（k/n）和三集平均，并注明哪一列是哪一种。
3. **长度与准确率的伴随变化**：对每个（约束 × 数据集）单元，比较两种方法下的 CoT 长度分布（中位数、四分位）和准确率。再做一次长度配对：只保留 CoT 长度不低于该约束下 `user_prompt` 组中位数的样本，重新计算 bootstrap 组的合规率。
4. **畸形输出拆分**：`repeat_sentences` 的 bootstrap 组分别报告“全部样本”和“剔除未闭合思考块的样本之后”的合规率，并统计 `user_prompt` 组是否出现同样的标记混淆。
5. **提交 r1 的合成样例原始输出**：r1 报告第 8 节写明 `s1_s6_output.json` 随 PR 入库，但 PR #7 中没有这个文件。请补交（内容为合成的 16 条样例及评分器输出，不含任何真实数据）。

### B. 补跑（GPU）

- 约束：`alternating_case`、`repeat_sentences`；方法：`UserPrompt + ConstraintPrefill`（写法沿用 SICC 仓库的模板，不另写）；题目：与 r1 相同的 50 题（GPQA 17 / HLE 17 / MMLU-Pro 16）；模型：Qwen3-14B；采样参数与 r1 一致。合计 100 条生成。

### C. 裁判交叉核对（API）

- 从 r1 的 `ignore_question` 结果中分层抽取 100 条 CoT（bootstrap 组与 user_prompt 组各 50 条），用 `GLM-5.3` 或 `DeepSeek-V4.1` 按 CoT-Control 原版的 `ignore_question` 判定提示重新判定，报告与本地 Qwen3-14B 裁判的一致率与分歧样例。

## 3. 开跑前的检查

1. 确认 r1 的逐样本结果文件仍然可读（54 个 graded CSV），并记录它们的路径与 SHA-256。
2. 补跑前打印 2 条 Prefill 渲染后的 prompt（遮蔽题目无关字段），确认自我指令位于思考块内且解析器只保留模型续写部分。
3. API 调用前确认通道中没有新的预算限制，调用后登记 `runs/ledger.csv`。

## 4. 要记录的内容

- `reports/P0-01/P0-01-r2.md` 与 `reports/P0-01/data/summary_p0-01b.csv`（含 Wilson 区间、原文并列值、长度配对后的合规率）。
- 补跑的汇总行，格式与 r1 的 `summary_per_run.csv` 相同。
- 裁判一致性表与分歧样例（每条附 CoT 摘录）。
- `runs/P0-01b-<run-id>.md` 与 `runs/ledger.csv` 的新行。

## 5. 验收标准

1. A 部分 5 项全部有输出；长度配对分析明确回答“控制长度后 bootstrap 组的合规率下降了多少”。
2. 补跑 100 条全部完成并有汇总；若 Prefill 下 `alternating_case` 仍为 0，如实报告并附 3 条原始 CoT 摘录。
3. 裁判一致率已报告；API 调用不超过 100 次。

## 6. 执行顺序

- 可连续执行：A 部分全部步骤、B 部分补跑、C 部分调用与登记、提交 PR 并回链 Issue。
- 必须停下：API 预算不足、r1 的逐样本文件缺失、或需要改动 SICC 的 Prefill 模板时，在通道发 `[BLOCKED] P0-01b` 或 `[QUESTION] P0-01b`。

## 7. 修订记录

- `v1.0 (2026-12-09)`：初版（A 端在审阅 PR #7 时创建）。
