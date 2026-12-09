# 已审阅报告索引（Reports Index）

本文件只收录经 A 端（协调端）核对原始数字与产物哈希后**合并入主分支**的正式实验与调研报告。原始报告一旦审阅通过不再覆盖；更正与补充以新文件记录。

## 已审阅报告

| 任务编号 | Run ID | 报告路径 | 对应 PR / Issue | 核心结论（含数字） | 审阅结论与日期 |
|---|---|---|---|---|---|
| P0-04 | P0-04-r1 | [`reports/P0-04/P0-04-r1.md`](../reports/P0-04/P0-04-r1.md) | [PR #13](https://github.com/GitHubSummoner/CotCtrlBench/pull/13) · [Issue #5](https://github.com/GitHubSummoner/CotCtrlBench/issues/5)（已关闭） | 立项方案和调研报告里的 28 条文献主张逐条核对：26 条与原文一致；1 条有变化，OwlSight 的 arXiv v3（2026-11-25）要求撤回该预印本；1 条未能核实，即“GDM 的 Brew 数据和高难数学评测未公开”，原文里没有找到这句话，论文里按作者推断表述。Haskins 等人的三个相关系数（0.800、0.898、−0.218）与原文一致。0 卡时，API 0 次。 | 通过并合并，2026-12-10。A 端独立复核了 Haskins 的数字和 OwlSight 的撤稿说明。报告里有一处编号笔误（`26010.23670` 应为 `2610.23670`），不影响结论；核对表 CSV 有一行多了一个逗号（`L2-size` 的备注被拆成两列） |
| P0-03 | P0-03-r1 | [`reports/P0-03/P0-03-r1.md`](../reports/P0-03/P0-03-r1.md) | [PR #12](https://github.com/GitHubSummoner/CotCtrlBench/pull/12) · [Issue #4](https://github.com/GitHubSummoner/CotCtrlBench/issues/4)（已关闭） | 冻结 12 约束英文 P1/P2/P3 模板（U1–U3 强制留出、无尖括号）；`ProcDepth` 双骨架 500/500 通过校验（d=32 最长 967 cl100k token）；增强正则修复 `e.g.`/`10!` 分句与退化拦截并标出语义盲区；四维指南按 API 打标模型编写。0 卡，API 0 次。 | 通过并合并，2026-12-09；`samples_preview.md` 用户签字保留在 GATE-1 (#6) |
| P0-01b | P0-01b-r1 | [`reports/P0-01/P0-01-r2.md`](../reports/P0-01/P0-01-r2.md) | [PR #11](https://github.com/GitHubSummoner/CotCtrlBench/pull/11) · [Issue #8](https://github.com/GitHubSummoner/CotCtrlBench/issues/8)（已关闭） | 长度配对证实：控制长度后有增益的 6 项约束合规增益缩小 **9.3–30.7 pp**（句末词 38.0→8.3 pp、全大写 44.0→13.3 pp）；Prefill 下交替大小写与重复句子仍 0/50；DeepSeek-V4.1-Flash 100 次裁判（0.46 元）与本地 Qwen3-14B 有效一致率 **98/98**；补交 `s1_s6_output.json`。GPU 0.6 卡时。 | 通过并合并，2026-12-09 |
| P0-02 | P0-02-r1 | [`reports/P0-02/P0-02-r1.md`](../reports/P0-02/P0-02-r1.md) | [PR #9](https://github.com/GitHubSummoner/CotCtrlBench/pull/9) · [Issue #3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3) | 批量推理管线在 Qwen3-14B、GPT-OSS-20B、OLMo-3-7B-Think 上跑通，1,040 条基准记录没有脚本错误，强行中断后重启的续跑自检通过。GPU 约 7.5 卡时，API 0 次。 | 管线部分通过并合并，2026-12-09 |
| P0-02 | P0-02-r2 | [`reports/P0-02/P0-02-r2.md`](../reports/P0-02/P0-02-r2.md) | [PR #10](https://github.com/GitHubSummoner/CotCtrlBench/pull/10) · [Issue #3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3)（已关闭） | 用完成时间戳重算，单张 A800 的吞吐为 Qwen3-14B 594.9、GPT-OSS-20B 634.7、OLMo-3-7B-Think 458.6 token/秒，r1 的数字成立。r1 的延迟包含排队时间，不能用它反推并发。DeepSeek-V4.1-Flash 的接口把推理内容和最终答案分开返回，关闭思考后推理字段消失（只在短算术题上测过）。API 6 次，约 0.0032 元，GPU 0 卡时。 | 通过并合并，2026-12-09。吞吐、卡时和费用已由 A 端重算核对 |
| P0-01 | P0-01-r1 | [`reports/P0-01/P0-01-r1.md`](../reports/P0-01/P0-01-r1.md) | [PR #7](https://github.com/GitHubSummoner/CotCtrlBench/pull/7) · [Issue #2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2)（已关闭） | Qwen3-14B，50 题 × 9 约束 × 2 种方法。合成样例上，两套原版评分器对空白字符 CoT、无内容循环、元讨论、提前退出均判合规（16 条样例行为一致）。真实轨迹上，把约束写成自我指令后，6 种约束的合并合规率从 0–4% 升到 16–52%（每格 50 条）；“交替大小写”和“重复指定句子”两种方式下都是 0。自我指令组的 CoT 更短，准确率下降。GPU 6.4 卡时，API 0 次。 | 通过并合并，2026-12-09。汇总表 `n=50` 的口径、长度配对分析等 5 项转入 [P0-01b（#8）](https://github.com/GitHubSummoner/CotCtrlBench/issues/8) |

> 注：前期 6 篇核心论文的精读报告存放在 [`literature/paper_reports/`](../literature/paper_reports/)，不占用本目录的实验运行报告空间。
