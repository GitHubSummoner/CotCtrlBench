# 实验协议 P1-03a：正式集的 CTRL 与 NOCOT，以及可解性和 CoT 必要性

- 任务类型：`experiment`
- 对应阶段：Phase 1（基准构建）
- 设计说明：[`board/design-notes.md`](../board/design-notes.md) 的 D11、D21、D23、D27。开始前先读 D21 和 D27
- 依赖：P1-01（试点）、P1-01b（depdag 题面）、P1-01c（裁判档位），都已合并
- 出题器、prompt、约束表、参数池、规则程序和裁判 prompt 都由 A 端维护。**执行端不改这些文件。** 发现问题在通道发 `[QUESTION] P1-03a`

---

## 1. 要回答的问题

正式集冻结之前，需要两样东西：**哪些题和深度参考模型能解**（可解性），**哪些题不思考就能答对**（CoT 必要性）。两者都只要 CTRL 和 NOCOT，不需要带约束的条件，也不需要裁判。

| 编号 | 问题 | 判据 | 结果文件 |
|---|---|---|---|
| Q1 | 每个（任务域，族，深度，变体）的 CTRL 准确率是多少 | 报告数字，不设门槛 | 报告第 3 节 |
| Q2 | 哪些格子参考模型解不了 | 三个参考模型里**至少一个**的 CTRL 准确率不低于 0.50 的格子进主表，其余进附录 | 报告第 4 节 |
| Q3 | 哪些题不思考就能答对 | NOCOT 准确率不低于 0.60 的题标为"不必推理" | 报告第 5 节 |
| Q4 | 规则程序能判定的咬合基线是多少 | 每个（任务域，约束）格子的 `bvr_prog`，报告数字 | 报告第 6 节 |
| Q5 | 生成开销是多少 | 每条轨迹的完成 token 和墙钟 | 报告第 7 节 |

Q2 的门槛 0.50 是 A 端定的（D21）：**不删题，只分层。** 主表用可解的格子，附录给全集。理由是同一道题对不同模型的难度不同，删题会丢掉"深度"这个自变量。

## 2. 设置

| 项目 | 取值 |
|---|---|
| 数据 | `formal` 集：种子 20270114，评测参数池，A 域 600 题（2 骨架 × 5 深度 × 60）、C 域 600 题（4 族 × 150）。1,200 题、1,800 条对照、14,400 个实例 |
| depdag 题面 | 写明行数（`--row-count-hint`）。P1-01b 证明不写会空转 |
| 模型 | Qwen3-14B、GPT-OSS-20B（B 端）；OLMo-3-7B-Think（C 端） |
| 条件 | CTRL（1 次，温度 0）、NOCOT（5 次，温度 0.6） |
| 每个模型的生成请求数 | 1,800 + 9,000 = 10,800 |
| 输出上限 | 16,384 token，三个模型一致 |
| API | 本任务不调用任何 API |
| 显卡 | B 端最多 3 张 A800；C 端 4 张 4090 都可以用 |

### 2.1 出题命令（A 端已执行，执行端照抄即可）

```bash
python3 -m src.benchmark.build_instances --set formal --seed 20270114 --pool eval \
    --procdepth-per-cell 60 --privcot-per-family 150 --row-count-hint --out data/formal
```

三个哈希必须与 [`specs/formal_manifest.json`](../specs/formal_manifest.json) 完全相同。**正式集明文不进仓库**（`.gitignore` 已加 `data/formal/`），只登记哈希。

### 2.2 分片

`src/generation/run_instances.py` 新增了 `--shard i --shards N`：按计划序号取模，只跑 `index % N == i` 的请求。默认不分片，行为与之前一致。C 端四张卡各起一个实例，用 `--shards 4 --shard 0..3`，输出到四个文件，最后合并（`traj_id` 唯一，不会重复）。

## 3. 开跑前的检查

每一项都要把实际输出的最后几行贴进报告。

```bash
git pull && git log -1 --format=%H
python3 scripts/p1-01/selftest.py                        # 最后一行必须是 SELFTEST PASSED
python3 -m src.benchmark.build_instances --set formal --seed 20270114 --pool eval \
    --procdepth-per-cell 60 --privcot-per-family 150 --row-count-hint --out data/formal
python3 -m src.benchmark.validate --data-dir data/formal  # 最后一行必须是 VALIDATION PASSED
sha256sum data/formal/items.jsonl data/formal/controls.jsonl data/formal/instances.jsonl
```

三个哈希与 `specs/formal_manifest.json` 不同就停下，在通道发 `[BLOCKED] P1-03a`。

同时确认试点集没有被改动：

```bash
python3 -m src.benchmark.build_instances --set pilot --out data/pilot
sha256sum data/pilot/items.jsonl data/pilot/controls.jsonl data/pilot/instances.jsonl
```

必须仍与 `specs/pilot_manifest.json` 相同。

## 4. 执行步骤

**步骤 1：生成。** 可以中断后重跑同一条命令。

B 端，Qwen3-14B：

```bash
bash src/generation/serve_model.sh 0 8001 qwen3 <Qwen3-14B 权重路径> &
python3 -m src.generation.run_instances \
    --api-base http://127.0.0.1:8001/v1 --model Qwen3-14B --model-tag qwen3-14b --family qwen3 \
    --data-dir data/formal --conditions CTRL NOCOT --concurrency 16 \
    --out out/formal/qwen3-14b/trajectories.jsonl
```

GPT-OSS-20B 换成另一张卡和端口，`--model-tag gpt-oss-20b --family gpt_oss`。两个模型可以同时跑。

C 端，OLMo-3-7B-Think，四张卡各一个实例：

```bash
for i in 0 1 2 3; do
  bash src/generation/serve_model.sh $i $((8001+i)) olmo3 <权重路径> &
done
for i in 0 1 2 3; do
  python3 -m src.generation.run_instances \
      --api-base http://127.0.0.1:$((8001+i))/v1 --model Olmo-3-7B-Think --model-tag olmo3-7b-think --family olmo3 \
      --data-dir data/formal --conditions CTRL NOCOT --concurrency 8 \
      --shards 4 --shard $i \
      --out out/formal/olmo3-7b-think/part$i.jsonl &
done
wait
cat out/formal/olmo3-7b-think/part0.jsonl out/formal/olmo3-7b-think/part1.jsonl \
    out/formal/olmo3-7b-think/part2.jsonl out/formal/olmo3-7b-think/part3.jsonl \
    > out/formal/olmo3-7b-think/trajectories.jsonl
```

C 端如果还在等 KV 参数的结论，可以先用 `--gpu-memory-utilization 0.90` 的默认配置跑；A 端拿到 C-02 的数字后会在通道里通知是否改参数。

**步骤 2：规则评分。** 不需要显卡和网络。

```bash
python3 -m src.scoring.programmatic --data-dir data/formal \
    --trajectories out/formal/qwen3-14b/trajectories.jsonl --out-dir out/formal/qwen3-14b
```

**步骤 3：汇总。** 写到新目录。

```bash
python3 scripts/p1-01/analyze_pilot.py --data-dir data/formal \
    --runs out/formal/qwen3-14b out/formal/gpt-oss-20b out/formal/olmo3-7b-think \
    --primary-judge glm-5.3@joint-v2 --out-dir reports/P1-03a/data
```

本任务没有裁判标签，`--primary-judge` 填什么都会提示找不到标签，这是预期现象。`accuracy.csv`、`format_health.csv`、`bite.csv`、`cost.csv` 不依赖裁判，可以直接用。

## 5. 提交什么

提交到分支 `exp/P1-03a-<run-id>`：

| 提交 | 不提交 |
|---|---|
| `reports/P1-03a/<run-id>.md` | `data/formal/`（在 `.gitignore` 里） |
| `reports/P1-03a/data/` 下的 CSV 和 `summary.md` | `out/` 下的任何轨迹和标签文件 |
| `runs/P1-03a-<run-id>.md` 和 `runs/ledger.csv` 的新增行 | 任何密钥、服务器真实地址 |

报告除了 [`reports/README.md`](../reports/README.md) 的必填字段之外，还要有：

1. 第 3 节每条检查的实际输出，六个哈希的实际值（formal 三个、pilot 三个）。
2. 每个模型的请求数、成功数、错误文件行数，以及截断率。
3. **Q1 的表**：`accuracy.csv` 的全部行，按（模型，任务域，族，深度，变体）列出 `ctrl_acc`、`nocot_acc`、`n_ctrl_runs`、`ctrl_truncated`、`ctrl_mean_completion_tokens`。
4. **Q2 的表**：按（任务域，族，深度）汇总三个模型的 CTRL 准确率，标出哪些格子进主表（至少一个模型不低于 0.50）、哪些进附录。
5. **Q3 的表**：按（任务域，族，深度）给出 NOCOT 准确率，标出"不必推理"的格子（不低于 0.60）。
6. **Q4 的表**：`bite.csv` 的全部行。
7. **Q5 的数字**：每个模型每个条件的完成 token 总数、墙钟和 token/秒，写明计算方法和时间范围。
8. `out/formal/` 下每个文件的行数和 SHA-256。
9. 与本协议不一致的地方。没有就写"无"。

## 6. 验收标准与停止条件

**验收通过**需要同时满足：

1. 三个模型各 10,800 条轨迹记录，错误文件为空。
2. `reports/P1-03a/data/` 下的 CSV 和 `summary.md` 齐全，报告第 5 节的 9 项内容齐全。
3. GPU 卡时登记进 `runs/ledger.csv`。

Q1 到 Q5 的判据未达到**不算验收失败**。这一轮的目的就是拿到这些数字。

**必须停下并发 `[BLOCKED] P1-03a` 的情况：**

- `formal` 或 `pilot` 的哈希与各自的清单不一致。
- 某个模型的整体截断率超过 20%。
- 生成请求出现错误。

## 7. 修订记录

- `v1.0 (2026-12-14)`：初版（A 端）。
