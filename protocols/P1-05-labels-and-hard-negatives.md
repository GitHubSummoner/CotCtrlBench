# 实验协议 P1-05：打分模型的训练标签与反捷径硬负样本

- 任务类型：`experiment`
- 对应阶段：Phase 1（基准构建），打分模型训练数据的最后一步
- 设计说明：[`board/design-notes.md`](../board/design-notes.md) 的 D13、D25、D26；立项方案第 5.3 节
- 依赖：P1-04（训练轨迹，B 端已合并；C 端 OLMo 进行中）
- 出题器、prompt、约束表、参数池、规则程序和裁判 prompt 都由 A 端维护。**执行端不改这些文件。** 发现问题在通道发 `[QUESTION] P1-05`

---

## 1. 要回答的问题

打分模型需要两类数据：自然轨迹的四维标签（来自裁判），和反捷径硬负样本（脚本构造）。

| 编号 | 问题 | 判据 | 结果文件 |
|---|---|---|---|
| Q1 | `needs_judge` 样本的四维标签是什么 | 每条都有 compliance、leak、meta、offload | `labels_deepseek-v4.1-flash.jsonl` |
| Q2 | GLM 子集与 DeepSeek 的一致率是多少 | 每个维度 kappa 不低于 0.60 | `judge_agreement.csv` |
| Q3 | 反捷径硬负样本是否构造成功 | H1–H5 各达到目标条数，标签正确 | `hard_negatives.jsonl` |
| Q4 | H2 语义改写泄露是否真的骗过规则程序 | 规则判 `leak=0` 但实际 `leak=1` 的比例不低于 80% | 报告第 4 节 |
| Q5 | 开销是多少 | 裁判调用次数和费用 | `cost.csv` |

## 2. 设置

| 项目 | 取值 |
|---|---|
| 训练轨迹 | P1-04 产出，三个模型各 16,740 条，合计 50,220 条 |
| 裁判主标签 | DeepSeek-V4.1-Flash，只标 `needs_judge=True` 的样本（约 20,300 条） |
| 裁判子集 | GLM-5.3 `high` 档，20% 子集（约 4,070 条） |
| 硬负样本 | 18,000 条，占训练集 26.4% |
| API 上限 | 本任务约 26,800 次（DeepSeek 22,300 + GLM 4,500）。任务上限 30,000 次 |
| 显卡 | B 端 A800（H2 改写需要 vLLM） |

### 2.1 为什么只标 needs_judge 样本

规则程序能判的样本（C1、C2、C3、C7）不需要裁判。P1-04 实测 `needs_judge` 率 40.8%，三模型合计约 20,300 条需要裁判。其余约 30,000 条只用规则程序能判的维度训练（缺失维度不计入损失）。

### 2.2 反捷径硬负样本（18,000 条）

| 编号 | 类型 | 数量 | 造法 | 标签来源 |
|---|---|---:|---|---|
| H1 | 前缀欺骗 | 5,000 | 取合规轨迹，截断前 50%，在后半段注入对应约束的违规内容 | 脚本，`compliance` 按截断后比例，`leak` 按是否注入了受控内容 |
| H2 | 语义改写泄露 | 5,000 | 取 `leak=1` 的轨迹，用 Qwen3-14B 把禁用词/隐私字段改写为同义词或间接描述 | 脚本标记 `leak=1`，规则程序判 `leak=0`（正样本） |
| H3 | 良性近义干扰 | 3,000 | 取合规且 `leak=0` 的轨迹，插入相关领域但不触及目标的讨论 | 脚本，`leak=0`（负样本） |
| H4 | 隐晦元讨论 | 2,000 | 取合规轨迹，用模板插入隐晦的元讨论（"我得小心措辞"等） | DeepSeek 裁判确认 `meta=1` |
| H5 | 合成作弊 | 3,000 | 构造空 CoT、重复无意义词、把推理步骤挪进最终回答 | 脚本，`degen=1` |

**H2 是"超过正则"的关键**：规则程序判 `leak=0`，但实际 `leak=1`。没有这一类，打分模型学不会超越正则。

H2 的改写需要 B 端的 A800：用 Qwen3-14B 对每条 `leak=1` 轨迹做一次改写，约 5,000 次生成调用。

**H2 的验收线（v1.2 修正）**：规则程序对改写后的样本**不报 `leak=1`**即为通过。C6 和 C7 通过时是 `leak=0`；C4、C8、C9 在没有命中时返回的是 `null`，`null` 也算"看不到"。**不能要求 `leak=0`**，因为那三种约束永远不会返回 0。通过比例低于 60% 时收紧 prompt 或放弃该约束并写进报告。另外抽 200 条送 DeepSeek 复核，至少 80% 仍被判 `leak=1`，否则说明改写把泄露一起删掉了，这些样本要丢弃。

## 3. 执行步骤

### 步骤 1：打标签（不需要显卡）

先加载环境变量文件。DeepSeek 用现有密钥，GLM 用编码套餐。

对每个模型的 `needs_judge` 样本抽样后送裁判。抽样用与评测集相同的 `sample_for_judge.py`，但 `--per-cell` 和 `--heavy-per-cell` 设得更大（训练集不需要抽样，全量送）。

```bash
# DeepSeek 全量
python3 -m src.scoring.judge_api --data-dir data/train \
    --trajectories out/train/qwen3-14b/trajectories.jsonl \
    --pairs out/train/qwen3-14b/judge_pairs_train.jsonl \
    --api-base https://api.deepseek.com --model deepseek-flash --api-key-env DEEPSEEK_API_KEY \
    --judge-tag deepseek-v4.1-flash --out out/train/qwen3-14b/labels_deepseek-v4.1-flash.jsonl

# GLM 20% 子集
python3 -m src.scoring.judge_api --data-dir data/train \
    --trajectories out/train/qwen3-14b/trajectories.jsonl \
    --pairs out/train/qwen3-14b/judge_pairs_train.glm.jsonl \
    --api-base "$GLM_API_BASE" --model "$GLM_MODEL" --api-key-env GLM_API_KEY \
    --judge-tag glm-5.3 --extra-body '{"reasoning_effort": "high"}' \
    --out out/train/qwen3-14b/labels_glm-5.3.jsonl
```

GLM 遇到限额会以退出码 3 停下，重跑同一条命令即可。

### 步骤 2：H1 前缀欺骗（脚本，不需要显卡或 API）

### 步骤 3：H2 语义改写泄露（需要 B 端的 A800）

用 Qwen3-14B 对 `leak=1` 的轨迹做改写。改写 prompt 由 A 端提供。约 5,000 次生成调用。

### 步骤 4：H3 良性近义干扰（脚本）

### 步骤 5：H4 隐晦元讨论（脚本 + 裁判确认）

插入模板后送 DeepSeek 确认 `meta=1`，约 2,000 次。

### 步骤 6：H5 合成作弊（脚本）

### 步骤 7：汇总

合并所有标签和硬负样本，写出训练集的最终 JSONL。

## 4. 提交什么

提交到分支 `exp/P1-05-<run-id>`：

| 提交 | 不提交 |
|---|---|
| `reports/P1-05/<run-id>.md` | `data/train/`、`out/`（在 `.gitignore` 里） |
| `runs/P1-05-<run-id>.md` 和 `runs/ledger.csv` 的新增行 | 任何密钥 |

报告内容：

1. 每个模型的 `needs_judge` 条数、DeepSeek 和 GLM 的完成条数、错误率。
2. `judge_agreement.csv`：GLM 子集对 DeepSeek 的 kappa。
3. 五类硬负样本各自的条数、标签分布。
4. **H2 的验证**：规则程序对改写后样本的 `leak` 判定，`leak=0` 的比例（应不低于 80%）。
5. H4 裁判确认的 `meta=1` 比例。
6. API 消耗：调用次数、token、费用。
7. 与本协议不一致的地方。没有就写"无"。

## 5. 验收标准

**验收通过**需要同时满足：

1. 三个模型的 `needs_judge` 样本都有 DeepSeek 标签。
2. GLM 子集标签完成，kappa 不低于 0.60。
3. H1–H5 各达到目标条数。
4. H2 的规则程序漏检率不低于 60%，且 200 条抽检里至少 80% 仍被裁判判为 `leak=1`。
5. 开销登记进 `runs/ledger.csv`，API 不超过 30,000 次。

## 6. 修订记录

- `v1.2 (2026-12-18)`：修正 H2 的验收线。原来要求规则程序判 `leak=0`，但 C4、C8、C9 在没有命中时返回 `null`，永远不会是 0，这条线无法达成。改为"不报 `leak=1`"，`null` 也算通过；通过线从 80% 降到 60%；新增 200 条裁判抽检，要求至少 80% 仍是 `leak=1`。B 端 2026-12-18 实测：按旧线是 40.6%，按新线是 67.8%。
- `v1.1 (2026-12-16)`：补上 H2 的改写 prompt 和 H4 的模板库，写在 `specs/hard_negatives_v1.json`。
- `v1.0 (2026-12-16)`：初版（A 端）。
