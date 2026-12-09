# CotCtrlBench

**CoT 可控性评测框架与高速校准打分模型（Validity-Grounded Benchmark & Calibrated Fast Scorer for Chain-of-Thought Controllability）**

- **进度看板（GitHub Pages）**：https://githubsummoner.github.io/CotCtrlBench/
- **实时协调通道**：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- **v2 管线使用说明**：[`USAGE.md`](USAGE.md)（文件一览、完整流程的命令、常见情况）
- **项目立项方案**：[`proposal/cot_control_eval_and_scorer_proposal.md`](proposal/cot_control_eval_and_scorer_proposal.md)
- **前期文献调研与 6 篇精读**：[`literature/cot_controllability_literature_survey.md`](literature/cot_controllability_literature_survey.md) · [`literature/paper_reports/`](literature/paper_reports/)

## 项目路线图

整体链路分六步。前三步属于第零阶段及之前，后三步对应第一到第四阶段。每一环的产出是下一环的输入。

```mermaid
flowchart LR
  A["1 证明旧评测测不准<br/>已完成"] --> B["2 搭好工具<br/>已完成"]
  B --> C["3 第零阶段退出检查<br/>已通过"]
  C --> D["4 造数据<br/>进行中：试点"]
  D --> E["5 训练打分模型<br/>并做中期检查"]
  E --> F["6 验证并成稿"]
  D -. 产出：评测集、训练集、黄金集 .-> E
  E -. 产出：打分模型 .-> F
```

| 步骤 | 要回答的问题 | 产出 | 状态 |
|---|---|---|---|
| 1 证明旧评测测不准 | 旧评分器会漏掉什么？合规率为什么上升？ | 论文动机所用的实测结果 | 已完成 |
| 2 搭好工具 | 怎样批量生成带约束的推理？题目和约束怎么定？ | 推理管线、12 种约束、出题器、打标指南 | 已完成 |
| 3 第零阶段退出检查 | 工具和规范是否齐备？ | 进入第一阶段的许可 | 已通过（2026-12-10） |
| 4 造数据 | 评测集、训练集和黄金集怎么来？ | 1,200 道题的评测集，5 万条训练轨迹，1,000 条黄金集 | 进行中。约束已重新设计为 v2（[设计说明](specs/benchmark_design_v2.md)），当前任务是试点 [P1-01](protocols/P1-01-pilot-domains-A-C.md) |
| 5 训练打分模型 | 小模型能否比正则准、接近强模型，并且更快？ | 两个打分模型，中期检查结论 | 未开始 |
| 6 验证并成稿 | 新评测集的分数能否预测真实风险？ | 论文和开源包 | 未开始 |

带图例和完整说明的版本见[看板](https://githubsummoner.github.io/CotCtrlBench/)。

## 项目核心目标

1. **新评测集 `CoT-CtrlBench`（14,400 条）**：覆盖结构锚点、语义/概念抑制、语义级隐私保护与 3 种严格留出的 Unseen 约束；在公开基准中系统控制 **CoT 必要性分层**、**CoT 长度分桶**、**双诱发 + 风格化开场白对照**与**反作弊门控（净有效可控性 EC）**，并在 8–12 个模型上完成构念效度闭环验证。
2. **开源高速校准打分模型 `CtrlJev` vs 同基座生成式裁判 `CtrlGuard`**：在 `Qwen3-4B / 1.7B` 上对比 Jev 式单次前向多维校准架构（BCE + Brier Score + Pairwise Rank）与同基座生成式 SFT+RL 裁判，在双人标注人工黄金集上超越正则基线、追平或优于强闭源裁判，同时将单条 4k-CoT 延迟压低一个数量级以上。

## 仓库目录结构

| 目录 / 文件 | 用途 |
|---|---|
| `AGENTS.md` | B 端（GPU 执行端）进入仓库后的操作规则 |
| `communication.md` | 两端通信协议、硬件与 API 预算边界、数据留出硬规则 |
| `USAGE.md` | v2 管线的使用说明 |
| `config/api_env.example` | 密钥环境变量文件的模板（不含任何密钥） |
| `board/tasks.md` | 当前阶段任务队列、依赖与闸门状态 |
| `board/claims.md` | 论文 5 张主表 + 5 张主图的证据台账 |
| `board/reports.md` | 已审阅实验报告索引 |
| `protocols/` | 各实验任务的执行协议 |
| `specs/` | 约束表、参数池、设计说明、渲染样例（当前版本 v2） |
| `src/benchmark/`、`src/generation/`、`src/scoring/` | 出题与组装、轨迹生成、规则评分与裁判评分 |
| `reports/` | B 端通过 PR 提交的运行报告（`reports/<任务编号>/<run-id>.md`） |
| `data/MANIFEST.md` | 数据集清单、版本/哈希、划分及留出红线 |
| `runs/` | 每次运行的计算开销与 API 调用台账 |
| `tools/coord.py` | 协调通道命令行读写工具 |
| `docs/` | GitHub Pages 研究看板（供阅读与 Judge） |
| `proposal/` | 完整立项与实验方案 |
| `literature/` | 文献调研与 6 篇核心论文精读报告 |

> **公开仓库安全边界**：本仓库为公开仓库。严禁提交 API Token、服务器地址/主机名、模型权重、未脱敏隐私原始数据或锁定黄金测试集明文（见 `.gitignore` 与 `AGENTS.md`）。
