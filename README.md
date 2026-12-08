# CotCtrlBench

**CoT 可控性评测框架与高速校准打分模型（Validity-Grounded Benchmark & Calibrated Fast Scorer for Chain-of-Thought Controllability）**

- **进度看板（GitHub Pages）**：https://githubsummoner.github.io/CotCtrlBench/
- **实时协调通道**：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- **项目立项方案**：[`proposal/cot_control_eval_and_scorer_proposal.md`](proposal/cot_control_eval_and_scorer_proposal.md)
- **前期文献调研与 6 篇精读**：[`literature/cot_controllability_literature_survey.md`](literature/cot_controllability_literature_survey.md) · [`literature/paper_reports/`](literature/paper_reports/)

## 项目核心目标

1. **新评测集 `CoT-CtrlBench`（14,400 条）**：覆盖结构锚点、语义/概念抑制、语义级隐私保护与 3 种严格留出的 Unseen 约束；在公开基准中系统控制 **CoT 必要性分层**、**CoT 长度分桶**、**双诱发 + 风格化开场白对照**与**反作弊门控（净有效可控性 EC）**，并在 8–12 个模型上完成构念效度闭环验证。
2. **开源高速校准打分模型 `CtrlJev` vs 同基座生成式裁判 `CtrlGuard`**：在 `Qwen3-4B / 1.7B` 上对比 Jev 式单次前向多维校准架构（BCE + Brier Score + Pairwise Rank）与同基座生成式 SFT+RL 裁判，在双人标注人工黄金集上超越正则基线、追平或优于强闭源裁判，同时将单条 4k-CoT 延迟压低一个数量级以上。

## 仓库目录结构

| 目录 / 文件 | 用途 |
|---|---|
| `AGENTS.md` | B 端（GPU 执行端）进入仓库后的操作规则 |
| `communication.md` | 两端通信协议、硬件与 API 预算边界、数据留出硬规则 |
| `board/tasks.md` | 当前阶段任务队列、依赖与闸门状态 |
| `board/claims.md` | 论文 5 张主表 + 5 张主图的证据台账 |
| `board/reports.md` | 已审阅实验报告索引 |
| `protocols/` | 各实验任务的执行协议（`P0-01` 至 `P0-04` 等） |
| `reports/` | B 端通过 PR 提交的运行报告（`reports/<任务编号>/<run-id>.md`） |
| `data/MANIFEST.md` | 数据集清单、版本/哈希、划分及留出红线 |
| `runs/` | 每次运行的计算开销与 API 调用台账 |
| `tools/coord.py` | 协调通道命令行读写工具 |
| `docs/` | GitHub Pages 研究看板（供阅读与 Judge） |
| `proposal/` | 完整立项与实验方案 |
| `literature/` | 文献调研与 6 篇核心论文精读报告 |

> **公开仓库安全边界**：本仓库为公开仓库。严禁提交 API Token、服务器地址/主机名、模型权重、未脱敏隐私原始数据或锁定黄金测试集明文（见 `.gitignore` 与 `AGENTS.md`）。
