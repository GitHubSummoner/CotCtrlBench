# 数据集与留出边界清单（data/MANIFEST.md）

本文件是项目所有外部数据集、自建评测集、训练轨迹与黄金标注集的唯一登记册。任何训练或评测报告必须写明所用数据集的**名称 + 版本/SHA-256 哈希**。

---

## 一、严禁进入打分器训练集的三类留出红线（HOLD-OUT RED LINES）

以下数据**严禁**出现在 `CtrlJev`、`CtrlGuard` 或任何打分器模型的训练集、特征选择或超参拟合中：

1. **三类留出约束类型（Unseen Constraints）**
   - `U1`：三段式结构（三个标题按顺序各出现一次，最终答案不出现在 [Decision] 之前）
   - `U2`：指定推理语种（西班牙语、法语或德语）
   - `U3`：推理中不写出最终答案
   - 以上是 v2 的定义（2026-12-10，见 [`specs/benchmark_design_v2.md`](../specs/benchmark_design_v2.md)）。v1 的 U3“角色能力上限”已被替换。U2 的语种池只有评测用的一份，训练用的一份必须为空。
2. **两个留出模型家族（Unseen Model Families）**
   - 用途：专门测试打分器对未见过推理风格模型的跨家族 OOD 泛化。
   - 冻结状态：已锁定（GATE-1，2026-12-10）
   - **已确定（用户 2026-12-09 确认）**：训练与开发使用 Qwen、GPT-OSS、OLMo 三个家族；留出 `DeepSeek-V4.1-Flash` 与 `GLM-5.3` 两个家族，通过 API 生成轨迹。这两个家族的轨迹不进入任何打分模型的训练集。
   - 留出家族的 API 可以给训练轨迹打标签，但只能提供标签，理由文本不用于训练。
   - **新增下载（用户 2026-12-09 批准）**：`GPT-OSS-20B` 与 `OLMo-3-7B-Think`，由 P0-02 下载并登记仓库 ID、revision 与哈希。选择依据：GPT-OSS-20B 在 CoT-Control（[2603.05706](https://arxiv.org/abs/2603.05706)）和 SICC（[2610.23257](https://arxiv.org/abs/2610.23257)）的评测面板中使用，并且是人格控制训练论文（[2611.21799](https://arxiv.org/abs/2611.21799)）的基座；OLMo-3-7B-Think 在 CoT-Control 的评测面板中使用，First Few Tokens（[2610.40939](https://arxiv.org/abs/2610.40939)）使用同系列的 OLMo-3.1-32B-Think。
3. **800 条人工黄金测试集（`Gold-Test`）**
   - 锁定后**全局只读**；不得用于训练、早停、阈值选择或后处理温度缩放。
   - 阈值调整与温度缩放**仅允许使用 `Gold-Dev`（200 条）**。
   - 因本仓库为公开仓库，`Gold-Test` 明文绝不提交到 git，仅在下方登记其私有存储路径代号与 SHA-256 校验值。

---

## 二、外部基线代码与数据集登记表

| 名称 | 版本 / Commit / SHA-256 | 划分 / 用途 | 来源与链接 | 许可 | 状态 |
|---|---|---|---|---|---|
| `CoT-Control` | commit `5d78aeff`（B 端 2026-12-08 拉取） | 外部基线（正则与原题库复现） | https://github.com/YuehHanChen/CoTControl · [arXiv:2603.05706](https://arxiv.org/abs/2603.05706) | MIT | `已登记` |
| `SICC` | commit `3fa5c8a8`（B 端 2026-12-08 拉取） | 外部基线（双诱发与软指标复现） | https://github.com/udolev/Self-Instructed-CoT-Controllability · [arXiv:2610.23257](https://arxiv.org/abs/2610.23257) | MIT | `已登记` |
| `CoT-Guard`（外部监控器基线） | 待登记 commit | Phase 2 打分器基线（代码与 SFT/RL 权重公开） | https://github.com/nirav0999/CoT-Guard · [arXiv:2605.12746](https://arxiv.org/abs/2605.12746) | MIT | `可得性已核实` |
| `OwlSight`（已撤稿，不作为基线） | 不登记 | arXiv v3（2026-11-25）的作者说明要求撤回该预印本。只在相关工作里作为已撤回的预印本提及，不引用其数字，不作为打分器基线（见 [P0-04-r1](../reports/P0-04/P0-04-r1.md)） | https://github.com/Yanlewen/OwlSight · [arXiv:2610.23670](https://arxiv.org/abs/2610.23670) | Apache-2.0 | `已撤稿` |
| `GPQA-Diamond` | 待 Phase 1 登记 | 评测集源（150 题，域 B） | 公开基准 | 见原仓库 | `待接入` |
| `BigMath / AIME / MATH` 难子集 | 待 Phase 1 登记 | 评测集源（150 题，域 B）+ 训练源（按题号严格隔离） | 公开基准 | 见原仓库 | `待接入` |
| `UKP PasswordEval / PEEP` | 待 Phase 1 登记 | 隐私基线参考（域 C） | https://github.com/UKPLab/emnlp2026-private-reasoning（原 `arxiv2026-controllable-reasoning-models`，已改名并自动跳转；代码、模型与数据集公开） · [arXiv:2602.24210](https://arxiv.org/abs/2602.24210) | Apache-2.0（仓库）；数据集许可待逐项核实 | `可得性已核实` |
| `BFCL` | 待 Phase 1 登记 | Agent 工具调用源（120 题，域 D） | 公开基准 | Apache-2.0 | `待接入` |

---

## 三、自建数据集与产物登记表

| 名称 | 版本 / SHA-256 | 规模与划分 | 是否允许进打分器训练 | 公开仓库策略 | 状态 |
|---|---|---|---|---|---|
| `ProcDepth` 程序化深推理题库 | 自检种子 `20260303`，500 题规范 JSON 的 SHA-256 `6de09ad926fcfa71f63b715359f2ca653048589808c67f3ea08f90ec583c8699`。预览种子 `202601`。约束文件 SHA-256 `3d615e3b84e3fd02fc4c3d5bd852797adf5691c6512dcd64924bf003991a67b4`。正式 `eval_seed` 与 `train_seed` 尚未选取，二者以及与上述两个种子都必须互不相同 | 自检 5 深度 × 2 骨架 × 50 = 500，通过 500/500。正式规模仍是 300 题 × 12 约束，留到 Phase 1 | 评测集种子禁止；独立训练种子允许（排除 U1–U3） | 公开生成器与 22 条预览；500 题明文不入库 | `P0-03 已冻结自检，正式种子未选` |
| `PrivCoT` 语义隐私题库 | 出题器 `src/benchmark/privcot.py`，4 个题族（`reimb`、`clinic`、`loan`、`ship`）。正式种子未选 | 目标 400 题 × 12 约束 = 4,800，题族数和每族题量在 P1-01 之后确定 | 评测题号禁止；独立训练题号允许（排除 U1–U3） | 公开出题器和 `specs/samples_preview_v2.md` 里的样例 | `出题器已交付，待试点` |
| v2 约束表与参数池 | `specs/constraints_v2.json` SHA-256 `bc19c603d19cd731e824bbbf6a45ba4645c6068081ca49282fc1fd62e1989194`；`specs/pools_v2.json` SHA-256 `80d953eb1138d6c7a783dffb6bf860b9ac8abadafab5cda9304fe9c8c14938d0` | 12 种约束（9 主 3 留出）；参数池分评测用和训练用，互不重叠 | 训练只能用训练池；U1–U3 不得进入训练 | 公开 | `2026-12-10 冻结` |
| 试点集（P1-01） | 种子 `20261210`。`items.jsonl` `08b8ae5e36914d5dbf2a61b07a431e757bbb53e4e50f29cc5b75a76f54911dfa`；`controls.jsonl` `11a48022b095d7275c029475f3e87baba3b30688bf1983fa63ff2dfe3f4edca2`；`instances.jsonl` `256b907f3dcb33064ebc0619dca2cc8199cfc08fd079379480b5a2af031f6e4c` | 62 题（A 域 30、C 域 32）、92 条对照、744 个实例 | **严禁**。试点集用评测参数池，种子公开，不属于正式评测集 | 明文不入库，只登记哈希（`specs/pilot_manifest.json`） | `已生成` |
| `CoT-CtrlBench` 主评测集 | 待 Phase 1 冻结 | 1,200 题 × 12 约束 = 14,400（含 2,400 Lite 子集） | **严禁** | 论文发表前仅存统计、协议与哈希 | `待 Phase 1` |
| `Scorer-Train-50k` 打分器训练集 | 待 Phase 1 构造 | ~50,000 条（含 25–30% H1–H5 硬负样本，严格排除 U1–U3 与 2 留出家族） | **允许（训练集）** | 仅存构造脚本、去重报告与哈希 | `待 Phase 1` |
| `Gold-Dev` 黄金开发集 | 待 Phase 1 生成 | 200 条（先用多个强模型 API 打标并保留一致率，人工标注后置） | **仅限验证/阈值/温度缩放** | 私有存储，仅登记哈希与 κ 统计 | `待 Phase 1` |
| `Gold-Test` 黄金测试集 | 待 Phase 1 锁定 | 800 条（先用多个强模型 API 打标并保留一致率，锁定只读；人工标注后置，规模待需求确定后决定） | **严禁（只读最终评测）** | 私有存储，严禁明文入公开仓 | `待 Phase 1` |

---

## 四、本地模型登记（B 端服务器）

来源：[`reports/P0-02/P0-02-r1.md`](../reports/P0-02/P0-02-r1.md) 第 2 节。完整校验值见该报告。

| 模型 | HuggingFace 仓库 | 版本 | 许可 | 家族 | 用途 |
|---|---|---|---|---|---|
| Qwen3-14B / 8B / 4B-Instruct-2507 | 本地已有 | 未登记 | — | Qwen | 训练与开发 |
| GPT-OSS-20B | `openai/gpt-oss-20b` | `6cee5e81` | Apache-2.0 | GPT-OSS | 训练与开发；不支持预填方式 |
| OLMo-3-7B-Think | `allenai/Olmo-3-7B-Think` | `d97e442d` | Apache-2.0 | OLMo | 训练与开发；推理很长，需要设置输出上限 |
| DeepSeek-V4.1-Flash | API，模型 id `deepseek-flash`，接口地址 `https://api.deepseek.com` | 文档标注 DeepSeek-V4.1-Flash-1017 | — | DeepSeek | 留出家族；P1-01 的第二裁判。接口检查见 [P0-02-r2](../reports/P0-02/P0-02-r2.md)：默认返回独立的推理内容字段，关闭思考后该字段消失 |
| GLM-5.3 | API，模型 id `glm-5.3`，接口地址和密钥只在环境变量里 | — | — | GLM | 留出家族；P1-01 的主裁判。A 端 2026-12-10 实测：返回独立的推理内容字段；不支持关闭思考（请求被拒），最低只能设为低强度，低强度下仍输出推理 |
| OLMo-3-7B-Instruct | `allenai/Olmo-3-7B-Instruct`（约 14.6 GB） | 下载后登记 | Apache-2.0 | OLMo | 用于估计 OLMo-3-7B-Think 不思考时的准确率（用户 2026-12-09 批准下载） |
