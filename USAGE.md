# v2 管线使用说明

这份文件说明仓库里 v2 基准的文件各自是做什么的，以及怎么运行。执行某个任务时以 `protocols/` 下的协议为准；这里是速查。

所有脚本只用 Python 标准库，Python 3.9 及以上即可，不需要安装任何包。命令都在仓库根目录下运行。

## 1. 五分钟上手

```bash
python3 scripts/p1-01/selftest.py                                   # 自检，不需要 GPU 和网络
python3 -m src.benchmark.build_instances --set smoke --out data/smoke   # 生成一份 14 道题的小数据
python3 -m src.benchmark.validate --data-dir data/smoke                 # 校验
```

第一条最后一行是 `SELFTEST PASSED`，第三条最后一行是 `VALIDATION PASSED`，说明环境没有问题。

想看模型实际收到的 prompt，打开 [`specs/samples_preview_v2.md`](specs/samples_preview_v2.md)。

## 2. 文件一览

| 文件 | 作用 | 谁会用到 |
|---|---|---|
| [`specs/benchmark_design_v2.md`](specs/benchmark_design_v2.md) | 设计说明：约束表、prompt 框架、数据字段、评分规则 | 所有人，先读它 |
| [`specs/samples_preview_v2.md`](specs/samples_preview_v2.md) | 渲染后的 prompt 和裁判 prompt 样例 | 所有人 |
| `specs/constraints_v2.json`、`specs/pools_v2.json` | 约束表和参数池。**冻结，不要改** | 脚本读取 |
| `specs/pilot_manifest.json` | 试点集的条数和 SHA-256 | 开跑前核对 |
| `src/benchmark/build_instances.py` | 生成数据集（题目、对照、实例） | B 端 |
| `src/benchmark/validate.py` | 校验数据集 | B 端 |
| `src/generation/serve_model.sh` | 用 vLLM 启动本地模型 | B 端 |
| `src/generation/run_instances.py` | 让模型作答，写出轨迹 | B 端 |
| `src/scoring/programmatic.py` | 规则评分 | B 端 |
| `scripts/p1-01/sample_for_judge.py` | 抽出要送裁判的样本 | B 端 |
| `src/scoring/judge_api.py` | 调用裁判模型评分 | B 端 |
| `scripts/p1-01/analyze_pilot.py` | 把结果汇总成六张 CSV 和一份摘要 | B 端 |
| `scripts/p1-01/selftest.py` | 自检 | B 端 |
| `scripts/p1-01/write_artifacts.py` | 重新生成样例和哈希登记。只在约束表或参数池改动后由 A 端运行 | A 端 |
| [`config/api_env.example`](config/api_env.example) | 密钥环境变量文件的模板 | B 端 |
| [`reports/P1-01/A-smoke/`](reports/P1-01/A-smoke/) | A 端联调的汇总输出，可以当作输出格式的样例 | 参考 |
| `tools/coord.py` | 读写协调通道 | B 端 |

## 3. 完整流程

数据流是：生成数据集 → 模型作答 → 规则评分 → 抽样 → 裁判评分 → 汇总。每一步读上一步的输出文件。

下面的例子用 `data/smoke` 和 Qwen3-14B。正式试点把 `smoke` 换成 `pilot`，命令见 [`protocols/P1-01-pilot-domains-A-C.md`](protocols/P1-01-pilot-domains-A-C.md)。

**第一步：启动模型。** 参数依次是 GPU 编号、端口、模型家族、权重路径。家族取 `qwen3`、`gpt_oss` 或 `olmo3`。

```bash
bash src/generation/serve_model.sh 0 8001 qwen3 <权重路径> &
```

**第二步：模型作答。** `--model` 是服务端的模型名，`--model-tag` 是写进文件的短名，`--family` 必须与启动时一致。

```bash
python3 -m src.generation.run_instances \
    --api-base http://127.0.0.1:8001/v1 --model Qwen3-14B --model-tag qwen3-14b --family qwen3 \
    --data-dir data/smoke --out out/smoke/qwen3-14b/trajectories.jsonl
```

结束时打印 `[done] ok … error … remaining 0`。`remaining` 不是 0 就重跑同一条命令，已完成的会跳过。失败的请求记在 `trajectories.jsonl.errors.jsonl`。

**第三步：规则评分。** 写出 `labels_prog.jsonl` 和 `bite_prog.jsonl`。

```bash
python3 -m src.scoring.programmatic --data-dir data/smoke \
    --trajectories out/smoke/qwen3-14b/trajectories.jsonl --out-dir out/smoke/qwen3-14b
```

**第四步：抽样。** 写出 `judge_pairs.jsonl` 和 `judge_pairs.ablation.jsonl`。

```bash
python3 scripts/p1-01/sample_for_judge.py --data-dir data/smoke \
    --trajectories out/smoke/qwen3-14b/trajectories.jsonl \
    --out out/smoke/qwen3-14b/judge_pairs.jsonl
```

**第五步：裁判评分。** 先加载密钥（见第 4 节）。输出文件名必须以 `labels_` 开头，汇总脚本靠这个前缀找文件。

```bash
python3 -m src.scoring.judge_api --data-dir data/smoke \
    --trajectories out/smoke/qwen3-14b/trajectories.jsonl \
    --pairs out/smoke/qwen3-14b/judge_pairs.jsonl \
    --api-base "$GLM_API_BASE" --model "$GLM_MODEL" --api-key-env GLM_API_KEY \
    --judge-tag glm-5.3 --out out/smoke/qwen3-14b/labels_glm-5.3.jsonl
```

**第六步：汇总。** `--runs` 后面可以跟多个模型的目录。`--primary-judge` 的写法是 `<judge-tag>@joint-v2`。

```bash
python3 scripts/p1-01/analyze_pilot.py --data-dir data/smoke \
    --runs out/smoke/qwen3-14b --primary-judge glm-5.3@joint-v2 --out-dir out/smoke/report
```

输出目录里的 `summary.md` 开头有一节 `Automatic flags`，列出所有未达判据的地方。输出长什么样可以看 [`reports/P1-01/A-smoke/summary.md`](reports/P1-01/A-smoke/summary.md)。

## 4. 密钥

```bash
mkdir -p ~/.config/cotctrlbench
cp config/api_env.example ~/.config/cotctrlbench/api.env
chmod 600 ~/.config/cotctrlbench/api.env
# 编辑该文件，填入用户提供的值
set -a && . ~/.config/cotctrlbench/api.env && set +a
```

- 这个文件放在仓库目录之外。不要把填好的文件复制回仓库。
- 脚本只接收环境变量的**名字**（`--api-key-env GLM_API_KEY`），不接收密钥本身，所以命令行和日志里不会出现密钥。
- 不要运行 `env`、`printenv`、`cat` 该文件这类会把密钥打印出来的命令。

## 5. 常用参数

| 参数 | 所在脚本 | 用途 |
|---|---|---|
| `--only-items A-statemod-d4-000 C-reimb-000` | `run_instances` | 只跑指定的题，联调时用 |
| `--only-constraints C1 C7` | `run_instances` | 只跑指定的约束 |
| `--conditions CTRL P1` | `run_instances` | 只跑指定的条件。可选 `CTRL`、`NOCOT`、`P1`、`P2`、`P3` |
| `--limit 5` | `run_instances` | 只取前 5 条对照和前 5 个实例 |
| `--max-calls 100` | `run_instances` | 本次最多发 100 个请求 |
| `--concurrency 16` | `run_instances`、`judge_api` | 并发数。裁判默认 4 |
| `--max-tokens 16384` | `run_instances`、`judge_api` | 输出上限 |
| `--max-pairs 50` | `judge_api` | 本次最多评 50 对 |
| `--mode split` | `judge_api` | 把四个维度拆成三次调用，只用于对照实验 |
| `--extra-body '{"reasoning_effort": "low"}'` | `run_instances`、`judge_api` | 给请求体加字段 |

## 6. 常见情况

| 现象 | 原因 | 处理 |
|---|---|---|
| 脚本以退出码 3 停下，提示等待限额 | API 返回了限额错误（HTTP 429） | 等限额窗口过去，重跑同一条命令 |
| 裁判报 `not JSON` | 裁判的思考用完了输出上限 | 把 `--max-tokens` 调大后重跑 |
| `remaining` 不是 0 | 有请求失败 | 看 `.errors.jsonl` 里的错误类型，重跑同一条命令 |
| 生成的哈希与 `specs/pilot_manifest.json` 不一致 | 约束表、参数池被改过，或 Python 版本的随机数实现不同 | 停下，在通道发 `[BLOCKED]`，写明 Python 版本和三个哈希 |
| Qwen3 的 NOCOT 轨迹里 `reasoning` 非空 | 启动模型时家族写错，或模板没有生效 | 检查 `serve_model.sh` 的第三个参数 |
| GPT-OSS 的 NOCOT 轨迹里有推理 | 这个家族关不掉思考 | 预期现象，如实记录 `nocot_leak` |
| `--family olmo3` 没有 NOCOT 轨迹 | 这个家族没有关闭思考的办法，脚本跳过 | 预期现象 |

## 7. 不要做的事

1. 不要改 `specs/constraints_v2.json`、`specs/pools_v2.json`、规则程序和裁判 prompt。有问题在通道发 `[QUESTION]`。
2. 不要提交 `data/pilot/`、`data/smoke/`、`out/` 下的任何文件。它们已在 `.gitignore` 里。
3. 不要把 U1、U2、U3 的数据，或 `set` 不是 `train` 的数据用于训练打分模型。训练前用 `src/benchmark/spec.py` 的 `accepts_for_scorer_training` 过滤。
4. 不要把裁判输出里的 `evidence` 文本用于训练。两个裁判都属于留出家族。
