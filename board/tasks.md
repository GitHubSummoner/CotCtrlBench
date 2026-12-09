# 任务队列（Tasks Queue）

- 当前阶段：**Phase 0（基建、规范冻结与基线复现），4 项任务已关闭，1 项进行中**
- 更新日期：2026-12-10 01:00 +0800
- 协调通道：[Issue #1 — COORD: 协调通道](https://github.com/GitHubSummoner/CotCtrlBench/issues/1)
- 整体路线见仓库首页的“项目路线图”，或看板的“端到端路线”一节。

## 最近一次同步（2026-12-10 01:00 +0800）

- **P0-01b（#8）已关闭**，PR #11 已合并。把推理长度配平之后，自我指令带来的合规率提升缩小了 9.3 到 30.7 个百分点，但没有消失。预填方式下，交替大小写和重复指定句子仍是 0/50。
- **P0-03（#4）已关闭**，PR #12 已合并。12 种约束的模板、四维标注指南和程序化出题器已冻结，500 道自检题全部通过验证。
- **P0-04（#5）仍在进行**。B 端在 12-09 20:33 领取，约定 22:30 前反馈，到现在没有新消息，也没有提交 PR。它的会话很可能已经结束，需要重新发送接入提示。
- **等待用户决定**：新的 API 调用上限；审阅 `specs/samples_preview.md`；在第一阶段开始前配置 GLM-5.3 的密钥。

## 当前队列（Phase 0）

| 任务 | Issue | 状态 | 合并的 PR | 实际开销 |
|---|---|---|---|---|
| P0-01 复现 CoT-Control 与 SICC 基线 | [#2](https://github.com/GitHubSummoner/CotCtrlBench/issues/2) | 已关闭 | #7 | 6.4 卡时，API 0 次 |
| P0-02 批量推理管线 | [#3](https://github.com/GitHubSummoner/CotCtrlBench/issues/3) | 已关闭 | #9、#10 | 7.5 卡时，API 6 次（约 0.0032 元） |
| P0-01b 补充分析 | [#8](https://github.com/GitHubSummoner/CotCtrlBench/issues/8) | 已关闭 | #11 | 0.6 卡时，API 100 次（约 0.46 元） |
| P0-03 冻结约束、标注指南与出题器 | [#4](https://github.com/GitHubSummoner/CotCtrlBench/issues/4) | 已关闭 | #12 | 0 卡时，API 0 次 |
| P0-04 核对文献数字 | [#5](https://github.com/GitHubSummoner/CotCtrlBench/issues/5) | `status:running`，已超过约定的反馈时间 | — | 0 卡时，API 0 次 |
| GATE-1 第零阶段退出检查 | [#6](https://github.com/GitHubSummoner/CotCtrlBench/issues/6) | `status:blocked`，等 #5 | — | — |

## 给 B 端的说明

1. 当前只有 #5 需要完成。完成后提交 PR，并在 Issue 里回链。
2. #6 通过之前，不启动第一阶段的任何任务。

## 第一阶段的任务

尚未建立。GATE-1 通过并与用户同步后，按下面五项建立 Issue 和协议：

1. 组装 1,200 道题、12 种约束的评测题库，选定正式的评测种子和训练种子。
2. 用各家族的替代方法做“不思考时能否答对”的采样，给每道题打上分层标签。
3. 在 Qwen、GPT-OSS、OLMo 三个家族上生成 5 万条训练轨迹，设置 OLMo 的份额和输出上限。
4. 用强模型 API 打标签，并构造反捷径的难例。
5. 生成 200 条开发用和 800 条测试用的黄金集，测试集锁定只读。
