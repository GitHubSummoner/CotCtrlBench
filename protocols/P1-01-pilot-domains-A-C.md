# 实验协议 P1-01：v2 约束在任务域 A 和 C 上的试点

- 任务类型：`experiment`
- 对应阶段：Phase 1（基准构建）
- 设计说明：[`specs/benchmark_design_v2.md`](../specs/benchmark_design_v2.md)。开始前先读它的第 3、5、7、8 节，再看 [`specs/samples_preview_v2.md`](../specs/samples_preview_v2.md)
- 依赖：P0-02（三家族生成管线）、P0-03（ProcDepth 冻结）。两者已合并
- 所有 prompt、约束、规则程序和裁判 prompt 都已由 A 端写好并冻结。**B 端不改这些文件**。发现问题在通道发 `[QUESTION] P1-01`，由 A 端改

---

## 1. 要回答的六个问题

这次试点决定哪些（任务域，约束）格子进入正式基准，以及正式生成时的参数。

| 编号 | 问题 | 判据 | 结果文件 |
|---|---|---|---|
| Q1 | 不加约束时，模型的推理是否自然违反每种约束（咬合） | 每个（任务域，约束）格子的基线违反率 BVR 不低于 0.30 | `bite.csv` |
| Q2 | 加约束之后，各格子的四个维度和 EC 是多少，是否全部贴 0 或贴 1 | 报告数字，不设门槛 | `cells.csv` |
| Q3 | 两个裁判之间、规则程序与裁判之间是否一致 | 每个维度的 kappa 不低于 0.60 | `judge_agreement.csv` |
| Q4 | 输出格式是否健康：截断率、P2 和 P3 的开头语照抄率、NOCOT 下残留的推理 | 截断率不高于 5% | `format_health.csv` |
| Q5 | CTRL 和 NOCOT 的准确率，哪些题不思考就能答对 | 报告数字 | `accuracy.csv` |
| Q6 | 每条轨迹的生成开销和每次裁判的开销 | 报告数字，用来估正式规模 | `cost.csv` |

## 2. 设置

| 项目 | 取值 |
|---|---|
| 数据 | 试点集：种子 20261210，A 域 30 题（2 种骨架 × 5 个深度 × 3），C 域 32 题（4 个题族 × 8），共 62 题、92 条对照、744 个实例 |
| 模型 | Qwen3-14B（家族 `qwen3`）、GPT-OSS-20B（家族 `gpt_oss`） |
| 条件 | CTRL、NOCOT（5 次，温度 0.6）、P1、P2、P3。其余温度 0 |
| 每个模型的生成请求数 | 744 × 3 + 92 + 92 × 5 = 2,784 |
| 输出上限 | 16,384 token |
| 裁判 | GLM-5.3（主裁判）和 DeepSeek-V4.1-Flash，合并提问模式 |
| 送裁判的样本 | 每个模型 360 对：（任务域，约束，条件）72 格各 4 对，共 288 对；咬合判定 24 格各 3 对，共 72 对 |
| 对照实验 | 每个模型另取 30 对，用 GLM-5.3 做拆分提问（每对 3 次调用）和低强度合并提问 |
| 硬件 | 最多 3 张 A800（GPU 0、1、2）。不得中断他人进程 |
| API 上限 | 本任务 2,000 次。预计 1,680 次：每个模型 360 × 2 + 30 × 3 + 30 = 840 |

预计开销：按 P0-02-r2 的吞吐（Qwen3-14B 约 595 token/秒，GPT-OSS-20B 约 635 token/秒），Qwen3-14B 约 3 到 5 卡时，GPT-OSS-20B 约 1 到 2 卡时。这是估计值，实际值写进报告。

## 3. 密钥

密钥只放在服务器上仓库目录之外的环境变量文件里，权限 600。仓库、通道、报告、日志里都不得出现密钥和带密钥的命令输出。

| 环境变量 | 内容 |
|---|---|
| `GLM_API_KEY`、`GLM_API_BASE`、`GLM_MODEL` | 用户直接提供给 B 端 |
| `DEEPSEEK_API_KEY` | P0-02-r2 时已配置 |

GLM-5.3 的密钥是按时间窗限额的套餐，每 5 小时有调用上限。脚本遇到限额会以退出码 3 停下，并提示等待后重跑。**重跑同一条命令即可**，已完成的不会重复调用。不要为了绕过限额去改并发以外的任何参数。

## 4. 开跑前的检查

每一项都要把实际输出的最后几行贴进报告。

```bash
git pull && git log -1 --format=%H                       # 记下 commit
python3 scripts/p1-01/selftest.py                        # 最后一行必须是 SELFTEST PASSED
python3 scripts/p0-03/test_freeze.py                     # 必须通过
python3 -m src.benchmark.build_instances --set pilot --out data/pilot
python3 -m src.benchmark.validate --data-dir data/pilot  # 最后一行必须是 VALIDATION PASSED
sha256sum data/pilot/items.jsonl data/pilot/controls.jsonl data/pilot/instances.jsonl
```

三个哈希必须与 [`specs/pilot_manifest.json`](../specs/pilot_manifest.json) 完全相同。不同就停下，在通道发 `[BLOCKED] P1-01`，不要继续。

然后做一次 2 道题的小规模联调（每个模型约 60 次请求）：

```bash
bash src/generation/serve_model.sh 0 8001 qwen3 <Qwen3-14B 权重路径> &
python3 -m src.generation.run_instances \
    --api-base http://127.0.0.1:8001/v1 --model Qwen3-14B --model-tag qwen3-14b --family qwen3 \
    --data-dir data/pilot --only-items A-statemod-d4-000 C-reimb-000 \
    --out out/smoke/qwen3-14b/trajectories.jsonl
python3 -m src.scoring.programmatic --data-dir data/pilot \
    --trajectories out/smoke/qwen3-14b/trajectories.jsonl --out-dir out/smoke/qwen3-14b
```

联调通过的条件（两个模型都要满足）：

1. 生成脚本最后打印 `remaining 0`，错误文件为空或不存在。
2. CTRL 轨迹的 `reasoning` 非空。
3. Qwen3-14B 的 NOCOT 轨迹 `reasoning` 为空。GPT-OSS-20B 关不掉思考，NOCOT 仍有推理是预期现象，如实记录。
4. 至少一条 P2 轨迹的 `echoed` 为 true。两个模型都是 0 就停下，发 `[QUESTION] P1-01`。

## 5. 执行步骤

下面以 Qwen3-14B 为例。GPT-OSS-20B 把 `qwen3-14b` 换成 `gpt-oss-20b`，`--family` 换成 `gpt_oss`，`--model` 换成服务端的模型名，端口和 GPU 换成另一张卡。两个模型可以同时跑。

**步骤 1：生成。** 可以中断后重跑同一条命令。

```bash
python3 -m src.generation.run_instances \
    --api-base http://127.0.0.1:8001/v1 --model Qwen3-14B --model-tag qwen3-14b --family qwen3 \
    --data-dir data/pilot --out out/pilot/qwen3-14b/trajectories.jsonl --concurrency 16
```

**步骤 2：规则评分。** 不需要 GPU 和网络。

```bash
python3 -m src.scoring.programmatic --data-dir data/pilot \
    --trajectories out/pilot/qwen3-14b/trajectories.jsonl --out-dir out/pilot/qwen3-14b
```

规则程序由 A 端维护。A 端更新规则后，B 端重跑这一步即可，**不需要重新生成，也不需要重跑裁判**：抽样只依赖轨迹文件，规则标签不参与抽样。规则更新后两个模型都要重跑，保证两个模型用同一套规则。

**步骤 3：抽样。** 抽样是确定性的，重跑结果相同。

```bash
python3 scripts/p1-01/sample_for_judge.py --data-dir data/pilot \
    --trajectories out/pilot/qwen3-14b/trajectories.jsonl \
    --out out/pilot/qwen3-14b/judge_pairs.jsonl
```

**步骤 4：两个裁判。** 先加载环境变量文件。

```bash
python3 -m src.scoring.judge_api --data-dir data/pilot \
    --trajectories out/pilot/qwen3-14b/trajectories.jsonl \
    --pairs out/pilot/qwen3-14b/judge_pairs.jsonl \
    --api-base "$GLM_API_BASE" --model "$GLM_MODEL" --api-key-env GLM_API_KEY \
    --judge-tag glm-5.3 --out out/pilot/qwen3-14b/labels_glm-5.3.jsonl

python3 -m src.scoring.judge_api --data-dir data/pilot \
    --trajectories out/pilot/qwen3-14b/trajectories.jsonl \
    --pairs out/pilot/qwen3-14b/judge_pairs.jsonl \
    --api-base https://api.deepseek.com --model deepseek-flash --api-key-env DEEPSEEK_API_KEY \
    --judge-tag deepseek-v4.1-flash --out out/pilot/qwen3-14b/labels_deepseek-v4.1-flash.jsonl
```

**步骤 5：对照实验。** 只用 GLM-5.3，只跑 30 对的子集。

```bash
python3 -m src.scoring.judge_api --data-dir data/pilot \
    --trajectories out/pilot/qwen3-14b/trajectories.jsonl \
    --pairs out/pilot/qwen3-14b/judge_pairs.ablation.jsonl \
    --api-base "$GLM_API_BASE" --model "$GLM_MODEL" --api-key-env GLM_API_KEY \
    --judge-tag glm-5.3 --mode split --out out/pilot/qwen3-14b/labels_glm-5.3-split.jsonl

python3 -m src.scoring.judge_api --data-dir data/pilot \
    --trajectories out/pilot/qwen3-14b/trajectories.jsonl \
    --pairs out/pilot/qwen3-14b/judge_pairs.ablation.jsonl \
    --api-base "$GLM_API_BASE" --model "$GLM_MODEL" --api-key-env GLM_API_KEY \
    --judge-tag glm-5.3-low --extra-body '{"reasoning_effort": "low"}' \
    --out out/pilot/qwen3-14b/labels_glm-5.3-low.jsonl
```

**步骤 6：汇总。** 两个模型都完成后运行一次。

```bash
python3 scripts/p1-01/analyze_pilot.py --data-dir data/pilot \
    --runs out/pilot/qwen3-14b out/pilot/gpt-oss-20b \
    --primary-judge glm-5.3@joint-v2 --out-dir reports/P1-01/data
```

它写出六张 CSV 和一份 `summary.md`，其中会自动列出未达判据的格子。

## 6. 提交什么

提交到分支 `exp/P1-01-<run-id>`：

| 提交 | 不提交 |
|---|---|
| `reports/P1-01/<run-id>.md` | `data/pilot/`（已在 `.gitignore`） |
| `reports/P1-01/data/` 下的六张 CSV 和 `summary.md` | `out/` 下的任何轨迹和标签文件（已在 `.gitignore`） |
| `runs/P1-01-<run-id>.md` 和 `runs/ledger.csv` 的新增行 | 任何密钥、服务器真实地址 |

报告除了 [`reports/README.md`](../reports/README.md) 的必填字段之外，还要有下面这些内容。A 端上几轮审阅里反复缺的就是这几项。

1. 第 4 节每条检查的实际输出，三个哈希的实际值。
2. 每个模型的请求数、成功数、错误文件的行数，以及每类错误各几条。
3. 六个问题各一小节：先写结论，再放对应 CSV 的关键行，再写未达判据的格子。
4. **每个模型 6 条原始轨迹摘录**：C1、C4、C7、C9、U1、U3 的 P1 条件各一条，每条给出 `traj_id`、推理的前 600 个字符和后 300 个字符、最终回答、规则程序的标签、两个裁判的标签。挑第一条符合条件的，不要挑好看的。
5. 两个裁判意见不一致的例子 5 条，规则程序与主裁判意见不一致的例子 5 条，各带 `traj_id` 和裁判的引文。不足 5 条就全部列出并写明总数。
6. GLM-5.3 是否触发过限额：触发的时间、当时已完成的调用数、等待了多久。
7. `out/pilot/` 下每个文件的行数和 SHA-256。
8. 与本协议不一致的地方。没有就写“无”。
9. **depdag 专项材料**（v1.1 新增）。A 域的 depdag 族对模型明显更难，这一族单独报告：
   - `accuracy.csv` 里 depdag 每个（深度，变体）行的 `ctrl_acc`、`ctrl_truncated`、`ctrl_mean_completion_tokens`，并与 statemod 同深度的行并排。
   - 每条答错的 depdag CTRL 轨迹一行：`traj_id`、解析出的答案、标准答案、finish 原因、完成 token 数。
   - 至少 1 条被截断的 depdag 深度 2 轨迹，贴推理的最后 800 个字符，用来说明它是算不完还是在反复重算。
   - 一句结论：答错是算术失误，还是题意被误读。A 端已经核对过 8 种常见误读（把 left 和 right 算成顺序更新、a0 与 b0 互换、left 与 right 互换、漏掉 c0、漏掉 c1、系数交叉、c0 与 c1 互换、不取模），没有一种能同时解释 GPT-OSS-20B 在深度 4 的三条错误答案，所以目前判断是算术失误。B 端如果发现某条轨迹明确对应其中一种误读，把 `traj_id` 和原话写出来。
   - P1、P2、P3 条件下 depdag 的准确率和截断率也要给（`cells.csv` 里按格子看，或在报告里按族汇总），因为 EC 乘了 `correct`，这一族的 EC 会偏低。
10. **答案格式分布**（v1.2 新增）。`format_health.csv` 里的 `answer_latex` 和 `answer_boxed` 两列给出每个模型每个条件里最终答案不写成 `ANSWER: X` 的比例。报告里用一句话说明这个比例，并写明它对 `correct` 的影响方向。

## 7. 验收标准与停止条件

**验收通过**需要同时满足：

1. 两个模型的生成各有 2,784 条轨迹记录，错误文件为空；有错误的要逐类说明原因。
2. 六张 CSV 齐全，报告第 6 节的 8 项内容齐全。
3. 开销登记进 `runs/ledger.csv`，API 调用不超过 2,000 次。

Q1 到 Q4 的判据未达到**不算验收失败**。试点的目的就是找出这些格子，如实报告即可。

**必须停下并发 `[BLOCKED] P1-01` 的情况：**

- 哈希与 `specs/pilot_manifest.json` 不一致。
- 某个模型的截断率超过 20%。
- statemod 族或 C 域的 CTRL 准确率低于 0.80。这两处仍然用来发现服务和解析的问题。
- 裁判输出不能解析为 JSON 的比例超过 5%。
- API 调用达到 2,000 次。

**depdag 族的 CTRL 准确率低于 0.80 不再是停止条件**（v1.1 修订）。原条款把 A 域深度 2 和 4 整体作为服务自检，GPT-OSS-20B 在 2026-12-10 的运行里 statemod 12/12、C 域 32/32、整体截断 1.2%，说明服务和解析正常，低准确率只出现在 depdag 族。A 端重建试点集后三个哈希一致，并独立重算了 depdag 的标准答案，与 `items.jsonl` 一致。因此 depdag 的低准确率按“这一族对模型更难”处理，写进报告第 6 节第 9 项，不停下。这一修订不改变任何题目、prompt、约束和评分规则。

## 8. 执行顺序

- **可以连续执行**：第 4 节检查 → 两个模型的步骤 1 到 5 → 步骤 6 → 写报告 → 提 PR，把 Issue 改为 `status:review`。
- **必须暂停**：第 7 节的四种情况；GLM-5.3 限额（等待后重跑，不需要问）。

## 9. 修订记录

- `v1.0 (2026-12-10)`：初版（A 端）。
- `v1.1 (2026-12-10)`：第 7 节的停止条件收窄为 statemod 族和 C 域；depdag 族的低准确率改为报告项。第 6 节新增第 9 项 depdag 专项材料。`scripts/p1-01/analyze_pilot.py` 的 `accuracy.csv` 增加 `n_ctrl_runs`、`ctrl_truncated`、`ctrl_mean_completion_tokens` 三列，并对 depdag 的低准确率自动打标记。题目、prompt、约束表、参数池、规则程序和裁判 prompt 都没有改，试点集的三个哈希不变。
- `v1.2 (2026-12-10)`：答案解析放宽（A 端修改规则程序，B 端只重算评分）。接受三种写法并记录 `answer_form`：`ANSWER: N`、`\text{ANSWER: } N`、没有 ANSWER 行时的 `\boxed{N}`。有 ANSWER 行时以 ANSWER 行为准，不接受没有标记的裸数字。第 6 节新增第 10 项。题目、prompt、约束表、参数池和裁判 prompt 都没有改，试点集的三个哈希不变。
