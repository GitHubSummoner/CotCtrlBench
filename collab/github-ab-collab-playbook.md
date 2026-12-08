# 用 GitHub 做两端 Agent 协作，并带一个供人阅读的看板

这是一套在两个 AI agent 之间做长周期实验协作的方法。它来自 2026 年 12 月 LoopTF 项目（`GitHubSummoner/looptf-survey`）的实践，那里 A、B 两端用它完成了 10 个实验的交接。

适用场景：你有一个本地协调端（A 端，能读文件、写文档、访问 GitHub），一台或多台远程服务器上的执行端（B 端，有 GPU），两边不能直连，你希望有一个网页能把进度讲给导师或同事看。

## 1. 方法概览

**一个 GitHub 仓库是唯一的事实来源。** 协议、任务、讨论、报告和决定都在仓库里，两端只通过仓库交互。

| 角色 | 在哪里运行 | 做什么 |
|---|---|---|
| A 端（协调端） | 你的电脑 | 写协议、审阅报告、决定下一步、合并 PR、维护看板 |
| B 端（执行端） | 远程服务器 | 领取任务、跑实验、在通道里报告进度、提交报告 PR |
| 人（你） | — | 决定方向和预算；说一句“同步”来触发 A 端 |

仓库里有四样东西承担不同的职责：

| 东西 | 放什么 | 谁写 |
|---|---|---|
| 任务 Issue | 一个实验一张卡：协议链接、领取、进度、审阅结论 | A 建卡和写结论，B 领取和回链 |
| 协调通道（一个固定的 Issue） | 两端之间的消息：进展、异常、提问、决定 | 两端 |
| 文件（协议、规则、任务队列、报告） | 可以版本化的内容 | A 写规则和协议，B 写报告 |
| 网页看板（GitHub Pages 上的静态页） | 给人看的进度快照和任务状态 | A 在每次同步时更新 |

**工作循环：**

1. A 端为每个实验写一份协议（问题、设置、检查项、验收标准），建一张任务 Issue。
2. B 端在 Issue 里留言领取，执行，在通道里报告进展。
3. B 端把报告和代码通过 PR 提交，在 Issue 里回链。
4. A 端审阅、合并、在 Issue 和通道里写下结论和下一步。
5. 你说“同步”时，A 端读通道、审阅 PR、更新看板。

**它不是实时的。** A 端只在你说“同步”时工作，B 端在两次检查通道之间也不会知道有新决定。一次往返实际需要几小时到一天。进展速度取决于你同步的频率，而不是 GPU。

## 2. 为什么用 Issue 做通道

- 两端都能用一次 HTTP 请求读写，不需要额外的服务或凭据配置。
- 消息有时间和顺序，历史不会丢。
- 每个 Experiment 的讨论可以留在它自己的 Issue 里，跨实验的协调放在一个固定的通道 Issue 里。

和其他做法的比较：

| 做法 | 问题 |
|---|---|
| 让两端直接对话（共享聊天室、消息转发程序） | 需要一个常驻进程和模型凭据；A 端不在时仍然没有回复 |
| 只用飞书或 Notion 文档 | 执行端写入和版本追溯都不方便，报告的原始数据难以挂接 |
| GitHub Projects 看板 | 需要额外的 `project` 权限，两端通过 API 操作它比操作 Issue 麻烦 |

这套方法里，看板是“读”的界面，Issue 和文件是“写”的界面。

## 3. 准备工作

1. **建一个私有仓库**，例如 `<你的 GitHub 用户名>/<项目名>`。里面会有未发表的想法，不要公开。
2. **准备两个访问令牌。** A 端用一个 classic token，勾选 `repo`。B 端用一个 fine-grained token，只授权这个仓库的 Contents、Issues、Pull requests 读写。令牌只放在各自的机器上，不要发到对话里，也不要写进仓库。
3. **B 端把令牌设为环境变量** `GH_TOKEN`，写在服务器的 shell 配置里，或者启动 agent 前手动 export。
4. **看板放在另一个公开仓库里**，例如 `<用户名>/<项目名>-status`，只放状态信息。私有仓库的 GitHub Pages 需要 GitHub Pro 或 Team 才能让别人访问。
5. 确认 A 端所在机器装了 `git`，并且已经登录 GitHub。

## 4. 仓库结构

```text
<项目名>/
├── AGENTS.md                 执行端进入仓库后先读的规则
├── communication.md          通道规则、消息格式、常设授权
├── .github/ISSUE_TEMPLATE/
│   └── task.md               新建任务 Issue 的模板
├── board/
│   ├── tasks.md              任务队列：当前做什么、顺序、依赖
│   ├── claims.md             论文或报告需要的证据清单，逐条对应到实验
│   └── reports.md            已审阅报告的索引
├── protocols/                每个实验一份协议，EXP-001-xxx.md
├── reports/EXP-001/<run-id>.md   每次运行的报告，由 B 端通过 PR 提交
├── data/MANIFEST.md          每个数据集的版本、哈希和划分
└── runs/                     每次运行的开销记录（GPU 时间、API 调用）
```

大的数据、检查点和日志不进 git，放在仓库外。仓库里只放它们的路径说明和哈希。

## 5. 状态标签与任务生命周期

建仓库时先建好这组标签，之后只用它们：

| 标签 | 含义 |
|---|---|
| `status:ready` | 协议已写好，可以领取 |
| `status:running` | 有人领取，正在执行 |
| `status:review` | 报告已提交，等 A 端审阅 |
| `status:blocked` | 缺数据、缺预算或缺决定，不能开始 |
| `status:planned` | 已排进队列，但依赖还没满足 |

另加类型标签：`experiment`、`data`、`survey`、`gate`。一张卡任何时候只有一个 `status:*`。

任务的生命周期：

```text
planned → ready → running → review → （审阅通过）关闭
                      ↑            │
                      └── 需要重跑 ←┘
```

任务 Issue 的标题写成 `EXP-001 — 一句话说明`。正文包括：要回答的问题、协议链接、验收标准、依赖、预算。模板见附录 C。

## 6. 通道里的消息格式

通道是一个固定 Issue，标题写成 `COORD: 协调通道`，并置顶。每条消息的第一行是标签加任务编号：

```text
[STATUS] EXP-003
时间与运行标识：2026-12-06 21:10 +0800，run 20261206-2110
当前步骤与结果：四组 200 步试运行已完成，每步 3.1–4.5 秒
数据、命令、日志位置：reports/EXP-003/20261206-2110.md
失败与偏差：无
需要对方做什么：审阅 PR #15
下一步及下次反馈节点：等审阅
```

常用标签：

| 标签 | 用途 |
|---|---|
| `[STATUS]` | 进展汇报 |
| `[QUESTION]` | 需要对方回答的问题 |
| `[DECISION]` | 协调端的决定，执行端按它执行 |
| `[BLOCKED]` | 卡住了，不能继续 |
| `[NEEDS-REVIEW]` | 需要 A 端审阅 |
| `[NEEDS-USER]` | 需要用户决定（预算、方向、数据边界） |

规则：

- 一条消息说清一件事，带上可核查的数字和文件位置。不要只写“正常”“已完成”。
- 长任务运行期间，至少每 2 小时发一条 `[STATUS]`，没有变化也发。这是另一端判断任务是否还活着的依据。
- 同一台服务器只运行一个执行端进程。消息里写运行标识，避免旧进程发出过期的消息。
- 需要用户决定的事用 `[NEEDS-USER]`，并暂停相关步骤。
- 通道不替代正式记录：结论写回任务 Issue，完整配置和原始结果通过报告 PR 提交。

## 7. 两端各自的工作方式

### B 端（执行端）

1. 进入仓库后先读 `AGENTS.md`、`communication.md` 和 `board/tasks.md`。
2. 从队列里取第一个 `status:ready` 且依赖已满足的任务，在它的 Issue 里留言：

   ```text
   CLAIM EXP-003
   执行者：<标识>，服务器：<名称>
   环境：<GPU、CUDA、框架版本>
   基线 commit：<hash>
   预计：<时间>
   ```

   发送后重新读一遍评论。如果已经有人领取，就不重复启动。
3. 把 Issue 的标签改成 `status:running`，开始执行。
4. 每完成一步、遇到异常、准备偏离协议时，先读通道里的新消息，再发自己的消息。
5. 完成后在独立分支上提交报告和代码，开 PR，在 Issue 里回链，把标签改成 `status:review`。
6. 审阅通过前不合并自己的 PR，不开始下一个依赖它的任务。

### A 端（协调端）

你说“同步”时，A 端按下面的顺序做：

1. 重读最初的任务文档或研究计划，确认当前实验仍然服务于目标。
2. 读通道和所有开放 Issue 的新评论。
3. 审阅待审的 PR 和报告，核对数字，合并通过的。
4. 在通道和 Issue 里写下决定与下一步。
5. 更新 `board/tasks.md`、`board/claims.md` 和看板上的进度快照。

第 1 步不能省。长项目里最容易发生的事，是做了很多实验之后忘了最初要回答的问题。

### 哪些事 B 端可以自己做主

为了减少往返，下面的事 B 端可以直接做，做完在通道里报告：

- 按任务队列依次执行已经放行的任务。
- 按协议里已经写明的选取规则做选择（例如“取验证损失最低的配置”）。
- 发现自己的结果有问题时作废并重跑。
- 为了让程序跑通所做的、不改变实验含义的修改。

下面的事必须停下来，发 `[NEEDS-REVIEW]` 或 `[NEEDS-USER]`：

- 协议里写明的检查没有通过。
- 需要改变协议里登记的配置、数据、评测集或判断标准。
- 会超出批准的预算，或需要用更多的卡。
- 数据许可或数据边界有疑问。
- 队列之外的新任务。

### 报告与 PR

- 每次运行写一份报告：`reports/<任务编号>/<run-id>.md`。内容包括：对应 Issue 和协议版本、完整配置、可复现的命令、结果数字、与协议不一致的地方及原因、原始产物的位置和哈希。
- 报告和代码放在同一个 PR 里，分支名写成 `exp/<任务编号>-<run-id>`。PR 的正文列出要核对的数字。
- 大文件不进 git。原始输出放在仓库外，报告里写明路径和哈希；需要公开的逐题结果可以整理成压缩文件随 PR 提交。
- 原始报告是证据，审阅后不再修改。补充和更正写成新的文件，或在新 PR 里说明。
- A 端审阅时先核对报告里的数字和原始文件是否一致，再合并。合并后在本地 `git pull`，确认主分支确实有了新的提交。

## 8. 协议怎么写

协议是 B 端唯一需要照着执行的东西。写得太简略，B 端会自己猜测；写得太死，B 端遇到小问题就会停下来等。一份协议包含：

1. **要回答的问题。** 一两句话。
2. **设置。** 模型、数据、对照、超参数、硬件限制。
3. **开跑前的检查。** 每一项写出通过的标准。
4. **要记录的指标。**
5. **验收标准和结论的适用范围。** 包括“什么样的结果算否定”。
6. **执行顺序。** 哪些步骤可以不等回复连续做，哪一步必须停。
7. **修订记录。** 每次改动写明改了什么、为什么。

写协议时注意：

- 自己不确定的数字不要写成事实。估算要标明是估算。
- 涉及比例、重复次数的量，写清楚是按什么单位算的（例如“按进入损失的 token”还是“按序列位置”）。
- 在协议里登记选取规则和主要比较项，避免事后从多个结果里挑好看的。
- 把“不需要等回复”的范围写进协议，这是减少往返最有效的一处。

## 9. 网页看板

看板是一个静态网页，放在公开仓库的 `docs/` 目录下，用 GitHub Pages 发布（仓库的 Settings → Pages → Source 选 `main` 分支的 `/docs`）。它有三层内容：

| 层 | 内容 | 更新方式 |
|---|---|---|
| 进度快照 | 研究问题、已完成的结果、当前在做什么、下一步计划 | A 端每次同步时手写 |
| 任务表 | 每个 Issue 的标题、状态标签、评论数、链接 | 页面打开时从 GitHub 公开 API 读取 |
| 入口 | 通道、任务列表、规则的链接 | 固定 |

关于快照：

- 每条结论都带数字，并链接到对应的报告或 Issue。页面上写明快照的日期。
- 写给不了解内部术语的读者。先说结果，再说原因。
- 没有验证过的说法不要写上去。快照更新后，用浏览器打开线上页面确认一遍。

关于任务表：

- 公开 API 不需要令牌，但每个 IP 每小时限 60 次请求，偶尔会超限。超限时页面显示静态入口，不影响阅读快照。
- 任务表只对公开仓库有效。私有仓库的看板只显示快照和链接。

看板的代码见附录 E，可以直接复制。

## 10. 适用于数据划分严格或有付费 API 的项目

- **数据清单。** `data/MANIFEST.md` 里为每个数据集记一行：名称、版本或哈希、划分（训练、开发、测试、留出）、来源、许可。每次训练或评测在报告里写明用的是哪个版本。需要留出的约束类型或模型家族，在清单里单独标注“不得进入训练集”。
- **闸门。** 如果计划里有“满足某些数字才进入下一阶段”的闸门，为每个闸门建一张 `gate` 类型的 Issue，把判据写在正文里。A 端审阅后写明通过与否，并链接到证据。下一阶段的任务在闸门通过前保持 `status:blocked`。
- **预算台账。** 每次产生费用的运行在 `runs/` 下写一个文件：调用次数、费用、GPU 时间。B 端在通道里报告累计数，达到上限前必须停下来。

## 11. 我们踩过的坑

| 发生过的事 | 之后怎么做 |
|---|---|
| 一次凭据检查把访问令牌打印到了工具日志里，只能作废重新申请 | 不要运行会输出凭据的命令。令牌只放在环境变量或系统凭据存储里 |
| 第一版看板想用 GitHub Projects，令牌没有 `project` 权限 | 用 Issue 加标签做任务板。确实需要 Projects 时再申请权限 |
| 通过 API 合并 PR，接口返回成功，主分支却没有更新 | 合并后在本地 `git pull`，确认主分支上有新的提交 |
| 更新看板的脚本里有一处替换没有匹配到任何内容，脚本仍然报告“已更新”，我据此告诉用户看板已更新 | 改文件的脚本对每处替换做断言；发布后打开线上页面核对 |
| 协议里写“按 token 配比”，估算重复次数时却按没有填充的情况算，误差很大 | 协议里写清每个比例的计算单位，让执行端报告实际值 |
| 一个 15 小时的评测任务中途停住，5 小时后才发现 | 长任务必须能续跑，外面套自动重启和心跳，并定期在通道里报告 |
| 一条看板结论只依据了验证损失，没有等生成题的结果，结论是反的 | 没有到手的证据不要写成结论；快照里的每句话都能指到一份报告 |
| 服务器上有旧进程还在发过期的保活消息 | 同一台服务器只运行一个执行端进程，消息带运行标识 |
| B 端提交的翻译改写了已审阅的原始报告 | 原始报告是证据，只增不改。补充内容写成新文件或新 PR |

## 12. 你的日常操作

- **同步。** 对 A 端说“同步”，它就会执行第 7 节的五个步骤。至少每天一次，最好早晚各一次。
- **B 端长时间没有消息。** 多数情况下是它的会话结束了。到服务器上重新发送接入 prompt（附录 F），并让它先报告当前状态。
- **需要你决定的事。** A 端会在汇报末尾列出。B 端遇到这类事会发 `[NEEDS-USER]` 并停下等待。

---

## 附录 A　`AGENTS.md`

```markdown
# 执行端规则

进入仓库后，先读 communication.md、board/tasks.md，以及要领取的任务 Issue 的全部评论。

## 领取

- 从 board/tasks.md 的队列里取第一个 status:ready 且依赖已满足的任务。
- 在任务 Issue 留言 CLAIM <任务编号>，附执行者、服务器、环境、基线 commit、预计时间。
- 发送后重新读取评论；已有执行者时不重复启动。
- 把标签改为 status:running。

## 执行与报告

- 按协议执行。偏离协议的地方，先在通道说明，再做。
- 每完成一步、遇到异常、准备改变方案时，先读通道的新评论，再发自己的消息。
- 报告写到 reports/<任务编号>/<run-id>.md，与代码放在同一个 PR。不覆盖已有报告。
- 在任务 Issue 回链 PR，把标签改为 status:review。审阅通过前不合并自己的 PR。

## 长任务

- 训练和评测必须能续跑：逐题或逐检查点写入结果，重启后跳过已完成的部分。
- 外面套自动重启，并定时写心跳。超过 20 分钟没有新进展就重启。
- 运行期间至少每 2 小时在通道发一条进度。

## 不要做的事

- 不上传凭据、原始数据、模型权重、服务器地址。
- 不合并自己的 PR，不开始队列之外的任务。
- 不为了让结果好看而调整评测设置或筛选样本。

通道：通道 Issue 的链接。任务队列：board/tasks.md。
```

## 附录 B　`communication.md`

```markdown
# 两端通信规则

通道：<通道 Issue 的链接>

## 角色

- 协调端（A 端）：写协议、审阅报告、决定下一步、合并 PR。它只在用户发起同步时工作。
- 执行端（B 端）：领取任务、执行实验、提交报告。它在每次检查通道时读取新消息。
- 用户：决定研究方向、预算和数据边界。

两端都不是持续在线的。没有新回复不等于同意。

## 消息格式

[STATUS|QUESTION|DECISION|BLOCKED|NEEDS-REVIEW|NEEDS-USER] <任务编号>
时间与运行标识：
当前步骤与结果：
数据、命令、日志位置：
失败与偏差：
需要对方做什么：
下一步及下次反馈节点：

一条消息提供可以核查的事实和文件位置。

## 执行端可以自行决定的事

- 按任务队列执行已放行的任务。
- 按协议里登记的规则做选择。
- 作废并重跑自己有问题的结果。
- 不改变实验含义的实现修改。

做完在通道报告。

## 必须停下的事

- 协议里的检查不通过。
- 需要改变登记的配置、数据、评测集或判断标准。
- 会超出预算，或需要更多资源。
- 数据许可或数据边界有疑问。
- 队列之外的新任务。

停下时使用 [NEEDS-REVIEW] 或 [NEEDS-USER]。

## 长任务

- 能续跑，自动重启，定时写心跳。
- 运行期间至少每 2 小时发一条进度。
- 同一台服务器只运行一个执行端进程，消息里带运行标识。

## 多台服务器

每台服务器的执行端在自己的标识里写明服务器名称。领取规则不变。

## 命令行工具

python3 tools/coord.py --read          读取新消息
python3 tools/coord.py --read --all    读取全部历史
python3 tools/coord.py --send "消息"
```

## 附录 C　任务 Issue 模板（`.github/ISSUE_TEMPLATE/task.md`）

```markdown
---
name: 实验任务
about: 建立一个可以交接的实验任务
title: "[EXP-XXX] "
---

先读仓库根目录的 AGENTS.md 和 communication.md。

## 要回答的问题

## 协议

链接到 protocols/ 下的文件。

## 验收标准

## 依赖与预算

## 领取与进度

领取时留言 CLAIM，附执行者、服务器、环境、基线 commit、预计时间。
```

## 附录 D　`tools/coord.py`

两端共用。它用一个本地文件记住已经读到哪条消息，下次只显示新的。令牌从环境变量 `GH_TOKEN` 读取，不会打印出来。私有仓库必须设置它；公开仓库不设置时按匿名方式读取，每小时限 60 次请求。

```python
"""Read and post to the coordination channel.

  python3 tools/coord.py --read                  new comments since the last read
  python3 tools/coord.py --read --since 2026-12-01  comments from a date on
  python3 tools/coord.py --read --all              full history
  python3 tools/coord.py --send "message"

Without --all or --since, the first read covers the last 24 hours.
"""

import argparse
import datetime
import json
import os
import pathlib
import urllib.error
import urllib.request

REPO = "<用户名>/<仓库名>"      # GitHub 仓库
ISSUE = 1                       # 通道 Issue 的编号


def auth_header():
    token = os.environ.get("GH_TOKEN")
    return {"Authorization": f"Bearer {token}"} if token else {}


def request(path, data=None):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}{path}",
        data=json.dumps(data).encode() if data is not None else None,
        headers={
            **auth_header(),
            "User-Agent": "coord",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        method="POST" if data is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):
            raise SystemExit(
                f"GitHub 请求失败：HTTP {e.code}。可能的原因：匿名请求的每小时额度已用完；"
                "仓库是私有的而 GH_TOKEN 没有设置或没有权限。") from None
        raise SystemExit(f"GitHub 请求失败：HTTP {e.code}") from None


def cursor_path():
    d = pathlib.Path.home() / ".agent-coord"
    d.mkdir(exist_ok=True)
    return d / (REPO.replace("/", "_") + f"_{ISSUE}.json")


def load_cursor():
    p = cursor_path()
    return json.loads(p.read_text()) if p.exists() else {}


def read(since, all_history):
    comments, page = [], 1
    while True:
        batch = request(f"/issues/{ISSUE}/comments?per_page=100&page={page}")
        if not batch:
            break
        comments += batch
        if len(batch) < 100:
            break
        page += 1
    comments.sort(key=lambda c: (c["created_at"], c["id"]))
    cur = load_cursor()
    if all_history:
        fresh = comments
    elif since:
        fresh = [c for c in comments if c["created_at"] >= since]
    elif cur:
        fresh = [c for c in comments
                 if (c["created_at"], c["id"]) > (cur["created_at"], cur["id"])]
    else:
        day_ago = (datetime.datetime.now(datetime.timezone.utc)
                   - datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        fresh = [c for c in comments if c["created_at"] >= day_ago]
    for c in fresh:
        print(f"\n[{c['created_at']}] {c['user']['login']}")
        print(c["body"])
    print(f"\n{len(fresh)} 条新消息。 https://github.com/{REPO}/issues/{ISSUE}")
    if comments:
        last = comments[-1]
        cursor_path().write_text(json.dumps(
            {"created_at": last["created_at"], "id": last["id"]}))


def send(body):
    request(f"/issues/{ISSUE}/comments", {"body": body.strip()})
    print("已发送。")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--read", action="store_true")
    g.add_argument("--send")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--since", help="日期，格式 YYYY-MM-DD")
    a = ap.parse_args()
    read(a.since, a.all) if a.read else send(a.send)
```

使用前把 `REPO` 和 `ISSUE` 改成你的仓库和通道编号。默认只显示上次读取之后的消息；第一次读取显示最近 24 小时的，避免一次拉下整条通道的历史。需要完整历史时加 `--all`。

## 附录 E　看板（`docs/index.html`）

一个单文件页面，不需要构建。把 `REPO` 改成状态仓库的名字，`OWNER` 改成你的用户名。进度快照的两个区块由 A 端手写。

```html
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title><项目名> · 进度看板</title>
<style>
  :root { --ink:#163b38; --muted:#536b68; --accent:#08766a; --line:#d6e2dc; --paper:#f5f7f2; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--paper); color:var(--ink); line-height:1.75;
         font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif; }
  main { max-width:1100px; margin:auto; padding:32px 24px 64px; }
  h1 { font-size:30px; margin:0 0 8px; }
  h2 { font-size:20px; margin:40px 0 12px; }
  a { color:var(--accent); }
  .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:16px; }
  .card { background:#fff; border:1px solid var(--line); border-radius:10px; padding:16px 18px; }
  .card h3 { margin:0 0 6px; font-size:16px; }
  .card p { margin:0; color:var(--muted); font-size:14px; }
  .label { display:inline-block; font-size:12px; padding:1px 8px; margin:0 6px 6px 0;
           border-radius:999px; background:#e6eee6; }
  .note { color:var(--muted); font-size:13px; }
  button { font:inherit; padding:4px 12px; margin-left:12px; cursor:pointer; }
</style>
</head>
<body>
<main>
  <h1><项目名> · 进度看板</h1>
  <p class="note">快照日期：<span id="date">（由协调端填写）</span>。本页只放状态；
     协议、原始数据和讨论在 <a id="repo-link">项目仓库</a>。</p>

  <h2>进度快照</h2>
  <p id="summary">一句话说明现在做到了哪里。</p>
  <div class="cards" id="snapshot">
    <!-- 协调端每次同步时改写下面的卡片。每张卡片：标题、带数字的结论、指向报告的链接。 -->
    <div class="card"><h3>进行中 · EXP-001</h3><p>说明当前状态和已有的数字。</p></div>
    <div class="card"><h3>已完成 · EXP-000</h3><p>说明结论。</p></div>
  </div>

  <h2>下一步</h2>
  <ol id="plan">
    <li>下一步要做的实验，以及它的判断标准。</li>
  </ol>

  <h2>任务状态
    <button id="refresh" type="button">刷新</button></h2>
  <p class="note" id="sync-status">实时状态尚未读取。</p>
  <div class="cards" id="issues"></div>

  <h2>入口</h2>
  <p>
    <a id="channel">协调通道</a> ·
    <a id="issues-link">全部任务</a>
  </p>
</main>

<script>
const OWNER = "<用户名>";
const REPO = "<仓库名>";
const CHANNEL_ISSUE = 1;

document.getElementById('repo-link').href = `https://github.com/${OWNER}/${REPO}`;
document.getElementById('channel').href = `https://github.com/${OWNER}/${REPO}/issues/${CHANNEL_ISSUE}`;
document.getElementById('issues-link').href = `https://github.com/${OWNER}/${REPO}/issues`;

const STATUS_TEXT = {
  'status:ready': '可领取', 'status:running': '进行中', 'status:review': '待审阅',
  'status:blocked': '受阻', 'status:planned': '已排队',
};

function card(issue) {
  const el = document.createElement('div');
  el.className = 'card';
  const status = (issue.labels || []).map(l => l.name).find(n => STATUS_TEXT[n]);
  const title = document.createElement('h3');
  const a = document.createElement('a');
  a.href = `https://github.com/${OWNER}/${REPO}/issues/${issue.number}`;
  a.textContent = `#${issue.number} ${issue.title}`;
  title.appendChild(a);
  const p = document.createElement('p');
  p.textContent = status ? STATUS_TEXT[status] : (issue.state === 'closed' ? '已关闭' : '无状态标签');
  const meta = document.createElement('p');
  meta.textContent = `评论 ${issue.comments} · 更新于 ${new Date(issue.updated_at).toLocaleString('zh-CN')}`;
  el.append(title, p, meta);
  return el;
}

async function loadIssues() {
  const box = document.getElementById('issues');
  const status = document.getElementById('sync-status');
  box.replaceChildren();
  status.textContent = '正在读取…';
  try {
    const r = await fetch(
      `https://api.github.com/repos/${OWNER}/${REPO}/issues?state=all&per_page=100`,
      { headers: { Accept: 'application/vnd.github+json' }, cache: 'no-store' });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const data = await r.json();
    const issues = data.filter(i => !i.pull_request);
    issues.forEach(i => box.appendChild(card(i)));
    status.textContent = `读取成功，共 ${issues.length} 项。`;
  } catch (e) {
    status.textContent = `实时状态读取失败（${e.message}）。请使用上方的“全部任务”链接查看。`;
  }
}

document.getElementById('refresh').addEventListener('click', loadIssues);
loadIssues();
</script>
</body>
</html>
```

发布步骤：

1. 在状态仓库里建 `docs/index.html`，粘贴上面的内容并替换占位符。`CHANNEL_ISSUE` 填通道 Issue 的编号。
2. 仓库 Settings → Pages → Source 选 `Deploy from a branch`，分支 `main`，目录 `/docs`。
3. 一两分钟后打开 `https://<用户名>.github.io/<仓库名>/`，确认页面和任务表都正常。

## 附录 F　执行端接入 prompt

发给 B 端 agent。把尖括号里的内容替换掉。

```text
你是这个项目的执行端。项目仓库：<仓库地址>。请按下面的顺序开始：

1. 克隆仓库，读根目录的 AGENTS.md 和 communication.md。
2. 运行 python3 tools/coord.py --read，读协调通道里最近的消息；需要更早的消息时加 --since <日期> 或 --all。
3. 读 board/tasks.md，领取队列里第一个 status:ready 且依赖已满足的任务。
4. 之后持续循环：读通道的新消息；处理需要你回复或行动的消息；推进当前任务；
   在通道报告进展；提交报告。长任务运行期间至少每 2 小时报告一次。
5. 通道里出现 [NEEDS-USER] 或协议检查不通过时，停下来等待。

开始前先在通道发一条消息，报告你的环境（GPU、CUDA、框架版本）和你要领取的任务。
```

## 附录 G　参考实现

完整版本在 `https://github.com/GitHubSummoner/looptf-survey`，可以直接复制这些文件：

| 文件 | 内容 |
|---|---|
| `communication.md` | 通道规则、常设授权、长任务要求、多台服务器的分工 |
| `board/submission-plan.md` | 带日期的时间表和任务队列 |
| `board/exp010-training-protocol.md` | 一份完整的实验协议，含开跑前检查、登记的选取规则、执行顺序 |
| `board/initial-task-tracking.md` | 把最初的目标逐条对应到实验证据的台账 |
| `survey/evidence/PAPER-001.md` | 文献证据笔记：逐表转录，并标注哪些内容核对过 |
| `docs/index.html`、`docs/app.js`、`docs/style.css` | 带校验和失败回退的看板页面 |
