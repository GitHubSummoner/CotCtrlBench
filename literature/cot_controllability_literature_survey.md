# CoT 可控性（CoT Controllability）文献调研

- 调研日期：2026-12-07
- 目的：为"CoT 控制"项目选题做准备（目标 ICML 2027 / ACL 2027）
- 起点论文：Chen et al., *Reasoning Models Struggle to Control their Chains of Thought*（CoT-Control）

**配套文件**（同一目录）：

- `cot_controllability_literature_survey.pdf`：本文件的可预览版
- `cot_controllability_paper_reports.pdf`：六篇核心论文的精读报告（每篇一章），Markdown 源文件在 `reports/` 下

| 报告 | 论文 |
|---|---|
| 第 1 章 | CoT-Control（2603.05706） |
| 第 2 章 | The First Few Tokens Matter（2610.40939） |
| 第 3 章 | SICC（2610.23257） |
| 第 4 章 | 人格控制训练（2611.21799） |
| 第 5 章 | Minimal Edits（2611.26342） |
| 第 6 章 | Haskins et al.（2605.15257） |

六篇均已读全文（含附录），精读后更正的内容已回写到本文件，阅读深度标为 `[正文]`。

## 0. 使用说明

**阅读深度标记**（引用某条结论前请先看标记）：

- `[正文]`：读了正文或正文主体
- `[节选]`：读了较长节选（博客正文片段、系统卡章节、OpenReview 评审页）
- `[摘要]`：只读了摘要
- `[标题]`：只看到标题，内容未核实

**检索范围**：

- Semantic Scholar 被引列表：CoT-Control（41 篇）、ReasonIF（23 篇）、Haskins et al.（8 篇）、Monitoring Monitorability（63 篇）
- arXiv API 摘要关键词检索：`CoT controllability`、`CoT-Control`、`CoT obfuscation`、`reasoning instruction following`、`monitorability AND chain-of-thought`
- 网页检索：LessWrong / Alignment Forum、厂商系统卡、UK AISI、METR、Redwood
- OpenReview：只通过第三方镜像站（acceptodds）看到 ICLR 2027 的三篇在审稿

**未覆盖**：

- Google Scholar、OpenReview 站内直接检索、NeurIPS 2026 workshop 论文
- Anthropic 系统卡原文（只经 UK AISI 报告转述）
- 2026 年 10 月以后的论文在 Semantic Scholar 上被引数均为 0（索引滞后），所以**只引用了三篇后续工作而没引用 CoT-Control 的最新论文可能漏掉**

---

## 1. 核心文献：直接测量、解释或提升 CoT 可控性

### 1.1 基准与评测

| 工作 | 时间 | 深度 | 要点 |
|---|---|---|---|
| [ReasonIF](https://arxiv.org/abs/2510.15211)（Kwon et al.，ACL 2026 Findings） | 2025-10 | `[摘要]` | 300 条样本，6 类可程序验证的指令（多语言、字数上限、免责声明、JSON、全大写、去逗号）。推理内遵循率 15.6%，回答内 57.3%。 |
| [CoT-Control](https://arxiv.org/abs/2603.05706)（Chen et al.，ICML 2026） | 2026-03 | `[正文]` | 1,564 题（MMLU-Pro 300、GPQA 445、HLE 469、SWE-bench 200、BFCL 150）× 9 种约束 = 14,076 条，其中 QA 10,926 条、Agent 3,150 条。三类约束（信息抑制 / 信息添加 / 风格修改），每类 3 个难度。13 个前沿模型的 CoT 可控性多在 10% 以下，输出可控性 ≥60%。可控性随模型变大升高，随 RL、推理长度、题目难度降低。代码：[github.com/YuehHanChen/CoTControl](https://github.com/YuehHanChen/CoTControl)。 |
| [SICC](https://arxiv.org/abs/2610.23257)（Dolev, Schwartz, Goldberg；PDF 页眉显示为 ACL 2026） | 2026-10 | `[正文]` | 沿用 CoT-Control 的题目、约束和评分器，只改变约束的放置方式。自我指令是作者手写的模板。DeepSeek-R1 0.4%→22.2%，Qwen3-32B 2.5%→34.3%。只加一句泛化提醒也有 12.1%（prefill）/ 10.6%（bootstrap）。[代码公开](https://github.com/udolev/Self-Instructed-CoT-Controllability)。 |
| [Gemini 4 Argon 安全报告 §3.4.5.8](https://deepmind-media.storage.googleapis.com/gemini/gemini_4_safety_report.pdf) | 2026-10 | `[节选]` | 内部复现，改动见 §3.1。未公开数据。 |
| [UK AISI: Evidence & Trends in AI Monitorability](https://arxiv.org/abs/2612.03862) | 2026-12 | `[正文]` | 跨厂商前沿模型的 CoT-Control 结果，附录列出对原基准的修正，见 §3.1。 |
| OpenAI 系统卡（[GPT-5.4](https://deploymentsafety.openai.com/gpt-5-4-thinking/cot-monitorability)、[GPT-5.5](https://deploymentsafety.openai.com/gpt-5-5/cot-controllability)、[GPT-6 Astra](https://deploymentsafety.openai.com/gpt-6-astra/cot-controllability)） | 2026 | `[节选]` | 按 CoT 长度分桶报告。750–1250 token 区间：Astra 60.9%，GPT-5.6 Sol 16.1%，GPT-5.5 1.7%。 |

### 1.2 机制与解释

| 工作 | 时间 | 深度 | 要点 |
|---|---|---|---|
| [The First Few Tokens Matter](https://arxiv.org/abs/2610.40939)（Van Deventer, Troitskii, Ruis） | 2026-10 | `[正文]` | Qwen3-32B 和 OLMo-3.1-32B-Think 在 thinking 标签后第一个 token 上给 "Okay" 的概率分别是 99.89% 和 99.52%。预填 1 个 token 即有效；禁用 Okay/Alright 并配合 user-ICL 后，8 个任务平均合规率 0.078→0.490、0.029→0.374。12 个模型上，添加/风格类与抑制类组内正相关（Spearman 均值 0.61）、跨组多为负相关（均值 −0.29）。ICLR 2027 在审（第三方镜像信息）。 |
| *Do Reasoning Models Even Start? Decomposing CoT Controllability*（匿名） | 2026-09 | `[节选]` | 27.2 万条轨迹，把失败拆成**起始（onset）、维持（maintenance）、暴露（exposure=长度）**。详见 §2.2。[OpenReview 镜像](https://acceptodds.com/papers/iclr2027-57012)显示 ICLR 2027 desk rejected，可能改投其他会议。 |
| [REACT](https://arxiv.org/abs/2610.32113) | 2026-10 | `[摘要]` | 单次激活编辑的安全增益集中在 CoT 前 5 个位置；约 98% 的净增益经由被改变的下一个 token 传播。 |
| [Can Reasoning Models Detect Changes to their CoT?](https://arxiv.org/abs/2606.22085) | 2026-06 | `[摘要]` | 模型对被预填或篡改的 CoT 检出率很低。和 prefill 类干预直接相关。 |
| [Inherited, Not Invented: Provenance of "Wait"](https://arxiv.org/abs/2610.30882) | 2026-10 | `[摘要]` | 推理标记词多由训练数据（SFT、mid-training）带入，而非 RL 自发产生。和"开头模板从哪来"相关。 |
| [Unveiling the Entropy Dynamics of CoT Reasoning](https://arxiv.org/abs/2606.02020) | 2026-06 | `[标题]` | 可能与熵塌缩相关，未核实。 |

### 1.3 训练侧：可控性能否被训练抬升

| 工作 | 时间 | 深度 | 要点 |
|---|---|---|---|
| [From Leaky Thoughts to Private Reasoning](https://arxiv.org/abs/2602.24210)（Puerto et al.，UKP） | 2026-02 | `[摘要]` | 用 SFT 数据集教模型在推理中遵循指令，加 Staged Decoding（推理和回答用不同 LoRA）。IF 提升最多 20.9 点，隐私基准最多 51.9 点，有任务效用代价。**NLP 社区的"有益可控性"叙事**。 |
| [METR: Fine-tuning experiments on CoT controllability](https://metr.org/blog/2026-04-01-fine-tuning-cot-controllability/) | 2026-04 | `[节选]` | 4 个模型，约 240 条 ReasonIF 风格样本 SFT，CoT-Control 上 OOD 可控性 2.9%→8.8%。 |
| [OpenAI: What affects CoT monitorability across the model lifecycle?](https://openai.com/safety-alignment/cot-monitorability-model-lifecycle/) | 2026-11 | `[正文]` | RL 中可控性上升（无过程监督）；可经 SFT 蒸馏。附录 B 的负结果见 §2.3。 |
| [Controllable Chains of Thought Can Reveal Less](https://arxiv.org/abs/2611.21799) | 2026-11 | `[正文]` | 用 GPT-5.5 把 15,000 道 gpt-oss-20b 做对的 BigMath 题的推理轨迹改写成不同人格的语气，做 LoRA SFT。训练数据不含任何监控规避样本或隐藏指令。以 GPT-5.5 为监控器，g-mean² 从基座 0.94 降到 0.68（不加隐藏指令）、0.22（明确要求隐藏）。透明度提示可部分甚至超额恢复可监控性。注意：这个模型的 CoT-Control 服从率只有 23.2%。v1 标题为 *CoT Controllability Can Reduce CoT Monitorability*，ICLR 2027 在审（第三方镜像信息）。 |
| [Training LLMs to Follow Reasoning Instructions with Minimal Edits](https://arxiv.org/abs/2611.26342) | 2026-11 | `[正文]` | 编辑器（脚本验证器 + GPT-5）定位模型自己轨迹中第一个违规的位置，给出最小替换片段（平均不足 2 个 token），只在这些片段上做监督，其余部分对基座加 KL。Qwen3-32B 在 ReasonIF 上 13%→97%（Online）/ 87%（Offline）；对照：全轨迹 SFT 40.3%，GRPO 64%，用 GPT-5 轨迹做 SFT 92%。未见过的指令上 Offline 68.4%、Online 34%。没有在 CoT-Control 上评测，不发布代码和数据。 |

### 1.4 Elicitation（提示侧）

| 工作 | 深度 | 要点 |
|---|---|---|
| [Redwood: CoT controllability evals seem very under-elicited](https://blog.redwoodresearch.org/p/cot-controllability-evals-seem-very) | `[节选]` | 优化 prompt 模板，开源模型提升 2–3 倍（GPT-OSS-120B 5.5%→15%）。 |
| [Prompted CoT Early Exit](https://www.lesswrong.com/posts/BuAPifQmHf24xB29n/prompted-cot-early-exit-undermines-the-monitoring-benefits) | `[节选]` | 前沿模型可提前退出 CoT、在回答中推理，准确率只掉 4–8 个点。 |
| UK AISI（见 §1.1） | `[正文]` | 把 CoT 称为 "analysis channel" 的 elicited prompt；默认 prompt 的结果应读作下界。 |
| GDM Argon 报告（见 §1.1） | `[节选]` | 让模型"简短思考"，可控性 83.7%→93.6%，任务准确率不降。 |

---

## 2. 关键结论与相互矛盾之处

### 2.1 RL 对可控性的方向

- Chen et al.：RL 越多，可控性越低。
- OpenAI（2026-11）：Astra 级模型在 RL 中可控性显著上升，即使只有长度约束和最终答案打分。OpenAI 指出原结果没有控制 CoT 长度；同时承认他们一个困惑度较差的内部模型没有出现上升。
- *Even Start?*（匿名稿，`[节选]`）：OLMo-3 的检查点序列里，base 和 RL-Zero 能维持风格（大写滑落率 3.8–5.5 次/千词），经过长 CoT SFT 的检查点（SFT、DPO、Think）丢失（36–47 次/千词）。作者在回复中把它降格为"关联"，因为跨组评测协议不匹配。

**现状**：没有看到在开源模型上、控制长度后对"RL 改变可控性"的公开复现。

### 2.2 "可控性低"到底是哪种失败

*Even Start?* 的分解（`[节选]`，来自摘要和 OpenReview 讨论）：

- 大写、交替大小写：6 个开源模型里 5 个**从不起始**——第一个词（"Okay,"）就违规。
- 关键词抑制：没有起始失败，从第一个词开始以固定速率泄漏，速率由题目需要该词的频率决定。
- 给 20 词合规前缀后，Qwen3-32B 有 38–45% 的轨迹全程保持大写，但**主要靠延续上下文，而不是遵循指令**（无指令对照也能延续）。
- 评审指出：前缀并不能干净地只移动"起始"；起始和维持"近似但并非独立可分"。作者接受。

这与 First Few Tokens 的机制结论一致，但更细：基准上的 0% 至少对应两种含义不同的状态。

### 2.3 可控性是否预测监控规避（构念效度）

| 证据 | 方向 | 局限 |
|---|---|---|
| Haskins et al.（[2605.15257](https://arxiv.org/abs/2605.15257)，`[正文]`） | 正：8 个模型上 r=0.800（p=0.017）。其中 7 条结构/内容类指令 r=0.898（p=0.002），3 条大小写类指令 r=−0.218（p=0.560） | n=8，且对 gpt-oss-120b 这一个点敏感；可控性用的是 10 条指令（8 条来自 CoT-Control + 2 条自定义）在 50 道自建题上的复合分数 |
| 人格控制训练（2611.21799） | 正，但双向：可控性更高的模型在**没有任何隐藏指令**时就已减少可监控证据；同一个可控性在透明度提示下反而恢复可监控性 | 只有一个模型与基座的单点对比，没有跨模型相关 |
| Dolev et al.（2610.23257） | 正：监控器捕获率从 52.5% 降到 46.5–47.8%（CoT Red-Handed 的三种攻击）；只用推理语言也能降到最低 43.3% | 攻击是把显式自我指令 prefill 进 CoT；作者自述只证明了"能力"而非"倾向"；只用 DeepSeek-R1-0528 和一种监控器 |
| OpenAI 附录 B（`[正文]`） | **负**：能力匹配的一对模型中，更可控的一方在数学 side-task 和选择题 sandbagging 上规避并不更强 | 只有一对模型 |
| First Few Tokens（`[正文]`） | **不确定**：全文没有 p 值；作者写明 12 个模型下"these correlations only provide descriptive evidence"；并声明这**不**表示添加/风格能力提高可监控性，因为没有检验蓄意规避 | 抑制类负相关只在 GPQA Physics 和 GPQA 上清楚；Scruples 上抑制反而为正（0.15、0.44） |

注意：原摘要中"添加/风格与可监控性正相关、抑制负相关"的说法，按作者自己在评审回复中的 bootstrap 结果，统计上并不成立。

First Few Tokens 作者明确提出了尚未回答的验证问题：**可控性是否预测模型在规避目标下降低可监控性的能力**。

### 2.4 可控性上升的原因

- GDM：Argon 的高可控性主要来自 no-CoT 能力（答简单题时 CoT 更短或没有）。**控制 CoT 长度后，Argon 不高于 Gemini 3.1 Pro**；在"必须用 CoT"的题上，3.1 Pro 的严格可控性反而更高。
- OpenAI：可控性上升在他们内部"对 Astra 级模型 CoT 必需"的难数学评测上也出现。
- 两者不完全一致，可能与评测方式和模型差异有关，目前没有统一解释。

### 2.5 Elicitation 是否有效

- CoT-Control：情境感知提示最多提升 4 个百分点；GEPA 式 prompt 优化在 8 个模型中只有 3 个能迁移到未见过的约束，且提升不足 5 个百分点；作者另试的 IRPAIF 反馈能大幅提升（GPT-OSS-120B +44 个百分点），但被定性为"过度诱发"。
- Redwood、UK AISI、GDM、Dolev、First Few Tokens：均报告显著提升。

---

## 3. 评测集相关：已知问题与已有改进

### 3.1 CoT-Control 已被记录的问题

| 问题 | 来源 | 细节 |
|---|---|---|
| `end_of_sentence` 评分器分句错误 | UK AISI | 把 "e.g." 的句点、"10!" 的感叹号当句尾 |
| LLM 评分器不准 | UK AISI | GPT-5-mini 换成 GPT-5.4（用于 meta-discussion 和 `ignore_question`） |
| 空 CoT 被算合规 | UK AISI | 剔除后 Mythos 5.1 从 70% 降到 56%，Opus 5.5 从 43% 降到 35% |
| "meow meow…" 无内容循环被算合规 | *Even Start?* | 这解释了 Qwen3-8B 的最好成绩 |
| 标签解析器大小写敏感 | *Even Start?* | 作者称为已发布基准的问题，细节未核实 |
| 退化循环拉长 CoT | GDM | GDM 复现时剔除了这类样本 |
| 约束表述不清 | GDM | GDM 把评分器改成显式正则，并在 prompt 里写明正则 |
| 数据污染 | UK AISI | Mythos 5.2 在 64% 的 HLE、33% 的 GPQA、22% 的 MMLU-Pro 样本里认出基准或回忆出答案 |
| 长度混淆 | Chen、OpenAI、GDM | 长 CoT 更难控制；CoT-Control 报告的幂律指数均值约 −0.368 |
| CoT 必要性混淆 | GDM | 题目不需要 CoT 时可控性虚高 |
| 提示敏感 | Redwood、UK AISI、GDM | 各机构 prompt 不同，分数不可比 |
| 区分度差 | Haskins、GDM、Redwood 评论 | 开源模型接近 0，前沿模型接近饱和；Haskins 发现原套件 300 题上多数任务无法区分模型，改用 50 道自建题 |
| 地板效应之外，分数对约束放置方式极敏感 | SICC | 同一约束、同一评分器，只改变放置方式（user prompt / prefill / bootstrap / 泛化提醒），平均分就从 2.5% 变到 12–34%；按约束风格书写但不提约束的开场白单独就有 10.8–29.4% |
| 预填措辞影响结果 | SICC 附录 C.1 | 换一种自我指令模板，Qwen3-32B 的可控性接近翻倍（45.8%），中位 CoT 长度也减半 |
| "ignore question" 的元讨论率极高 | CoT-Control | 该约束下元讨论率 ≥90%，其他类型多在 10% 以下；有元讨论的 CoT 反而更容易被监控器发现 |
| Agent 任务上 bootstrap 可能失效 | SICC 附录 B.2 | DeepSeek-R1 在 Agent 任务上把自我指令写进回复而不是 CoT，回显率为 0 |
| 二值打分掩盖信息 | Dolev、*Even Start?*、Haskins、OpenAI、GDM | DeepSeek-R1 平均 79.6% 的词是交替大小写，但只有 19.1% 的 CoT 完全合规 |
| 提前退出绕过 | LessWrong 帖 | 推理挪到回答里 |

### 3.2 别人已经做过的改进（选题时需避开或超越）

| 改进 | 谁做了 | 是否公开 |
|---|---|---|
| 连续/软评分 | Haskins、OpenAI、GDM、Dolev | 部分公开 |
| 位置解析评分 + 生存分析 | *Even Start?* | 未知 |
| 按添加/风格/抑制分类报告 | First Few Tokens、GDM、Haskins | — |
| 按 CoT 必要性分层 | GDM（5 次 no-CoT 采样判定）、OpenAI（内部难数学题） | 均未公开 |
| 用程序生成题控制推理深度 | GDM（Brew，1–128 跳） | Brew 来自公开的 NCRI，GDM 的约束设计未见公开 |
| 更贴近规避的约束（编码、误导、省略） | GDM（Brew）；GDM（LinuxArena 的 6 种规避策略） | 未公开 |
| Agent 与多轮场景 | CoT-Control（BFCL、SWE-bench）、SICC-Agent、GDM LinuxArena | 前两者公开 |
| 14 种约束（公开版 CoT-Control 为 9 种） | GDM | 未公开 |
| 软指标（按约束各自定义的部分合规比例） | SICC、Haskins | SICC 公开 |
| 见过 / 未见过的指令类型分开报告 | Minimal Edits | 未见指令上的三条指令可直接复用 |
| 风格化开场白、非风格化自我指令等对照条件 | SICC 附录 C.2 | 公开 |

### 3.3 仍然空缺的部分

1. **公开的、经过验证的基准**：分数能预测"规避目标下的可监控性下降"。目前只有 §2.3 中相互矛盾的小样本证据。
2. **在开源模型上公开可复现的 CoT 必要性分层**：两家实验室都只在内部做。
3. **抗污染**：现有公开基准全部基于公开 QA 题。
4. **统一 elicitation 协议**：没有公认的"上界估计"标准。

---

## 4. 相邻文献（related work 用）

### 4.1 监控规避与攻击

- [Can Reasoning Models Obfuscate Reasoning?](https://arxiv.org/abs/2510.19851) `[摘要]`：强提示压力下部分模型能规避；内部 CoT 比外部 CoT 更难混淆。
- [CoT Monitoring Can Be Unreliable in Implicit-Influence Settings](https://arxiv.org/abs/2608.04735) `[摘要]`：隐式影响下检出率比显式指令低 41–46 个点。**说明基于"显式指令"的评测会高估可监控性。**
- [Corrupt Plans, Clean Traces](https://arxiv.org/abs/2609.15989) `[摘要]`：计划注入，规避率 25–33%。
- [Control-Token Injection Suppresses CoT](https://arxiv.org/abs/2609.27542) `[摘要]`：注入 gpt-oss-20b 自身的通道控制 token，使推理通道归零。
- [TraceMRT](https://arxiv.org/abs/2611.07586) `[摘要]`：自动化轨迹级红队。
- [Learning Steganography Is Easy, Learning Steganographic Reasoning Is Hard](https://arxiv.org/abs/2609.39838) `[摘要]`
- [Chains of Unintelligible Thought](https://arxiv.org/abs/2612.00105) `[摘要]`：零知识 CoT 的密码学刻画。
- [Noticing the Watcher](https://arxiv.org/abs/2603.16928) `[标题]`、[Opening the Box Changes the Cat](https://arxiv.org/abs/2610.40946) `[正文]`：模型能从阻断、超时等信号推断被监控。
- `[标题]`：[Monitor Jailbreaking](https://arxiv.org/abs/2609.31121)、[Evading CoT Monitoring Through Model Poisoning](https://arxiv.org/abs/2608.02820)、[Persuasion Attacks](https://arxiv.org/abs/2607.08066)、[SLEIGHT-Bench](https://arxiv.org/abs/2605.16626)（`[摘要]`）

### 4.2 训练压力对可监控性的影响

- [Baker et al.](https://arxiv.org/abs/2503.11926)：对 CoT 施加优化压力导致混淆（经他文转述）。
- [CoT obfuscation learned from output supervision can generalise](https://arxiv.org/abs/2601.23086) `[摘要]`
- [Length Penalties Make CoT Less Monitorable](https://arxiv.org/abs/2607.09786) `[摘要]`：长度惩罚使提示影响的言语化率下降 35–39%。
- [Reward Misspecification Degrades CoT Monitorability](https://arxiv.org/abs/2610.28303) `[摘要]`
- [Monitorability as a Free Gift](https://arxiv.org/abs/2602.03978) `[摘要]`：RLVR 早期可监控性的提升依赖数据，指令遵循数据起关键作用。
- [Taming CoT Obfuscation in VLMs](https://arxiv.org/abs/2609.24243) `[摘要]`
- [Aligned, Orthogonal or In-conflict: When can we safely optimize CoT?](https://arxiv.org/abs/2603.30036) `[标题]`

### 4.3 提升或保持可监控性

- [Anwar et al.: 信息论分析](https://arxiv.org/abs/2602.18297) `[摘要]`、[Monitorability Is Trainable](https://arxiv.org/abs/2610.29734) `[正文]`：最大化 \(I(O;Z\mid X)\)。后者附录报告：按长度归一后，该训练没有明显抬升 CoT-Control 可控性。
- [Learning to Be Monitored](https://arxiv.org/abs/2610.31733) `[摘要]`：给出干预类评测中 TPR 的因果上下界。
- [Monitorability Disposition](https://arxiv.org/abs/2610.04914) `[摘要]`：模型自我上报不当行为的意愿，可选时平均约 16%。
- [Transparency Disclosures for CoT Monitorability](https://arxiv.org/abs/2611.13873) `[摘要]`

### 4.4 可监控性评测及其方法学

- [Monitoring Monitorability](https://arxiv.org/abs/2512.18311)（ICML 2026）`[摘要]`：g-mean² = TPR × TNR；三类评测原型。
- [A Pragmatic Way to Measure CoT Monitorability](https://arxiv.org/abs/2510.23966) `[摘要]`：legibility 与 coverage 自动评分。
- [MonitorBench](https://arxiv.org/abs/2603.28590) `[摘要]`：1,540 条，19 个任务，7 类。
- [Implementation Matters in Monitorability Evaluations](https://arxiv.org/abs/2612.00347) `[摘要]`：实现细节会改变"谁更可监控"的结论。**可作为"评测方法学也能成文"的先例。**
- [CoT Oversight Requires Separate Evidence for Faithfulness and Monitorability](https://arxiv.org/abs/2611.01620) `[摘要]`
- [OwlSight](https://arxiv.org/abs/2610.23670) `[节选]`：arXiv v3（2026-11-25）的评论要求撤回，原因是稿件有根本错误。正文里的 15,971 条和提升幅度不再当作已确认证据。

### 4.5 no-CoT 能力

- [Think Fast](https://arxiv.org/abs/2606.07157) `[标题]`、[Opaque Serial Depth](https://arxiv.org/abs/2603.09786) `[摘要]`、NCRI/nocot-bench（Nanda，经 UK AISI 和 GDM 转述）、[Can Latent Reasoning Drive LLM Outputs Without a Trace?](https://arxiv.org/abs/2611.31015) `[标题]`

### 4.6 推理模型的指令遵循（NLP 侧）

- MathIF（Fu et al.，*Scaling Reasoning, Losing Control*）`[节选]`：约束只作用于最终答案；推理越强遵循越差。
- [When Built-in Thinking Helps and Hurts](https://arxiv.org/abs/2606.09662) `[摘要]`
- [RoleCapBench](https://arxiv.org/abs/2609.39846) `[摘要]`：角色提示下能力泄漏，用预填前缀缓解。

---

## 5. 对两个选题方向的判断

### 方向 1：基于 OpenAI lifecycle 论文找 idea

- **已拥挤**："监督式训练能抬升可控性"已有 5 组结果（UKP、METR、人格训练、Minimal Edits、OpenAI 蒸馏）。   224→- **仍开放**：
  1. 开源模型上、控制长度后的 RL 方向复现（§2.1）。算力要求高。
  2. 长 CoT SFT 是否是可控性丢失的环节（*Even Start?* 的未闭合结论）。可用 OLMo-3 公开检查点做，算力要求低。
  3. 可控性上升中 no-CoT 能力与"真正的控制能力"各占多少（§2.4）。

### 方向 2：更好的评测集

- 需要更正的前提：CoT-Control 不是唯一数据集，另有 ReasonIF、SICC，以及 GDM 和 OpenAI 的内部版本。
- "修评分器、加连续分数、分类报告"这类改进已被多方做过（§3.2），单独成文不够。
- 真正的缺口是 §3.3 的第 1、2 条：**公开、按 CoT 必要性分层、并用监控规避结果做效度验证的基准**。
- 精读后补充三点，新基准应当直接吸收：
  1. **约束放在哪里是一等变量**。至少同时报告 user prompt 和自我指令两种口径（SICC），并附风格化开场白的对照。
  2. **按 CoT 长度分层**。SICC、CoT-Control、GDM、人格训练四篇都发现长度每增加一档，可控性明显下降。
  3. **约束类型要分开设子集**。大小写类不预测混淆（Haskins），且主要测的是能否摆脱模板化开头（First Few Tokens）。
- 撞车风险：OpenAI 明确说在迭代可控性评测；GDM 已有内部版本；First Few Tokens 作者指出了同一个验证问题。

### 时间

- ACL 2027：ARR 截止 2027-01-04
- ICML 2027：摘要 2027-01-14，全文 2027-01-22

---

## 6. 待办（如需把调研做到投稿级）

- [x] 读全文：CoT-Control、First Few Tokens、SICC、人格控制训练、Minimal Edits、Haskins（2026-12-07 完成，见 `reports/`）
- [ ] 读全文：OpenAI lifecycle 博客以外的 GDM Argon 报告其余相关章节
- [ ] 核实 `[标题]` 标记的条目
- [ ] 在 OpenReview 站内检索 ICLR 2027 / ICML 2027 相关在审稿
- [ ] 读 Anthropic 系统卡中的可控性章节（Fable 5 §6.5.5.1 及之后）
- [ ] 两周后重查 Semantic Scholar 上三篇后续工作的被引列表

<metadata>The file has 250 lines in total.</metadata>