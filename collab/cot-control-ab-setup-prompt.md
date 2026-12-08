# CoT 可控性项目：两端 Agent 协作的接入 prompt

配套文档：`github-ab-collab-playbook.md`（方法说明，含全部可复制的文件）。
项目方案：`cot_control_eval_and_scorer_proposal.md`（与 PDF 内容相同，agent 直接读这个）。

本文件包含两段 prompt 和一份检查清单。

| 用途 | 发给谁 | 何时 |
|---|---|---|
| prompt 1：初始化 | 你电脑上的 agent（A 端） | 第一次，建仓库和第一批任务 |
| prompt 2：接入 | 服务器上的 agent（B 端） | 仓库建好之后，每次 B 端会话重新开始时 |

## 发送之前

1. 确认 A 端所在机器已经登录 GitHub，并且有仓库读写权限。
2. 为 B 端准备一个只授权这个仓库的令牌。服务器上执行 `export GH_TOKEN=<令牌>`，写进 shell 配置或启动脚本。令牌不要发到任何对话里。
3. 把下面 prompt 里的尖括号内容替换掉。

## prompt 1：初始化（发给 A 端）

```text
请为“CoT 可控性评测框架与高速校准打分模型”这个项目建立两端 agent 的协作仓库，并写好第一批实验协议。

先读这两个文件：
1. <playbook 的本地路径>/github-ab-collab-playbook.md —— 协作方法，附录里是可以直接复制的文件。
2. <proposal 的本地路径>/cot_control_eval_and_scorer_proposal.md —— 项目方案。
同目录下的 cot_controllability_literature_survey.md 和 reports/ 下的 6 篇精读报告是背景材料，需要时再查。

一、建立仓库

1. 建一个私有仓库 <GitHub 用户名>/<仓库名>。再建一个公开仓库 <GitHub 用户名>/<仓库名>-status，只用来放看板。
2. 按 playbook 附录 A–E 在私有仓库里建立这些文件：AGENTS.md、communication.md、.github/ISSUE_TEMPLATE/task.md、tools/coord.py；在状态仓库里建立 docs/index.html，并启用 GitHub Pages。
   - tools/coord.py 里的仓库名和通道编号、docs/index.html 里的仓库名和通道编号，都改成实际的值。
   - 建完后运行一次 python3 tools/coord.py --read，确认它能连上通道；再用浏览器打开看板地址，确认页面能显示。
3. 建立 playbook 第 5 节列出的状态标签，再加上类型标签 experiment、data、survey、gate。
4. 建立通道 Issue，标题为“COORD: 协调通道”，正文写明用途并链接到 communication.md，然后置顶。通道建好之后，把它的编号写进 tools/coord.py 和 docs/index.html。
5. 建立 board/ 目录下的三个文件：tasks.md（任务队列）、claims.md（证据清单）、reports.md（报告索引）。claims.md 先按 proposal 第 6 节的五张主表和五张主图列出条目。

二、硬件、预算和数据的约定

把这些写进 communication.md：

- 硬件：本地 4 × A800（80GB）。<根据实际情况写明是否四张卡都可用，是否需要留卡给其他人>
- 闭源 API：<填写总调用次数或总金额的上限>。每次调用 API 的运行都要在 runs/ 下记录调用次数和费用，并在通道里报告累计数。达到上限的 80% 时必须停下来，发 [NEEDS-USER]。
- 数据：每个数据集在 data/MANIFEST.md 里登记名称、版本或哈希、划分、来源、许可。下面三类数据不得进入打分器的训练集，在清单里单独标出：3 种留出的约束类型 U1–U3、2 个留出的模型家族、800 条锁定的人工黄金测试集 Gold-Test。
- 人工黄金测试集 Gold-Test 锁定后只读。任何训练、阈值选择、温度缩放都只能用 Gold-Dev。

三、建立第一批任务

从 proposal 的 Phase 0 里建立下面的任务 Issue。每个任务配一份简短的协议，放在 protocols/ 下，至少写清：要回答的问题、设置、开跑前的检查、要记录的内容、验收标准。拿不准的地方写成待确认项，在 Issue 里用 [NEEDS-USER] 标出，不要自己猜。

- P0-01（experiment）复现基线：拉取 CoT-Control 和 SICC 的开源代码，跑通它们的正则评分器和软指标脚本，记录版本和复现结果。对应 proposal 第 7 节 Phase 0 第 1 条。
- P0-02（experiment）生成管线：在 4 × A800 上搭通 vLLM 批量推理，支持开启 <think> 块、提取 CoT 与最终回答、支持 prefill 和 bootstrap。对应 Phase 0 第 2 条。
- P0-03（data）规范冻结：冻结 12 种约束的模板、程序化推理生成器 ProcDepth 的代码和种子，附小样例供人工检查。对应 Phase 0 第 3 条。
- P0-04（survey）文献核对：对照原文核对 cot_controllability_literature_survey.md 和 6 篇精读报告里被 proposal 引用的数字，列出核对过的、有出入的和没能核对的。proposal 第 1、2 节引用的数字优先。

再建一张闸门 Issue：“GATE-1 Phase 0 退出检查”，类型 gate，标签 status:blocked。正文写入 proposal 第 7 节 Phase 0 的退出标准，并把 P0-01 到 P0-04 列为它的依赖。

board/tasks.md 里先只放这四项任务和这张闸门。Phase 1 及之后的任务等这些完成、我同步之后再建。

四、范围

这次只做上面列出的内容：建仓库、通道、标签、看板、四个 Phase 0 任务和一张闸门。不要开始做实验，也不要写 Phase 1 的协议。

五、完成后给我这些

1. 私有仓库和看板的地址。
2. 建好的 Issue 编号清单。
3. 一段可以直接发给服务器端 agent 的接入 prompt（playbook 附录 F 的格式，填好仓库地址和通道编号）。
4. 你发现的 proposal 里互相矛盾或无法执行的地方，以及需要我决定的事项，逐条列出。
```

## prompt 2：接入（发给服务器上的 B 端）

仓库建好之后使用。每次 B 端的会话重新开始，都可以再发一次。

```text
你是“CoT 可控性评测”项目的执行端。项目仓库：<私有仓库地址>。

请按下面的顺序开始：

1. 克隆仓库。确认环境变量 GH_TOKEN 已经设置（不要把它打印出来）。
2. 读根目录的 AGENTS.md 和 communication.md。
3. 运行 python3 tools/coord.py --read，读协调通道里最近的消息；需要更早的消息时加 --since <日期> 或 --all。
4. 读 board/tasks.md。领取队列里第一个 status:ready 且依赖已满足的任务，在它的 Issue 里按 AGENTS.md 的格式留言 CLAIM，然后把标签改成 status:running。
5. 之后持续循环：读通道的新消息；处理需要你回复或行动的消息；推进当前任务；在通道报告进展；完成后提交报告和 PR。长任务运行期间至少每 2 小时在通道报告一次。

通道里出现 [NEEDS-USER] 或 [NEEDS-REVIEW]，或者协议里的检查没有通过时，停下来等待，不要自行变通。

开始之前，先在通道发一条消息，报告你的环境（GPU 型号和数量、CUDA、PyTorch、vLLM 的版本）以及你要领取的任务。
```

## 每次同步时对 A 端说的话

仓库运行起来之后，你每天对 A 端说一句“同步”即可。它会读通道、审阅报告、写下一步。下面几句可以按需要加：

| 情况 | 对 A 端说 |
|---|---|
| 到了一个阶段的末尾 | “同步，并按 proposal 第 7 节检查这一阶段的退出标准是否达到，决定下一阶段的任务。” |
| B 端长时间没有消息 | “同步。B 端已经 <多久> 没有消息，给我一段发给它的催促 prompt。” |
| 想看给导师的进度 | “同步，并把看板上的进度快照更新到今天。” |
| 方向要调整 | “同步。方向上有这样的调整：<说明>。请更新任务队列和证据清单。” |

## 检查清单

发出 prompt 之前：

- [ ] A 端机器已登录 GitHub
- [ ] B 端令牌已创建，并已在服务器上设为 `GH_TOKEN`
- [ ] prompt 1 里的路径、用户名、仓库名、硬件说明、API 上限都已填写
- [ ] proposal 的 markdown 版本和精读报告都在 A 端能读到的位置

A 端完成初始化之后：

- [ ] 私有仓库里有 AGENTS.md、communication.md、tools/coord.py、board/ 下的三个文件
- [ ] 通道 Issue 已建立并置顶，编号已写进 coord.py 和看板
- [ ] 四个 Phase 0 任务和 GATE-1 已建立，每个任务都有协议文件
- [ ] 看板能打开，任务表能显示
- [ ] API 上限、数据留出规则、Gold-Test 只读这三条已写进 communication.md

B 端接入之后：

- [ ] 通道里有一条 B 端报告环境的消息
- [ ] B 端领取了第一个任务，标签变成了 status:running
- [ ] 第二天在通道里能看到它的进度消息

## 从 LoopTF 项目带过来的几条经验

- 进度取决于你同步的频率。A 端不会自己醒来，B 端的会话结束后也不会自己恢复。至少每天同步一次，并留意 B 端多久没有发消息。
- 协议写得越具体，B 端停下来等待的次数越少。每个协议都写明哪些步骤可以不等回复连续做。
- 这个项目里有一次评测进程中途停了 5 个小时才发现。所以协议里要求长任务能续跑、自动重启，并定期在通道里报告。
- 看板上的每句话都要能指到一份报告。有了数字再写结论。
