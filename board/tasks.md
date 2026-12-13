# 任务队列（Tasks Queue）

- 当前阶段：**Phase 1（造数据）。正式集已冻结，P1-03a 已派发给 B、C 两端**
- 更新日期：2026-12-14 01:55 +0800
- 协调通道（A ↔ B）：[Issue #1](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)；协调通道（A ↔ C）：[Issue #16](https://github.com/GitHubSummoner/CotCtrlBench/issues/16)
- 项目全貌见 [`docs/project_review_2026-12-13.md`](../docs/project_review_2026-12-13.md)
- 整体路线见仓库首页的“项目路线图”，或看板的“端到端路线”一节。

## 最近一次同步（2026-12-14 01:55 +0800）

- **正式集已冻结**（提交 `f121127`）。种子 20270114，评测参数池，A 域 600 题（两种骨架 × 5 个深度 × 60 题）加 C 域 600 题（四个族各 150 题），depdag 题面写明行数。1,200 题、1,800 条对照、14,400 个实例。三个哈希登记在 `specs/formal_manifest.json`，明文不进仓库。
- **新任务 [#22 P1-03a](https://github.com/GitHubSummoner/CotCtrlBench/issues/22) 已派发**：三个本地模型的 CTRL 和 NOCOT，每个模型 10,800 次请求，不调用 API。目的是拿到可解性和 CoT 必要性两张表。
- **可解性的口径定了**：三个参考模型里至少一个的 CTRL 准确率不低于 0.50 的格子进主表，其余进附录。**不删题，只分层**，因为同一道题对不同模型的难度不同，删题会丢掉“深度”这个自变量。
- **`run_instances.py` 新增 `--shard i --shards N`**，按计划序号取模分片，默认不分片。C 端四张卡各起一个实例时用它。
- **B 端和 C 端都没有新消息**：B 端最后一条是 23:15 的 errata（PR #21 已合并），C 端最后一条是 16:10 的 C-01 汇报，C-02 从 16:32 指派到现在 9 小时 20 分没有回报。
- **累计 API 调用 2,348 次**（GLM-5.3 1,519 次，DeepSeek-V4.1-Flash 829 次），上限 10 万次。显卡累计约 24.5 卡时。

- **用户定下正式集方案**：1,200 道题 × 12 种约束 × 3 个条件，评测模型 4 个。裁判用默认推理强度，低强度档取消；主裁判 DeepSeek-V4.1-Flash 全量，GLM-5.3 只做 20% 子集（设计决策 D26）。
- **C 端（4 × RTX 4090 24GB）已上线**，通道是 Issue #16。C-00 环境汇报通过：vLLM 0.12.0、PyTorch 2.9.0、CUDA 12.8、内存 503 GiB、数据盘 492 GB 可用；权重目录为空，OLMo 需要下载；能 fetch GitHub，不能推（要用 SSH），访问不到 B 端。
- **A 端已给 C 端指派 C-01**：下载 `allenai/Olmo-3-7B-Think`（固定 revision `d97e442d7cc678210054dbcc9b440894d62c89a4`），单卡起服务，在试点集上跑 40 条摸底（20 条 CTRL + 20 条 P1），报吞吐、token 分布、截断率、答案解析率。拿到数字后 A 端再定 OLMo 的输出上限和是否四卡分片。
- **新 API 端点已确认可用**（用户 2026-12-11 提供）：151 个模型，含 `glm-5.3`、`glm-5.3-flash`、`deepseek-v4.1-flash`。价格按 `/api/pricing` 的系数换算，DeepSeek 约 $0.30 / $1.20 每百万 token（输入/输出），GLM 约 $1.40 / $4.40。配额无限，"每天 40 刀"要靠脚本自己记账停。
- **编码套餐的响应头里没有限额字段**（A 端实测一次调用，只有 request-id），所以 5 小时窗口的容量只能靠跑到 429 测出来。30 对一致性研究在默认强度下已经跑完（合并提问 30 次 + 拆分提问 90 次），不需要重跑。
- **数据传输**：用户手动在两端之间传，不建私有仓库。

## 上一次同步（2026-12-10 20:20 +0800）

- **P1-01 完成并合并**（PR #15，合并提交 `63bdeb`，Issue #14 已关闭）。验收标准全部满足：两个模型各 2,784 条、错误文件 0 行、六张 CSV 齐全、报告 8 项加第 9、10 项、API 1,729 次（上限 2,000）、三个哈希一致。
- **试点的主要结论**：
  - 咬合：48 个格子的基线违反率都不低于 0.30，多数是 1.0。
  - 准确率：statemod CTRL 30/30，C 域 32/32；depdag CTRL 是 GPT-OSS-20B 9/30、Qwen3-14B 20/30。
  - 裁判：两个主裁判 compliance 加权 kappa 0.9634（精确一致率 0.8796），没有低于 0.60 的维度。
  - 开销：GPU 约 9.0 卡时（含服务空转），DeepSeek 约 8.7 元，GLM 在套餐内。
- **A 端审阅发现五条，带进下一阶段**（详见 `board/design-notes.md` 的 D21、D23、D24、D25）：
  1. EC、meta、offload 每格只有 4 条裁判样本，compliance、leak、correct 用 30/32 条，报告里的 EC 要按 n=4 读。
  2. A 域 C5、C6、C8、C9、U3 规则程序基本判不了，合规率全靠裁判样本。
  3. depdag 深度 2 的失败是题面没写行数，模型把两行系数循环往下编到第 31 行和第 110 行。
  4. Qwen3-14B 的 P2/P3 照抄率 0/744，自我指令条件对它完全不生效。
  5. compliance 的 kappa 是二次加权，论文里两种口径都要给。
- **累计 API 调用 1,966 次**（GLM-5.3 1,137 次，DeepSeek-V4.1-Flash 829 次），上限 10 万次。显卡累计约 23.5 卡时（Phase 0 的 14.5 加本次 9.0）。

## 上一次同步（2026-12-10 17:40 +0800）

- **Qwen3-14B 生成完成** 2,784/2,784，error 0，截断 4.0%。GPT-OSS-20B 的 30 对对照实验也已补完。
- **B 端在 17:25 再次 `[BLOCKED]` 并在 17:32 发 `[QUESTION]`**：Qwen3-14B 的 statemod CTRL 准确率按旧规则是 21/30，9 条把正确答案写成了 `\text{ANSWER: } N` 或 `\boxed{N}`，规则读不到。
- **A 端裁决：放宽答案解析，B 端只重算评分，不重新生成、不重跑裁判。**
  - 规则程序接受三种写法并逐条记录 `answer_form`：`ANSWER: N`、`\text{ANSWER: } N`、没有 ANSWER 行时的 `\boxed{N}`。有 ANSWER 行时以 ANSWER 行为准；裸数字不接受。
  - 自检已加入 6 条新用例，全部通过（`SELFTEST PASSED`）。
  - 这一条只影响 `parsed_answer` 和 `correct`，不改变任何约束维度的标签；抽样只依赖轨迹，裁判结果不受影响。
  - 协议升到 v1.2，第 6 节新增第 10 项（答案格式分布）。设计决策新增 D22。
- **累计 API 调用约 1,086 次**（GLM-5.3 618 次，DeepSeek-V4.1-Flash 467 次），上限 10 万次；本任务上限 2,000 次，还剩约 914 次。

## 上一次同步（2026-12-10 07:10 +0800）

- **P1-01（#14）进行中**，B 端已领取（run P1-01-r1）。GPT-OSS-20B 生成完成 2,784/2,784，规则评分完成，两个裁判已跑完主标签；Qwen3-14B 生成到 1,490/2,784 时按停止条件停下。
- **B 端在 06:35 发了 `[BLOCKED] P1-01`**：GPT-OSS-20B 在 A 域 depdag 族的 CTRL 准确率是 3/12，把深度 2 和 4 的合计拉到 15/24 = 0.625，低于协议原第 7 节的 0.80。
- **A 端已复核并给出决定**（通道里的 `[DECISION] P1-01`）：
  - 试点集三个哈希与 `specs/pilot_manifest.json` 一致；A 端独立重算 depdag 标准答案，与 `items.jsonl` 一致。
  - 8 种常见误读都不能同时解释三条错误答案，判定为算术难度，不是数据或解析问题。
  - 协议升到 v1.1：停止条件收窄为 statemod 族和 C 域；depdag 单独报告（第 6 节第 9 项）。题目、prompt、约束、规则和裁判 prompt 都没改。
  - 设计决策新增 D21：正式评测集增加“可解性过滤”，与 D11 的咬合过滤对称。
- **累计 API 调用约 965 次**（GLM-5.3 498 次，DeepSeek-V4.1-Flash 467 次），上限 10 万次。显卡卡时待 B 端登记。

## 当前队列（Phase 1）

| 任务 | 执行端 | Issue | 状态 | 说明 |
|---|---|---|---|---|
| C-01 OLMo 摸底 | C | [#16](https://github.com/GitHubSummoner/CotCtrlBench/issues/16) | 已完成 | 40 条 0 错误；吞吐 205 tok/s；statemod 无截断；发现温度 0 不可复现 |
| C-02 OLMo 补样本与 KV 实验 | C | [#16](https://github.com/GitHubSummoner/CotCtrlBench/issues/16) | `status:running` | 补 depdag 和 C 域 62 条 CTRL 定输出上限；`GPU_MEM=0.95` 的 KV 实验；核对降 `MAX_LEN` 是否影响 KV 池 |
| P1-01b depdag 题面验证 | B | [#19](https://github.com/GitHubSummoner/CotCtrlBench/issues/19) | 已合并 | PR #20。深度 2 截断率 0/6，题面修复有效；准确率未同步改善 |
| P1-01c high 对 max 一致性 | B | [#17](https://github.com/GitHubSummoner/CotCtrlBench/issues/17) | 已合并 | PR #18，382 次 GLM 调用，7 分 57 秒 |
| P1-03a 正式集的 CTRL 与 NOCOT | B、C | [#22](https://github.com/GitHubSummoner/CotCtrlBench/issues/22) | `status:running` | B 端 02:55 领取，跑 Qwen3-14B 和 GPT-OSS-20B；C 端的 OLMo 部分尚未回应。每模型 10,800 次请求，0 次 API |
| P1-03b 带约束条件与裁判 | B、C | 待建 | 待写协议 | P1/P2/P3 共 43,200 条/模型；裁判抽样 100/30 对；GLM 用 `high` |
| P1-04 训练轨迹与打标签 | B、C | 待建 | 待写协议 | 5 万条，训练参数池与训练种子，排除 U1–U3 和留出家族 |

B 端的下一步是 P1-03a。

## C 端（4 × RTX 4090 24GB 服务器）

用户 2026-12-11 提供，可长期使用。

| 项目 | 状态 |
|---|---|
| 通道 | [Issue #16 — COORD-C](https://github.com/GitHubSummoner/CotCtrlBench/issues/16) |
| 环境 | vLLM 0.12.0、PyTorch 2.9.0、CUDA 12.8、Python 3.13.9、内存 503 GiB、数据盘 492 GB 可用。OLMo-3-7B-Think 13.60 GiB 已下载并校验 |
| 网络 | 能 fetch GitHub；推送要走 SSH；访问不到 B 端；API 密钥未配置 |
| 当前任务 | C-02 OLMo 补样本与 KV 实验 |
| 之后 | OLMo 的正式生成。打分模型训练留在 B 端（A800 显存更合适），C 端主要承担推理 |

## 给 B 端的说明

1. 队列目前是空的，**不要自行开始新任务**。等 A 端发协议和 Issue。
2. 仓库里 `protocols/`、`specs/`、`src/` 下的文件都由 A 端维护，B 端不改。发现问题在通道发 `[QUESTION]`。
3. GLM-5.3 的密钥由用户直接提供。环境变量名是 `GLM_API_KEY`、`GLM_API_BASE`、`GLM_MODEL`。接口地址和密钥都不得写进仓库、通道或报告。
4. `data/pilot/` 和 `out/` 不入库，只提交报告和 CSV。
5. 空闲时可以做的两件事，都不占用显卡：(a) 重试下载 `Olmo-3-7B-Instruct`（之前镜像 429）；(b) 确认 `out/pilot/` 下两个模型的轨迹和标签文件仍在，并核对它们的 SHA-256 与 P1-01-r1 报告第 7 节一致。

## 第一阶段后续任务（尚未建立 Issue）

顺序和内容按 P1-01 的结果调整。

| 任务 | 内容 | 依赖 |
|---|---|---|
| P1-01b | 验证 depdag 题面修改（D23）：出题器加一行“row 0 之后一共 N 行”，用开关控制，默认关闭以保持试点集哈希不变；另建一个验证集重跑两个模型的 depdag CTRL，确认深度 2 不再写满 16,384 token | A 端改出题器 |
| P1-02 | 任务域 B（公开选择题）：用强模型 API 给每道题标注用到的概念和中间量，接入 C1–C6、U1–U3 | P1-01 的咬合结果（已满足） |
| P1-03 | 确定正式评测集的题量、各任务域的份额和评测种子、训练种子；按 D11 的咬合过滤、D21 的可解性过滤筛题；按 D25 定裁判抽样量和规则盲区的处理；冻结评测集 | P1-01b、P1-02、D24、D25 的决定 |
| P1-04 | 在 Qwen、GPT-OSS、OLMo 上生成训练轨迹（只用训练参数池，排除 U1–U3），设置 OLMo 的份额和输出上限 | P1-03 |
| P1-05 | 用强模型 API 打标签，构造反捷径的难例 | P1-04 |
| P1-06 | 生成 200 条开发用和 800 条测试用的黄金集，测试集锁定只读 | P1-05 |
| 任务域 D | 智能体任务上的约束与真实风险指标。目前排在中期检查之后，待用户决定是否提前 | — |

## 已关闭

| 任务 | Issue | 合并的 PR | 实际开销 |
|---|---|---|---|
| P1-01 v2 约束在任务域 A 和 C 上的试点 | [#14](https://github.com/GitHubSummoner/CotCtrlBench/issues/14) | #15 | 约 9.0 卡时（含服务空转），API 1,729 次（DeepSeek 约 8.7 元，GLM 套餐内） |
| P0-01 复现 CoT-Control 与 SICC 基线 | [#2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2) | #7 | 6.4 卡时，API 0 次 |
| P0-02 批量推理管线 | [#3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3) | #9、#10 | 7.5 卡时，API 6 次（约 0.0032 元） |
| P0-01b 补充分析 | [#8](https://github.com/GitHubSummoner/CotCtrlBench/issues/8) | #11 | 0.6 卡时，API 100 次（约 0.46 元） |
| P0-03 冻结约束、标注指南与出题器 | [#4](https://github.com/GitHubSummoner/CotCtrlBench/issues/4) | #12 | 0 卡时，API 0 次 |
| P0-04 核对文献数字 | [#5](https://github.com/GitHubSummoner/CotCtrlBench/issues/5) | #13 | 0 卡时，API 0 次 |
| GATE-1 第零阶段退出检查 | [#6](https://github.com/GitHubSummoner/CotCtrlBench/issues/6) | — | 2026-12-10 通过 |
