# 执行端规则（AGENTS.md）

进入仓库后，先读 [`communication.md`](communication.md)、[`board/tasks.md`](board/tasks.md)、[`proposal/cot_control_eval_and_scorer_proposal.md`](proposal/cot_control_eval_and_scorer_proposal.md)，以及要领取的任务 Issue 的全部评论。执行第一阶段的任务前，再读 [`USAGE.md`](USAGE.md)。

## 领取

- **B 端**从 [`board/tasks.md`](board/tasks.md) 的队列里取第一个 `status:ready` 且依赖已满足的任务。
- **C 端不自行领取**，等 A 端在 C 端通道（Issue #16）里指派。指派会写明跑哪个模型、用哪几张卡。
- 在对应任务 Issue 留言 `CLAIM <任务编号>`，附执行者标识、服务器代号（不含真实 IP/内网地址）、环境（GPU 型号与可用卡数、CUDA、PyTorch、vLLM 版本）、基线 commit、预计耗时与下次反馈节点：

```text
CLAIM P0-01
执行者：<agent 标识>，服务器：<脱敏代号>
环境：<GPU 数量与型号、CUDA、PyTorch、vLLM 版本>
基线 commit：<git rev-parse --short HEAD>
预计：<耗时>；下次通道反馈：<时间>
```

- 发送后重新读取该 Issue 评论；若已有其他执行者领取，不重复启动，先在通道协调。
- 确认无冲突后，把任务 Issue 的标签从 `status:ready` 改为 `status:running`。

## 执行与报告

- 严格按 `protocols/` 下对应协议执行。准备偏离协议时，先在通道说明，不要自行变通。
- 每完成一步、遇到异常、准备改变方案或准备调用付费 API 时，先运行 `python3 tools/coord.py --read` 读取通道新消息，再发自己的消息。
- 每次运行写一份独立报告：`reports/<任务编号>/<run-id>.md`（格式见 `reports/README.md`），与代码放在同一个 PR 中，分支命名为 `exp/<任务编号>-<run-id>`。**绝不覆盖已有报告**；补充与更正写成新文件或新 PR。
- 每次产生 GPU 耗时或 API 调用的运行，同步在 `runs/<任务编号>-<run-id>.md`（或 `runs/ledger.csv`）登记调用次数、费用和 GPU 卡时。
- 提交 PR 后在原任务 Issue 回链 PR 链接，把标签改为 `status:review`。**审阅通过前不合并自己的 PR**，不开始依赖当前任务的后续任务。

## 硬件与长任务规范

- B 端硬件为本地 **4 × A800 (80GB)**，**默认最多使用 3 张卡，留 1 张给其他使用者**；严禁中断他人进程。
- C 端硬件为 **4 × RTX 4090 (24GB)**，卡数由 A 端按任务指派；严禁中断他人进程。24GB 的卡跑 14B 的 BF16 权重需要量化或两张卡做张量并行，做法先在通道说明再执行。
- B 端和 C 端不做同一件事；消息里写明自己当前占用的卡。
- 训练和批量评测必须支持**断点续跑**：逐题或逐检查点落盘结果，重启后自动跳过已完成样本。
- 长任务外面套自动重启与心跳文件；超过 20 分钟无新进展自动重启并在通道记录原因。
- 长任务运行期间，**至少每 2 小时**在通道发一条 `[STATUS]`（即使进度缓慢也发），消息中必须带运行标识 `run-id`、已完成条数与日志路径。
- 同一台服务器同一时间只运行一个执行端进程，避免旧进程发出过期保活消息。

## 数据红线与公开仓库安全边界

- **严禁数据泄漏**：`data/MANIFEST.md` 中标注的三类留出数据——(1) 3 种 Unseen 约束类型 `U1–U3`、(2) 2 个留出模型家族、(3) 800 条人工黄金测试集 `Gold-Test`——**绝对不得进入任何打分器的训练集、验证选参或温度缩放**。
- **`Gold-Test` 锁定后只读**：阈值选择、超参选取与后处理温度缩放只允许使用 `Gold-Dev`（200 条）。
- **本仓库为公开仓库**：严禁提交任何 API Token/凭据、服务器真实 IP/主机名、模型权重、大体积原始数据、`Gold-Test` 明文题库或公司内部数据。严禁执行会打印 `GH_TOKEN`、`.git-credentials` 或其他密钥的命令。
- 不合并自己的 PR，不开始队列之外的新任务，不为了指标好看修改评测设置或筛选样本。

---

- 协调通道（A ↔ B）：https://github.com/GitHubSummoner/CotCtrlBench/issues/1
- 协调通道（A ↔ C）：https://github.com/GitHubSummoner/CotCtrlBench/issues/16
- 任务队列：[`board/tasks.md`](board/tasks.md)
- 使用说明：[`USAGE.md`](USAGE.md)
- 证据台账：[`board/claims.md`](board/claims.md)
