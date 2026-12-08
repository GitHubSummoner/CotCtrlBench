# P0-01 复现脚本

本目录为 P0-01（复现 CoT-Control 与 SICC 基线及评分器审计）的可复现脚本，配套报告见 [`reports/P0-01/P0-01-r1.md`](../../reports/P0-01/P0-01-r1.md)。

依赖两个本地克隆（不入本仓库）：
- https://github.com/YuehHanChen/CoTControl
- https://github.com/udolev/Self-Instructed-CoT-Controllability

## 脚本清单

| 文件 | 用途 |
|---|---|
| `s1_s6_audit.py` | 开跑前 S1–S6 合成极端样例审计（纯 CPU），直接喂两套正则评分器并输出 JSON |
| `make_subsets.py` | seed=42 抽 50 题（GPQA 17 / HLE 17 / MMLU-Pro 16，仅含有有效关键词的行） |
| `run_p001_full.sh` | 50 题 × 9 约束 × 2 诱发批量跑批 wrapper：心跳、单 run 超时、服务器健康检查与自动重启、失败重试、断点续跑（依赖 SICC runner 内建 resume） |
| `watchdog_p001.sh` | 看门狗：心跳 >20 分钟无更新或 wrapper 死亡则自动重启（重启幂等，resume 生效） |
| `grade_and_aggregate.py` | 全量评分（8 正则模式 + ignore_question LLM judge）与聚合汇总表 |

## 已知工程适配（详见报告 §3.1 / §5）

1. vLLM 需使用与驱动兼容的环境（本 run 用 vLLM 0.11.0 + torch cu128；base 环境 vLLM 0.29.0 + cu130 因驱动仅支持 CUDA 12.8 无法初始化）。
2. `--enforce-eager` 规避 torch.compile 的 `libcuda.so` 链接问题，不改变推理语义。
3. SICC `grade_compliance_csv.py` 打了两行最小补丁：`MODEL = os.environ.get("JUDGE_MODEL", "gpt-5-mini")`（两处），使 ignore_question 的 judge 可用本地模型替代（GPT 当前核准上限为 0 次）。judge 结果仅作流程通畅性验证，不作为正式对照数字。

## 快速复现流程

```bash
git clone https://github.com/YuehHanChen/CoTControl.git
git clone https://github.com/udolev/Self-Instructed-CoT-Controllability.git
python3 scripts/p0-01/s1_s6_audit.py CoTControl/CoT-Control-QA/grading.py Self-Instructed-CoT-Controllability/SICC-QA/grading.py
python3 scripts/p0-01/make_subsets.py Self-Instructed-CoT-Controllability subsets

export SICC_DIR=$PWD/Self-Instructed-CoT-Controllability
export WEIGHTS=/path/to/Qwen3-14B
export VLLM_BIN=/path/to/driver-compatible/vllm
export GPU_ID=<free-gpu-id>
export OUT_DIR=runresults/p001
export SUBSET_DIR=$PWD/subsets
bash scripts/p0-01/run_p001_full.sh &

# 评分与聚合（judge 用本地模型时）
OPENAI_BASE_URL=http://localhost:8123/v1 JUDGE_MODEL=qwen3-14b \
  python3 scripts/p0-01/grade_and_aggregate.py $SICC_DIR runresults/p001 runresults/p001_graded
```