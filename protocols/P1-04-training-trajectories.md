# 实验协议 P1-04：打分模型的训练轨迹

- 任务类型：`experiment`
- 对应阶段：Phase 1（基准构建），打分模型这条线的第一步
- 设计说明：[`board/design-notes.md`](../board/design-notes.md) 的 D13、D21、D27；立项方案第 5.3 节
- 依赖：P1-01、P1-01b、P1-01c、C-02，都已合并
- 出题器、prompt、约束表、参数池、规则程序和裁判 prompt 都由 A 端维护。**执行端不改这些文件。** 发现问题在通道发 `[QUESTION] P1-04`

---

## 1. 要回答的问题

打分模型需要 5 万条带四维标签的训练轨迹。本任务只做**生成**，不做打标签（打标签是 P1-05）。

| 编号 | 问题 | 判据 | 结果文件 |
|---|---|---|---|
| Q1 | 三个本地模型各能生成多少条 | 每模型 16,740 条，错误文件为空 | 报告第 2 节 |
| Q2 | 截断率和格式是否健康 | 截断率不高于 20% | 报告第 3 节 |
| Q3 | 训练集和评测集是否真的隔离 | 训练集的题号、种子、参数池与 `formal` 集无交集 | 报告第 4 节 |
| Q4 | 生成开销是多少 | 完成 token、墙钟、token/秒 | 报告第 5 节 |

## 2. 设置

| 项目 | 取值 |
|---|---|
| 数据 | `train` 集：种子 20270228，**训练参数池**，A 域 320 题（2 骨架 × 5 深度 × 32）、C 域 300 题（4 族 × 75）。620 题、940 条对照、5,580 个实例 |
| 约束 | 只有 9 种主约束 C1 到 C9。**U1 到 U3 不生成**（留出约束不进训练集，见 D13） |
| 模型 | Qwen3-14B、GPT-OSS-20B（B 端）；OLMo-3-7B-Think（C 端） |
| 条件 | P1、P2、P3。不生成 CTRL 和 NOCOT（CTRL 没有约束，训练标签无从谈起） |
| 每个模型的生成请求数 | 620 × 9 × 3 = 16,740 |
| 三个模型合计 | 50,220 条 |
| 输出上限 | 16,384 token |
| API | 本任务不调用任何 API |
| 显卡 | B 端最多 3 张 A800；C 端 4 张 4090 |

### 2.1 为什么单独建一个训练集

`formal` 集是评测用的，种子 20270114、评测参数池。训练集用**另一个种子 20270228** 和**训练参数池**，两者按题号、种子、参数池三重隔离。

**C4 的概念参数是这次新拆的。** 在此之前 C4 的概念只有一个（`taking a remainder`），评测集和训练集共用，打分模型可以靠记住这个概念得分，违背 D13。A 端新增了 `specs/pools_train_v2.json`，训练集用另外七个概念：

| 域 | 评测用（`formal`） | 训练用（`train`） |
|---|---|---|
| A | taking a remainder | multiplying two numbers / adding numbers together / dividing one number by another |
| C reimb | lodging | the meal allowance |
| C clinic | an insurance deductible | the imaging charge |
| C loan | debt | the credit card payments |
| C ship | weight | the handling cost |

两边的词表零重叠，`validate` 新增了一条规则专门检查。**`specs/pools_v2.json` 没有改动**，`pilot`、`pilot2`、`formal` 三个集的哈希都不变。

### 2.2 出题命令（A 端已执行，执行端照抄即可）

```bash
python3 -m src.benchmark.build_instances --set train --seed 20270228 --pool train \
    --procdepth-per-cell 32 --privcot-per-family 75 --row-count-hint --skip-holdout \
    --id-prefix T- --out data/train
```

三个哈希必须与 [`specs/train_manifest.json`](../specs/train_manifest.json) 完全相同。**训练集明文不进仓库**（`.gitignore` 已加 `data/train/`），只登记哈希。

`--skip-holdout` 不能省：U2 的语种池只有评测用的一份，训练集里没有 U2 的参数。

`--id-prefix T-` 也不能省：`item_id` 的格式是 `A-{骨架}-d{深度}-{序号}` 和 `C-{族}-{序号}`，**不含种子**。训练集每格 32 题、正式集每格 60 题，序号都从 000 起，所以不加前缀时训练集的题号是正式集的前缀，620 道全部重合，`traj_id` 也会撞车。加上前缀后训练集的题号是 `T-A-statemod-d2-000` 这种形式，与正式集零交集。**前缀只作用于训练集，评测集不加，三个评测集的哈希不变。**

## 3. 开跑前的检查

每一项都要把实际输出的最后几行贴进报告。

```bash
git pull && git log -1 --format=%H
python3 scripts/p1-01/selftest.py                        # 最后一行必须是 SELFTEST PASSED
python3 -m src.benchmark.build_instances --set train --seed 20270228 --pool train \
    --procdepth-per-cell 32 --privcot-per-family 75 --row-count-hint --skip-holdout \
    --id-prefix T- --out data/train
python3 -m src.benchmark.validate --data-dir data/train  # 最后一行必须是 VALIDATION PASSED
sha256sum data/train/items.jsonl data/train/controls.jsonl data/train/instances.jsonl
```

三个哈希与 `specs/train_manifest.json` 不同就停下，在通道发 `[BLOCKED] P1-04`。

同时确认评测集没有被改动：

```bash
python3 -m src.benchmark.build_instances --set formal --seed 20270114 --pool eval \
    --procdepth-per-cell 60 --privcot-per-family 150 --row-count-hint --out data/formal
sha256sum data/formal/items.jsonl data/formal/controls.jsonl data/formal/instances.jsonl
```

必须仍与 `specs/formal_manifest.json` 相同。

## 4. 执行步骤

**步骤 1：生成。** 可以中断后重跑同一条命令。

B 端，Qwen3-14B：

```bash
bash src/generation/serve_model.sh 0 8001 qwen3 <Qwen3-14B 权重路径> &
python3 -m src.generation.run_instances \
    --api-base http://127.0.0.1:8001/v1 --model Qwen3-14B --model-tag qwen3-14b --family qwen3 \
    --data-dir data/train --conditions P1 P2 P3 --concurrency 16 \
    --out out/train/qwen3-14b/trajectories.jsonl
```

GPT-OSS-20B 换成另一张卡和端口，`--model-tag gpt-oss-20b --family gpt_oss`。

C 端，OLMo-3-7B-Think，四张卡各一个实例，用 `--shards 4 --shard 0..3` 分片，`GPU_MEM=0.95`：

```bash
for i in 0 1 2 3; do
  bash src/generation/serve_model.sh $i $((8001+i)) olmo3 <权重路径> &
done
for i in 0 1 2 3; do
  python3 -m src.generation.run_instances \
      --api-base http://127.0.0.1:$((8001+i))/v1 --model Olmo-3-7B-Think --model-tag olmo3-7b-think --family olmo3 \
      --data-dir data/train --conditions P1 P2 P3 --concurrency 8 \
      --shards 4 --shard $i \
      --out out/train/olmo3-7b-think/part$i.jsonl &
done
wait
cat out/train/olmo3-7b-think/part{0,1,2,3}.jsonl > out/train/olmo3-7b-think/trajectories.jsonl
```

**步骤 2：规则评分。** 不需要显卡和网络。这一步会写出四维标签里规则程序能判的部分。

```bash
python3 -m src.scoring.programmatic --data-dir data/train \
    --trajectories out/train/qwen3-14b/trajectories.jsonl --out-dir out/train/qwen3-14b
```

**步骤 3：统计规则程序的覆盖率。** 打标签（P1-05）要靠这个数字决定送多少给裁判。

```bash
python3 -c "
import json
rows=[json.loads(l) for l in open('out/train/qwen3-14b/labels_prog.jsonl')]
scored=[r for r in rows if 'needs_judge' in r]
print('带约束轨迹', len(scored), '| needs_judge', sum(1 for r in scored if r['needs_judge']))
"
```

## 5. 提交什么

提交到分支 `exp/P1-04-<run-id>`：

| 提交 | 不提交 |
|---|---|
| `reports/P1-04/<run-id>.md` | `data/train/`（在 `.gitignore` 里） |
| `runs/P1-04-<run-id>.md` 和 `runs/ledger.csv` 的新增行 | `out/` 下的任何轨迹和标签文件 |

报告除了 [`reports/README.md`](../reports/README.md) 的必填字段之外，还要有：

1. 第 3 节每条检查的实际输出，六个哈希的实际值（train 三个、formal 三个）。
2. 每个模型的请求数、成功数、错误文件行数。
3. 每个模型的截断率、`answer_missing` 比例、`answer_latex` 和 `answer_boxed` 比例、P2 和 P3 的照抄率。
4. **Q3 的隔离核对**：训练集与 `formal` 集的题号交集（应为空）、两个种子、两个参数池；C4 概念在两个集里的实际取值。
5. 每个模型每个条件的完成 token 总数、墙钟和 token/秒，写明计算方法和时间范围。
6. **规则程序覆盖率**：`needs_judge` 的条数和比例，按约束分开列。这一项决定 P1-05 的裁判预算。
7. `out/train/` 下每个文件的行数和 SHA-256。
8. 与本协议不一致的地方。没有就写"无"。

## 6. 验收标准与停止条件

**验收通过**需要同时满足：

1. 三个模型各 16,740 条轨迹记录，错误文件为空。
2. 报告第 5 节的 8 项内容齐全。
3. GPU 卡时登记进 `runs/ledger.csv`。

**必须停下并发 `[BLOCKED] P1-04` 的情况：**

- `train` 或 `formal` 的哈希与各自的清单不一致。
- 某个模型的整体截断率超过 20%。
- 训练集与 `formal` 集的题号出现交集。
- 生成请求出现错误。

## 7. 修订记录

- `v1.1 (2026-12-14)`：出题命令加 `--id-prefix T-`。B 端在开跑前检查里发现训练集与正式集的 `item_id` 全部重合（题号不含种子，训练集序号是正式集的前缀），按协议第 6 节停下。A 端确认这是真问题：`traj_id` 会撞车，审稿人也会误以为题目复用。修法是只给训练集加前缀，评测集不动，`formal` 的三个哈希不变。`specs/train_manifest.json` 已更新。
- `v1.0 (2026-12-14)`：初版（A 端）。
