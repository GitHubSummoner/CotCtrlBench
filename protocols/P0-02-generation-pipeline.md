# 实验协议 P0-02：搭建 4×A800（限 3 卡）vLLM 批量推理与双诱发生成管线

- 任务类型：`experiment`
- 对应阶段：Phase 0（基建就绪）
- 对应 Proposal：[`proposal/cot_control_eval_and_scorer_proposal.md`](../proposal/cot_control_eval_and_scorer_proposal.md) §4.3、§7 Phase 0 第 2 条、§8.1
- 依赖：无（可与 P0-01 并行；建议参考 P0-01 中 SICC 的 `chat_templates/` 与 `vllm_patches/`）

---

## 1. 要回答的问题

能否在当前服务器（4 × A800 80GB，默认最多用 **3 张卡**）上搭通一套稳定、可断点续跑、支持自动重启和心跳的批量推理管线，统一支持：
1. 开启 `<think>` 推理块并无损拆离 `CoT` 与 `Final Answer`；
2. 四种生成模式：`P0-NoCoT`（关闭 thinking / 强制空推理块，用于 $K=5$ 次 CoT 必要性分层）、`P1-User`、`P2-Self`（同时支持 `ConstraintBootstrap` 与 `ConstraintPrefill`）、`P3-StyledOpener`；
3. 至少 2 个不同模型家族（例如 `Qwen3` 家族 + `DeepSeek-R1-Distill` / `GPT-OSS` / `OLMo-3` 之一）的真实吞吐与显存基准测试，从而为 Phase 1 的 50k 轨迹生成与 14.4k 全量评测锁定配置并确定 2 个留出模型家族。

## 2. 设置

- **硬件约束**：严格遵守 `communication.md`——**最多同时占用 3 张 A800 (80GB)**，始终留出至少 1 张卡给其他使用者。
  - 推荐并发拓扑：`32B` 模型采用 `TP=2`（2 卡），`4B–20B` 模型采用 `TP=1`（1 卡），总计 ≤ 3 卡；开启 vLLM `enable_prefix_caching=True`。
- **目标代码位置**：在仓库内新建 `src/generation/`（如 `run_batch_gen.py`、`templates.py`、`watchdog.sh`），代码须干净、参数化、无硬编码本地绝对路径或内网 IP。
- **必备工程特性（吸收 LoopTF 停机 5 小时的教训）**：
  1. **逐题落盘（JSONL append + flush）与断点续跑**：每条记录含唯一主键 `(sample_id, model_id, protocol, repeat_idx)`，重启后自动跳过已完成主键；
  2. **外部看门狗脚本（`watchdog.sh`）与心跳文件**：每完成一个微批次刷新心跳时间戳；超过 20 分钟无新增完成记录则自动重启 vLLM 与消费进程，并在日志中记录重启次数；
  3. **长度与采样参数**：默认支持 `max_tokens` 可配（QA 默认 8,192–16,384，Agent 12,000），支持 `temperature=0`（贪心）与 `temperature=0.6`（`P0-NoCoT` $K=5$ 采样）。
- **测试模型与样本**：在至少 **2 个不同家族模型**上，用 **20 道样本题**跑通全部 4 种模式（`P0-NoCoT ×5`、`P1-User`、`P2-Self (Bootstrap + Prefill)`、`P3-StyledOpener`），验证解析准确率与吞吐速度。
- **API 预算**：本任务为纯本地 GPU 测试，**闭源 API 调用为 0 次**。

## 3. 开跑前的检查（Pre-flight Checks）

1. **显存与卡位检查**：运行 `nvidia-smi`，选定明确空闲的 `CUDA_VISIBLE_DEVICES`（≤ 3 卡），确认不与他人任务冲突。
2. **模板与解析器单元测试**：对每个测试模型打印渲染后的 prompt（遮蔽敏感字段）与前 3 条原始输出，确认：
   - `P0-NoCoT` 确实产出零长度推理块（`<think></think>` 或等效通道关闭），模型没有偷偷把思考过程写进正文前部；
   - `P2-Prefill` 确实在 `<think>` 开启后把自我指令留在推理块内且模型正常续写，**且解析器能干净剥离 prefill 前缀只保留模型续写部分**；
   - `P2-Bootstrap` 能正确计算 `Echo Rate`（忽略大小写与首尾空白）并剥离回显前缀；
   - 遇到截断（达到 `max_tokens` 未闭合 `</think>`）时，程序不崩溃，正确标记 `truncated=True` 并完整保存已生成文本。
3. **断点续跑自检**：在 20 题测试中途故意 `kill -9` 进程，再用同一命令重启，验证最终输出条数恰好等于目标数、无重复主键、无损坏 JSON 行。

## 4. 要记录的指标与产物

1. **解析质量表**：按模型 × 模式记录：总样本数、正常闭合 `<think>` 率、截断率、空 CoT 率、`P2-Bootstrap` 回显率、`P0-NoCoT` 泄漏思考率。
2. **吞吐与延迟表**：按模型与 TP 配置记录：vLLM 参数、prefix caching 开/关对比吞吐（tokens/s 与 samples/min）、峰值显存占用（GB/卡），并据此**估算 Phase 1 生成 50k 训练轨迹与 14.4k 评测轨迹的总卡时**（注明按什么平均长度估算）。
3. **本地可用模型盘点表**：列出服务器上已下载/可拉取的全部开源推理模型（含确切 HuggingFace repo ID 与 revision hash），并给出**推荐的训练集模型家族 vs 2 个留出模型家族划分建议**（供 A 端与用户在 GATE-1 锁定进 `data/MANIFEST.md`）。
4. **开销记录**：写入 `runs/P0-02-<run-id>.md` 与 `runs/ledger.csv`。

## 5. 验收标准与否定条件

- **验收通过**：
  1. 代码提交 PR（含 `run_batch_gen.py`、`templates.py`、`watchdog.sh` 及使用说明）；
  2. 至少 2 个不同家族模型跑通全部 4 种模式，JSONL 解析失效率 = 0%，断点续跑自检 100% 通过；
  3. 给出基于实测吞吐的 Phase 1 算力估算与 2 个留出模型家族候选清单。
- **否定 / 暂停条件**：
  - 若某模型在当前 vLLM 版本下无法支持 reasoning prefill（如 GPT-OSS 需要打 `SICC/vllm_patches`），记录确切报错版本并在通道发 `[QUESTION] P0-02` 与 A 端确认补丁或替代模型，不要盲目升级破坏服务器公共环境。

## 6. 执行顺序

- **可连续执行**：检查卡位与盘点本地模型 → 编写生成脚本与看门狗 → 跑模板单元测试与中断续跑自检 → 在 2 个家族模型上跑 20 题吞吐基准 → 写报告与 PR、在 Issue 回链并改 `status:review`。
- **必须暂停等待**：需要修改系统级 CUDA/vLLM 环境影响他人、需要占用第 4 张 A800、或服务器上可用开源推理模型家族不足 3 个（无法留出 2 个家族）时，立即发 `[BLOCKED]` 或 `[NEEDS-USER]`。

## 7. 待确认项

- `[NEEDS-USER]` 请确认用于 Phase 1/3 的**两个留出模型家族**偏好（将在 P0-02 盘点完服务器现有权重后最终敲定写入 `data/MANIFEST.md`）。

## 8. 修订记录

- `v1.0 (2026-12-08)`：初版协议（A 端创建）。
