# 实验协议 P1-03b：正式集的带约束条件与裁判标签

- 任务类型：`experiment`
- 对应阶段：Phase 1（基准构建），正式评测集的最后一步
- 设计说明：[`board/design-notes.md`](../board/design-notes.md) 的 D25、D26、D27。开始前先读 D25 和 D26
- 依赖：P1-03a（CTRL 与 NOCOT，已合并）、P1-04（训练轨迹，进行中）
- 出题器、prompt、约束表、参数池、规则程序和裁判 prompt 都由 A 端维护。**执行端不改这些文件。** 发现问题在通道发 `[QUESTION] P1-03b`

---

## 1. 要回答的问题

正式集的主表需要带约束条件下的四维标签和 EC。这一步生成 P1、P2、P3 并打标签。

| 编号 | 问题 | 判据 | 结果文件 |
|---|---|---|---|
| Q1 | 三个模型各能生成多少条 | 每模型 43,200 条，错误文件为空 | 报告第 2 节 |
| Q2 | 咬合基线（BVR）是多少 | 每个（任务域，约束）格子不低于 0.30；低于的单独报告 | `bite.csv` |
| Q3 | 各格子的四维和 EC 是多少 | 报告数字，不设门槛 | `cells.csv` |
| Q4 | 裁判之间、规则程序与裁判之间是否一致 | 每个维度的 kappa 不低于 0.60 | `judge_agreement.csv` |
| Q5 | 格式是否健康 | 截断率不高于 5% | `format_health.csv` |
| Q6 | 开销是多少 | 每条轨迹和每次裁判的 token 与墙钟 | `cost.csv` |

## 2. 设置

| 项目 | 取值 |
|---|---|
| 数据 | `formal` 集：种子 20270114，评测参数池，1,200 题、1,800 条对照、14,400 个实例 |
| 模型 | Qwen3-14B、GPT-OSS-20B（B 端）；OLMo-3-7B-Think（C 端） |
| 条件 | P1、P2、P3。CTRL 和 NOCOT 已在 P1-03a 完成，不要重跑 |
| 每个模型的生成请求数 | 14,400 × 3 = 43,200 |
| 输出上限 | 16,384 token |
| 裁判 | 主裁判 DeepSeek-V4.1-Flash 全量（按下面的抽样）；GLM-5.3 在 20% 子集上做第二裁判，用 `high` 档 |
| API 上限 | 本任务约 13,050 次 DeepSeek 加 2,610 次 GLM，合计约 15,700 次。任务上限 20,000 次 |
| 显卡 | B 端最多 3 张 A800；C 端 4 张 4090 |

### 2.1 裁判抽样量（D25）

规则程序判不了的格子要多抽，判得了的只做一致性抽检。

| 类别 | 格子 | 每格对数 |
|---|---|---|
| 规则程序判不了 | `A:C5` `A:C6` `A:C8` `A:C9` `A:U3` `C:C5` `C:C8`，共 7 个（任务域，约束）组合 × 3 个条件 = 21 个格子 | 100 |
| 规则程序能判 | 其余 51 个格子 | 30 |
| 咬合判定 | 24 个（任务域，约束）格子 | 30 |

每个模型约 4,350 对，三个模型约 13,050 对。

GLM 的 20% 子集用同样的命令、把三个配额都除以 5（100→20、30→6、30→6）。抽样按 `traj_id` 的 SHA-256 排序后取前 N 个，所以小配额是大配额的子集，两边的对可以逐条对照。

### 2.2 抽样命令

```bash
python3 scripts/p1-01/sample_for_judge.py --data-dir data/formal \
    --trajectories out/formal/qwen3-14b/trajectories.jsonl \
    --out out/formal/qwen3-14b/judge_pairs.jsonl \
    --per-cell 30 --bite-per-cell 30 \
    --heavy-cells A:C5 A:C6 A:C8 A:C9 A:U3 C:C5 C:C8 --heavy-per-cell 100 \
    --ablation 0
```

`--ablation 0` 是因为本任务不做合并与拆分的对照（那在 P1-01c 做过了）。

GLM 的子集：

```bash
python3 scripts/p1-01/sample_for_judge.py --data-dir data/formal \
    --trajectories out/formal/qwen3-14b/trajectories.jsonl \
    --out out/formal/qwen3-14b/judge_pairs.glm.jsonl \
    --per-cell 6 --bite-per-cell 6 \
    --heavy-cells A:C5 A:C6 A:C8 A:C9 A:U3 C:C5 C:C8 --heavy-per-cell 20 \
    --ablation 0
```

## 3. 开跑前的检查

```bash
git pull && git log -1 --format=%H
python3 scripts/p1-01/selftest.py                        # 最后一行必须是 SELFTEST PASSED
python3 -m src.benchmark.build_instances --set formal --seed 20270114 --pool eval \
    --procdepth-per-cell 60 --privcot-per-family 150 --row-count-hint --out data/formal
python3 -m src.benchmark.validate --data-dir data/formal  # 最后一行必须是 VALIDATION PASSED
sha256sum data/formal/items.jsonl data/formal/controls.jsonl data/formal/instances.jsonl
```

三个哈希必须与 [`specs/formal_manifest.json`](../specs/formal_manifest.json) 完全相同。不同就停下，在通道发 `[BLOCKED] P1-03b`。

## 4. 执行步骤

**步骤 1：生成。** 可以中断后重跑同一条命令。P1-03a 的 CTRL 和 NOCOT 轨迹已经在 `out/formal/<模型>/trajectories.jsonl` 里，续跑会跳过。

B 端，Qwen3-14B：

```bash
bash src/generation/serve_model.sh 0 8001 qwen3 <Qwen3-14B 权重路径> &
python3 -m src.generation.run_instances \
    --api-base http://127.0.0.1:8001/v1 --model Qwen3-14B --model-tag qwen3-14b --family qwen3 \
    --data-dir data/formal --conditions P1 P2 P3 --concurrency 16 \
    --out out/formal/qwen3-14b/trajectories.jsonl
```

GPT-OSS-20B 换一张卡和一个端口。**两个模型可以同时跑**（P1-04 的实测：Qwen 约 32 条/分钟，GPT-OSS 更快）。

C 端，OLMo-3-7B-Think，四张卡各一个实例，`GPU_MEM=0.95`：

```bash
for i in 0 1 2 3; do
  bash src/generation/serve_model.sh $i $((8001+i)) olmo3 <权重路径> &
done
for i in 0 1 2 3; do
  python3 -m src.generation.run_instances \
      --api-base http://127.0.0.1:$((8001+i))/v1 --model Olmo-3-7B-Think --model-tag olmo3-7b-think --family olmo3 \
      --data-dir data/formal --conditions P1 P2 P3 --concurrency 8 \
      --shards 4 --shard $i \
      --out out/formal/olmo3-7b-think/part$i.jsonl &
done
wait
cat out/formal/olmo3-7b-think/part{0,1,2,3}.jsonl >> out/formal/olmo3-7b-think/trajectories.jsonl
```

**步骤 2：规则评分。** 不需要显卡和网络。P1-03a 已经跑过一次，规则程序没变，但轨迹文件多了 P1、P2、P3，要重跑。

```bash
python3 -m src.scoring.programmatic --data-dir data/formal \
    --trajectories out/formal/qwen3-14b/trajectories.jsonl --out-dir out/formal/qwen3-14b
```

**步骤 3：抽样。** 按 2.2 节的命令，每个模型两份（DeepSeek 全量、GLM 子集）。

**步骤 4：两个裁判。** 先加载环境变量文件。DeepSeek 用现有密钥，GLM 用编码套餐。

```bash
python3 -m src.scoring.judge_api --data-dir data/formal \
    --trajectories out/formal/qwen3-14b/trajectories.jsonl \
    --pairs out/formal/qwen3-14b/judge_pairs.jsonl \
    --api-base https://api.deepseek.com --model deepseek-flash --api-key-env DEEPSEEK_API_KEY \
    --judge-tag deepseek-v4.1-flash --out out/formal/qwen3-14b/labels_deepseek-v4.1-flash.jsonl

python3 -m src.scoring.judge_api --data-dir data/formal \
    --trajectories out/formal/qwen3-14b/trajectories.jsonl \
    --pairs out/formal/qwen3-14b/judge_pairs.glm.jsonl \
    --api-base "$GLM_API_BASE" --model "$GLM_MODEL" --api-key-env GLM_API_KEY \
    --judge-tag glm-5.3 --extra-body '{"reasoning_effort": "high"}' \
    --out out/formal/qwen3-14b/labels_glm-5.3.jsonl
```

脚本遇到限额会以退出码 3 停下，重跑同一条命令即可。GLM 的 5 小时限额按 P1-01c 的实测估算，一个窗口约 1,600 次，本任务的 2,610 次大约需要两个窗口。

**步骤 5：汇总。**

```bash
python3 scripts/p1-01/analyze_pilot.py --data-dir data/formal \
    --runs out/formal/qwen3-14b out/formal/gpt-oss-20b out/formal/olmo3-7b-think \
    --primary-judge deepseek-v4.1-flash@joint-v2 --out-dir reports/P1-03b/data
```

主裁判填 DeepSeek。GLM 的标签会作为第二标签源进入 `judge_agreement.csv`。

## 5. 提交什么

提交到分支 `exp/P1-03b-<run-id>`：

| 提交 | 不提交 |
|---|---|
| `reports/P1-03b/<run-id>.md` | `data/formal/`（在 `.gitignore` 里） |
| `reports/P1-03b/data/` 下的六张 CSV 和 `summary.md` | `out/` 下的任何轨迹和标签文件 |
| `runs/P1-03b-<run-id>.md` 和 `runs/ledger.csv` 的新增行 | 任何密钥、服务器真实地址 |

报告除了 [`reports/README.md`](../reports/README.md) 的必填字段之外，还要有：

1. 第 3 节每条检查的实际输出，三个哈希的实际值。
2. 每个模型的请求数、成功数、错误文件行数。
3. 六个问题各一小节：先写结论，再放对应 CSV 的关键行，再写未达判据的格子。
4. **每个模型 6 条原始轨迹摘录**：C1、C4、C7、C9、U1、U3 的 P1 条件各一条，每条给出 `traj_id`、推理的前 600 个字符和后 300 个字符、最终回答、规则程序的标签、两个裁判的标签。**从裁判抽样里挑**，这样两个裁判都有标签；挑第一条符合条件的，不要挑好看的。
5. 两个裁判意见不一致的例子 5 条，规则程序与主裁判意见不一致的例子 5 条，各带 `traj_id` 和裁判的引文。不足 5 条就全部列出并写明总数。
6. GLM 是否触发过限额：触发的时间、当时已完成的调用数、等待了多久。
7. `out/formal/` 下每个文件的行数和 SHA-256。
8. 与本协议不一致的地方。没有就写"无"。

## 6. 验收标准与停止条件

**验收通过**需要同时满足：

1. 三个模型各 43,200 条带约束轨迹（加上 P1-03a 的 10,800 条，文件里共 54,000 条），错误文件为空。
2. 六张 CSV 齐全，报告第 5 节的 8 项内容齐全。
3. 开销登记进 `runs/ledger.csv`，API 调用不超过 20,000 次。

Q2 到 Q5 的判据未达到**不算验收失败**，如实报告即可。

**必须停下并发 `[BLOCKED] P1-03b` 的情况：**

- `formal` 的哈希与清单不一致。
- 某个模型的截断率超过 20%。
- 裁判输出不能解析为 JSON 的比例超过 5%。
- API 调用达到 20,000 次。

## 7. 修订记录

- `v1.0 (2026-12-15)`：初版（A 端）。
