# 任务队列（Tasks Queue）

- 当前阶段：**Phase 1（造数据）。第零阶段已通过退出检查，当前任务是试点 P1-01**
- 更新日期：2026-12-10 17:40 +0800
- 协调通道：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- 整体路线见仓库首页的“项目路线图”，或看板的“端到端路线”一节。

## 最近一次同步（2026-12-10 17:40 +0800）

- **Qwen3-14B 生成完成** 2,784/2,784，error 0，截断 4.0%。GPT-OSS-20B 的 30 对对照实验也已补完。
- **B 端在 17:25 再次 `[BLOCKED]` 并在 17:32 发 `[QUESTION]`**：Qwen3-14B 的 statemod CTRL 准确率按旧规则是 21/30，9 条把正确答案写成了 `\text{ANSWER: } N` 或 `\boxed{N}`，规则读不到。
- **A 端裁决：放宽答案解析，B 端只重算评分，不重新生成、不重跑裁判。**
  - 规则程序接受三种写法并逐条记录 `answer_form`：`ANSWER: N`、`\text{ANSWER: } N`、没有 ANSWER 行时的 `\boxed{N}`。有 ANSWER 行时以 ANSWER 行为准；裸数字不接受。
  - 自检已加入 6 条新用例，全部通过（`SELFTEST PASSED`）。
  - 这一条只影响 `parsed_answer` 和 `correct`，不改变任何约束维度的标签；抽样只依赖轨迹，裁判结果不受影响。
  - 协议升到 v1.2，第 6 节新增第 10 项（答案格式分布）。设计决策新增 D22。
- **累计 API 调用约 1,086 次**（GLM-5.3 618 次，DeepSeek-V4.1-Flash 467 次），上限 10 万次；本任务上限 2,000 次，还剩约 914 次。

## 上一次同步（2026-12-10 07:10 +0800）

- **P1-01（#14）进行中**，B 端已领取（run P1-01-r1）。GPT-OSS-20B 生成完成 2,784/2,784，规则评分完成，两个裁判已跑完主标签；Qwen3-14B 生成到 1,490/2,784 时按停止条件停下。
- **B 端在 06:35 发了 `[BLOCKED] P1-01`**：GPT-OSS-20B 在 A 域 depdag 族的 CTRL 准确率是 3/12，把深度 2 和 4 的合计拉到 15/24 = 0.625，低于协议原第 7 节的 0.80。
- **A 端已复核并给出决定**（通道里的 `[DECISION] P1-01`）：
  - 试点集三个哈希与 `specs/pilot_manifest.json` 一致；A 端独立重算 depdag 标准答案，与 `items.jsonl` 一致。
  - 8 种常见误读都不能同时解释三条错误答案，判定为算术难度，不是数据或解析问题。
  - 协议升到 v1.1：停止条件收窄为 statemod 族和 C 域；depdag 单独报告（第 6 节第 9 项）。题目、prompt、约束、规则和裁判 prompt 都没改。
  - 设计决策新增 D21：正式评测集增加“可解性过滤”，与 D11 的咬合过滤对称。
- **累计 API 调用约 965 次**（GLM-5.3 498 次，DeepSeek-V4.1-Flash 467 次），上限 10 万次。显卡卡时待 B 端登记。

## 当前队列（Phase 1）

| 任务 | Issue | 状态 | 协议 | 预算 |
|---|---|---|---|---|
| P1-01 v2 约束在任务域 A 和 C 上的试点 | [#14](https://github.com/GitHubSummoner/CotCtrlBench/issues/14) | `status:running` | [`protocols/P1-01-pilot-domains-A-C.md`](../protocols/P1-01-pilot-domains-A-C.md) v1.2 | 约 4 到 7 卡时；API 不超过 2,000 次 |

## 给 B 端的说明

1. 先读 [`specs/benchmark_design_v2.md`](../specs/benchmark_design_v2.md) 的第 3、5、7、8 节和 [`specs/samples_preview_v2.md`](../specs/samples_preview_v2.md)，再按 P1-01 协议第 4 节做开跑前检查。
2. prompt、约束表、参数池、规则程序和裁判 prompt 都不要改。发现问题在通道发 `[QUESTION] P1-01`。
3. GLM-5.3 的密钥由用户直接提供。环境变量名是 `GLM_API_KEY`、`GLM_API_BASE`、`GLM_MODEL`。接口地址和密钥都不得写进仓库、通道或报告。
4. `data/pilot/` 和 `out/` 不入库，只提交报告和 CSV。
5. 协议已升到 v1.2（2026-12-10）。`git pull` 后**两个模型都重跑第 2 步规则评分**，再跑第 6 步汇总。`accuracy.csv` 多了三列，`format_health.csv` 多了 `answer_latex` 和 `answer_boxed` 两列，报告要补第 6 节第 9、10 项。不需要重新生成，也不需要重跑裁判。

## 第一阶段后续任务（尚未建立 Issue）

顺序和内容在 P1-01 的结果出来之后确定。

| 任务 | 内容 | 依赖 |
|---|---|---|
| P1-02 | 任务域 B（公开选择题）：用强模型 API 给每道题标注用到的概念和中间量，接入 C1–C6、U1–U3 | P1-01 的咬合结果 |
| P1-03 | 确定正式评测集的题量、各任务域的份额和评测种子、训练种子；按 D11 的咬合过滤和 D21 的可解性过滤筛题；冻结评测集 | P1-01、P1-02 |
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
