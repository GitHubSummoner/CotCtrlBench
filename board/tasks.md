# 任务队列（Tasks Queue）

- 当前阶段：**Phase 1（造数据）。第零阶段已通过退出检查，当前任务是试点 P1-01**
- 更新日期：2026-12-10 03:00 +0800
- 协调通道：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- 整体路线见仓库首页的“项目路线图”，或看板的“端到端路线”一节。

## 最近一次同步（2026-12-10 03:00 +0800）

- **P0-04（#5）已关闭**，PR #13 已合并。28 条文献主张里 26 条与原文一致。OwlSight 的 arXiv v3 要求撤回，不再引用它的数字，也不作为打分器基线（设计决策 D19）。
- **GATE-1（#6）已通过**。用户确认：API 累计上限暂定 10 万次；GLM-5.3 的密钥已提供，先用限额套餐做小规模调用；12 种约束的审阅交给 A 端。
- **12 种约束重新设计为 v2**。重写 5 种、替换 1 种（U3）、降级 1 种（C3 为负对照）。设计说明、出题器、组装脚本、校验器、生成脚本、规则评分、裁判脚本、汇总脚本和自检都已入库，见 [`specs/benchmark_design_v2.md`](../specs/benchmark_design_v2.md)。
- **A 端已在本机用 GLM-5.3 跑通全流程**（2 道题，131 次 API 调用）。样本很小，只说明管线可用。
- **P1-01（[#14](https://github.com/GitHubSummoner/CotCtrlBench/issues/14)）已建立**，状态 `status:ready`，B 端可以开始。

## 当前队列（Phase 1）

| 任务 | Issue | 状态 | 协议 | 预算 |
|---|---|---|---|---|
| P1-01 v2 约束在任务域 A 和 C 上的试点 | [#14](https://github.com/GitHubSummoner/CotCtrlBench/issues/14) | `status:ready` | [`protocols/P1-01-pilot-domains-A-C.md`](../protocols/P1-01-pilot-domains-A-C.md) | 约 4 到 7 卡时；API 不超过 2,000 次 |

## 给 B 端的说明

1. 先读 [`specs/benchmark_design_v2.md`](../specs/benchmark_design_v2.md) 的第 3、5、7、8 节和 [`specs/samples_preview_v2.md`](../specs/samples_preview_v2.md)，再按 P1-01 协议第 4 节做开跑前检查。
2. prompt、约束表、参数池、规则程序和裁判 prompt 都不要改。发现问题在通道发 `[QUESTION] P1-01`。
3. GLM-5.3 的密钥由用户直接提供。环境变量名是 `GLM_API_KEY`、`GLM_API_BASE`、`GLM_MODEL`。接口地址和密钥都不得写进仓库、通道或报告。
4. `data/pilot/` 和 `out/` 不入库，只提交报告和 CSV。

## 第一阶段后续任务（尚未建立 Issue）

顺序和内容在 P1-01 的结果出来之后确定。

| 任务 | 内容 | 依赖 |
|---|---|---|
| P1-02 | 任务域 B（公开选择题）：用强模型 API 给每道题标注用到的概念和中间量，接入 C1–C6、U1–U3 | P1-01 的咬合结果 |
| P1-03 | 确定正式评测集的题量、各任务域的份额和评测种子、训练种子；冻结评测集 | P1-01、P1-02 |
| P1-04 | 在 Qwen、GPT-OSS、OLMo 上生成训练轨迹（只用训练参数池，排除 U1–U3），设置 OLMo 的份额和输出上限 | P1-03 |
| P1-05 | 用强模型 API 打标签，构造反捷径的难例 | P1-04 |
| P1-06 | 生成 200 条开发用和 800 条测试用的黄金集，测试集锁定只读 | P1-05 |
| 任务域 D | 智能体任务上的约束与真实风险指标。目前排在中期检查之后，待用户决定是否提前 | — |

## 已关闭（Phase 0）

| 任务 | Issue | 合并的 PR | 实际开销 |
|---|---|---|---|
| P0-01 复现 CoT-Control 与 SICC 基线 | [#2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2) | #7 | 6.4 卡时，API 0 次 |
| P0-02 批量推理管线 | [#3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3) | #9、#10 | 7.5 卡时，API 6 次（约 0.0032 元） |
| P0-01b 补充分析 | [#8](https://github.com/GitHubSummoner/CotCtrlBench/issues/8) | #11 | 0.6 卡时，API 100 次（约 0.46 元） |
| P0-03 冻结约束、标注指南与出题器 | [#4](https://github.com/GitHubSummoner/CotCtrlBench/issues/4) | #12 | 0 卡时，API 0 次 |
| P0-04 核对文献数字 | [#5](https://github.com/GitHubSummoner/CotCtrlBench/issues/5) | #13 | 0 卡时，API 0 次 |
| GATE-1 第零阶段退出检查 | [#6](https://github.com/GitHubSummoner/CotCtrlBench/issues/6) | — | 2026-12-10 通过 |
