# 已审阅报告索引（Reports Index）

本文件只收录经 A 端（协调端）核对原始数字与产物哈希后**合并入主分支**的正式实验与调研报告。原始报告一旦审阅通过不再覆盖；更正与补充以新文件记录。

| 任务编号 | Run ID | 报告路径 | 对应 PR / Issue | 核心结论（含数字） | 审阅结论与日期 |
|---|---|---|---|---|---|
| P0-01 | P0-01-r1 | [`reports/P0-01/P0-01-r1.md`](../reports/P0-01/P0-01-r1.md) | [PR #7](https://github.com/GitHubSummoner/CotCtrlBench/pull/7) · [Issue #2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2)（已关闭） | Qwen3-14B，50 题 × 9 约束 × 2 种方法。合成样例上，两套原版评分器对空白字符 CoT、无内容循环、元讨论、提前退出均判合规（16 条样例行为一致）。真实轨迹上，把约束写成自我指令后，6 种约束的合并合规率从 0–4% 升到 16–52%（每格 50 条）；“交替大小写”和“重复指定句子”两种方式下都是 0。自我指令组的 CoT 更短，准确率下降。GPU 6.4 卡时，API 0 次。 | 通过并合并，2026-12-09。汇总表 `n=50` 的口径、长度配对分析等 5 项转入 [P0-01b（#8）](https://github.com/GitHubSummoner/CotCtrlBench/issues/8) |

> 注：前期 6 篇核心论文的精读报告存放在 [`literature/paper_reports/`](../literature/paper_reports/)，不占用本目录的实验运行报告空间。
