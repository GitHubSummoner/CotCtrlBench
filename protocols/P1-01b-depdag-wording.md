# 实验协议 P1-01b：depdag 题面写明行数后的验证

- 任务类型：`experiment`
- 对应阶段：Phase 1（基准构建）
- 设计说明：[`board/design-notes.md`](../board/design-notes.md) 的 D23。开始前先读 D23 和 [`specs/benchmark_design_v2.md`](../specs/benchmark_design_v2.md) 第 3 节
- 依赖：P1-01（已完成并合并）
- 出题器、prompt、约束表、参数池、规则程序和裁判 prompt 都由 A 端维护。**B 端不改这些文件。** 发现问题在通道发 `[QUESTION] P1-01b`

---

## 1. 要回答的问题

P1-01-r1 的第 9 节显示，A 域 depdag 深度 2 的题只列两行系数，模型把它们当成两组交替的系数继续往下算：Qwen3-14B 编到第 31 行，GPT-OSS-20B 编到第 110 行，都写满 16,384 token 也没写出答案。

A 端已在出题器里加了一句话（默认关闭）：

```text
There are exactly 2 rows after row 0, so the last row is row 2.
```

本任务验证这句话是否解决了问题。

| 编号 | 问题 | 判据 | 结果文件 |
|---|---|---|---|
| Q1 | 深度 2 的 CTRL 推理是否还写满输出上限 | 深度 2 的 CTRL 截断率不高于 0.20 | 报告第 3 节 |
| Q2 | depdag 的 CTRL 准确率是否上升 | 不低于 P1-01-r1 的 GPT-OSS 9/30、Qwen 20/30 | 报告第 3 节 |
| Q3 | statemod 是否受影响 | 仍是 30/30 | 报告第 3 节 |
| Q4 | 推理长度是否变短 | 报告 depdag CTRL 完成 token 的中位数和 90 分位，与 P1-01-r1 对比 | 报告第 3 节 |

## 2. 设置

| 项目 | 取值 |
|---|---|
| 数据 | `pilot2` 集：与试点同一种子 20261210，只多了 depdag 的行数说明。62 题、92 条对照、744 个实例 |
| 模型 | Qwen3-14B（家族 `qwen3`）、GPT-OSS-20B（家族 `gpt_oss`） |
| 条件 | CTRL（全部 92 条对照）；P1（只跑 depdag 的 C1、C4、C6、C7 四种约束） |
| 每个模型的生成请求数 | 92 + 15 × 4 = 152 |
| 输出上限 | 16,384 token，与试点一致 |
| 硬件 | 最多 3 张 A800（GPU 0、1、2）。不得中断他人进程 |
| API | 本任务不调用任何 API |

`pilot2` 与试点的唯一差别是 15 道 depdag 题的 `variants` 字段多了一行；其余 47 道题、答案、轨迹和所有切面完全相同。

## 3. 开跑前的检查

每一项都要把实际输出的最后几行贴进报告。

```bash
git pull && git log -1 --format=%H                       # 记下 commit
python3 scripts/p1-01/selftest.py                        # 最后一行必须是 SELFTEST PASSED
python3 -m src.benchmark.build_instances --set pilot2 --out data/pilot2
python3 -m src.benchmark.validate --data-dir data/pilot2  # 最后一行必须是 VALIDATION PASSED
sha256sum data/pilot2/items.jsonl data/pilot2/controls.jsonl data/pilot2/instances.jsonl
```

三个哈希必须与 [`specs/pilot2_manifest.json`](../specs/pilot2_manifest.json) 完全相同。不同就停下，在通道发 `[BLOCKED] P1-01b`。

同时确认试点集没有被改动：

```bash
python3 -m src.benchmark.build_instances --set pilot --out data/pilot
sha256sum data/pilot/items.jsonl data/pilot/controls.jsonl data/pilot/instances.jsonl
```

这三个哈希必须仍与 [`specs/pilot_manifest.json`](../specs/pilot_manifest.json) 相同。这是检查开关没有误伤试点集。

## 4. 执行步骤

**步骤 1：生成。** 可以中断后重跑同一条命令。

```bash
bash src/generation/serve_model.sh 0 8001 qwen3 <Qwen3-14B 权重路径> &
python3 -m src.generation.run_instances \
    --api-base http://127.0.0.1:8001/v1 --model Qwen3-14B --model-tag qwen3-14b --family qwen3 \
    --data-dir data/pilot2 --conditions CTRL P1 --only-constraints C1 C4 C6 C7 \
    --only-items A-depdag-d2-000 A-depdag-d2-001 A-depdag-d2-002 \
                A-depdag-d4-000 A-depdag-d4-001 A-depdag-d4-002 \
                A-depdag-d8-000 A-depdag-d8-001 A-depdag-d8-002 \
                A-depdag-d16-000 A-depdag-d16-001 A-depdag-d16-002 \
                A-depdag-d32-000 A-depdag-d32-001 A-depdag-d32-002 \
    --out out/pilot2/qwen3-14b/trajectories.jsonl --concurrency 16
```

`--only-items` 会同时过滤对照和实例，所以第一条命令只跑这 15 道题的 30 条 CTRL 和 60 条 P1，共 90 条。剩下的 62 条 CTRL 用第二条命令补齐：

```bash
python3 -m src.generation.run_instances \
    --api-base http://127.0.0.1:8001/v1 --model Qwen3-14B --model-tag qwen3-14b --family qwen3 \
    --data-dir data/pilot2 --conditions CTRL \
    --out out/pilot2/qwen3-14b/trajectories.jsonl --concurrency 16
```

第二条命令会接着第一条的输出续跑，已有的 `traj_id` 不会重复。GPT-OSS-20B 把 `qwen3-14b` 换成 `gpt-oss-20b`，`--family` 换成 `gpt_oss`，`--model` 换成服务端模型名，端口和显卡换成另一张卡。两个模型可以同时跑。

**步骤 2：规则评分。** 不需要显卡和网络。

```bash
python3 -m src.scoring.programmatic --data-dir data/pilot2 \
    --trajectories out/pilot2/qwen3-14b/trajectories.jsonl --out-dir out/pilot2/qwen3-14b
```

**步骤 3：汇总。** 写到新目录，不要动 `reports/P1-01/`。

```bash
python3 scripts/p1-01/analyze_pilot.py --data-dir data/pilot2 \
    --runs out/pilot2/qwen3-14b out/pilot2/gpt-oss-20b \
    --primary-judge glm-5.3@joint-v2 --out-dir reports/P1-01b/data
```

本任务没有裁判标签，`--primary-judge` 填什么都会提示找不到标签，这是预期现象。`accuracy.csv` 和 `format_health.csv` 不依赖裁判，可以直接用；`cells.csv` 和 `bite.csv` 里的裁判列会是空。

## 5. 提交什么

提交到分支 `exp/P1-01b-<run-id>`：

| 提交 | 不提交 |
|---|---|
| `reports/P1-01b/<run-id>.md` | `data/pilot2/`（在 `.gitignore` 里） |
| `reports/P1-01b/data/` 下的 CSV 和 `summary.md` | `out/` 下的任何轨迹和标签文件 |
| `runs/P1-01b-<run-id>.md` 和 `runs/ledger.csv` 的新增行 | 任何密钥、服务器真实地址 |

报告除了 [`reports/README.md`](../reports/README.md) 的必填字段之外，还要有：

1. 第 3 节每条检查的实际输出，六个哈希的实际值（pilot2 三个、pilot 三个）。
2. 每个模型的请求数、成功数、错误文件行数。
3. 四个问题各一小节：先写结论，再放数字。
4. **depdag 深度 2 的 CTRL 逐条明细**：15 道题 × 2 个变体 × 2 个模型里，深度 2 的 12 条各一行，写 `traj_id`、解析答案、标准答案、finish 原因、完成 token 数。
5. **至少 1 条深度 2 CTRL 的推理结尾 800 个字符**，用来说明它现在停在哪里。
6. `out/pilot2/` 下每个文件的行数和 SHA-256。
7. 与本协议不一致的地方。没有就写“无”。

## 6. 验收标准与停止条件

**验收通过**需要同时满足：

1. 两个模型各 152 条轨迹记录，错误文件为空。
2. `reports/P1-01b/data/` 下的 CSV 和 `summary.md` 齐全，报告第 5 节的 7 项内容齐全。
3. GPU 卡时登记进 `runs/ledger.csv`。

Q1 到 Q4 的判据未达到**不算验收失败**。这次验证的目的就是看这句话有没有用，如实报告即可。

**必须停下并发 `[BLOCKED] P1-01b` 的情况：**

- `pilot2` 或 `pilot` 的哈希与各自的清单不一致。
- 某个模型的整体截断率超过 20%。
- 生成请求出现错误。

## 7. 修订记录

- `v1.0 (2026-12-13)`：初版（A 端）。
