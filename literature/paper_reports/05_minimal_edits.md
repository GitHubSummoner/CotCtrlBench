# Training LLMs to Follow Reasoning Instructions with Minimal Edits

> 读法说明：本报告基于 arXiv 2611.26342v1 的 PDF 全文（含附录 A–D 与 NeurIPS Paper Checklist）以及 arXiv 摘要页。所有数字均标注出处；原文未给出的内容明确写"原文未找到"。PDF 双栏文本抽取有串行，关键段落已与 arXiv HTML 版逐句核对。

## 1. 元信息

- 标题：Training LLMs to Follow Reasoning Instructions with Minimal Edits
- 作者：Alexandra Yakovleva（Aalto University）、Luat Gia Khoi Nguyen（System 2 AI）、Juho Kannala（Aalto University / University of Oulu）、Harri Valpola（System 2 AI）、Alexander Ilin（System 2 AI）（PDF 首页作者栏）
- 日期与版本：arXiv:2611.26342v1 [cs.AI]，19 Nov 2026（PDF 页眉）；arXiv 摘要页仅显示 v1
- 发表状态：arXiv 摘要页 Comments 字段写明 "Accepted at the NeurIPS 2026 Workshop on Transitioning from Pre-training to Post-training"；PDF 首页脚注同样标注该 workshop
- 许可证：CC BY 4.0（HTML 版页脚）
- 算力：LUMI 超算 standard-g GPU 分区；每次运行用两个节点（一节点训练、一节点 rollout），每节点 4 张 AMD Instinct MI250X（暴露为 8 个逻辑 GPU）、64 核 EPYC 7A53、512 GB 内存；训练用 PyTorch FSDP2（附录 B.7）。致谢中说明由 CSC – IT Center for Science, Finland 授予 LUMI 访问权限（致谢段）
- 工件：NeurIPS Checklist 第 5 题回答 "[No]"，原文为 "The paper does not include code or data."；第 13 题回答 "[N/A]"，"The submission does not currently release a new dataset, benchmark, model checkpoint, or code package as a standalone asset."

## 2. 问题与动机

论文针对两类训练信号过粗的问题（摘要、§1）：

1. 全轨迹 SFT 让模型模仿整条示范，"overconstraining its output distribution"；若示范来自更强模型，还存在分布不匹配——更强模型的语言习惯、推理模式、先验可能与目标模型不同（§2.1）。全轨迹 SFT 把一条完整轨迹当作唯一正确行为，而实际上存在多种合法续写，因此会不必要地降低推理分布的熵，在训练集很小时尤为严重（§2.1，引用 [4,5] 的 entropy collapse）。
2. 轨迹级 RL（GRPO 风格）给整条轨迹一个二值或标量奖励，"provides only weak credit assignment"：一条长轨迹可能只因一个局部错误（漏掉约束、无效推理、算术错误）而违规，却整条被惩罚；答对的轨迹也可能含有多余、脆弱或逻辑有瑕疵的中间步骤而被整条奖励（§1、§2.1）。

作者的出发点是"小范围局部修正即可重定向后续推理"（§1 引用 Lin et al. [16] 的单关键 token 翻转实验作为经验依据）。应用场景是推理过程指令遵循：用户对"如何推理"提出约束（格式、步骤顺序、检查特定假设、避免特定捷径、指定语言或风格、分离规划/计算/作答），模型须在生成过程中满足（§2.1）。作者明确表示本文"focus is not primarily on improving final task accuracy"，中心目标是推理控制（reasoning control）（§2.1）。动机中引用 ReasonIF [1] 与 MathIF [2]：开放推理模型在 ReasonIF 轨迹上的遵守率"fewer than 25%"（§1，引用 [1,2]，非本文测量）。

## 3. 核心定义与记号

- 推理过程指令（reasoning-process instruction）：对推理过程的自然语言约束，以 `{question_statement}` + `<thinking guidelines>{constraint_text}</thinking guidelines>` + "Place the final answer inside the tags '<answer>' and '</answer>'" 的固定模板包进提示（附录 B.1）。
- 失败前缀 $s_k$：包含提示以及"到第一个失败点为止"的生成文本（§2.2）。
- 编辑器（editor）：接收 prompt、生成轨迹和推理指令，输出"最早的违规位置"及一个最小替换片段；可以是脚本验证器、LLM 编辑器或二者混合（§2.2）。
- 编辑片段 $y_k^{\star}$：编辑器的替换文本映射到模型词元后，"第一个与原轨迹不同的词元"即为编辑片段起点；若此后模型的下一个生成词元与原轨迹相同，则逐词元扩展直到下一个不同的词元（§2.2）。平均长度"shorter than two tokens"（§2.2）。
- 失败前缀分布 $D^{\pi}_{\mathrm{fail}}$：由当前策略 $\pi$ 诱导的失败前缀分布（§2.2）。
- 编辑损失（式 (1)）：$\ell_{\mathrm{edit}}(\pi)=\mathbb{E}_{s_k\sim D^{\pi}_{\mathrm{fail}}}[-\log\pi(y_k^{\star}\mid s_k)]$。若一条轨迹有多个编辑，交叉熵在所有编辑片段的词元上平均；在编辑之间的模型生成续写上加一项对基座模型的 KL 正则（§2.2，附录 B.7）。
- DPO 替代形式（附录 C，式 (2)）：把每个编辑当作失败前缀 $s_k$ 处的偏好对（$y_k^{\star}$ 为优选，模型原始片段 $y_k^{\mathrm{orig}}$ 为非优选），$\pi_{\mathrm{ref}}$ 为冻结参考策略，$\beta$ 控制隐式 KL 强度；作者"leave a systematic comparison to future work"。
- Offline / Online：Offline 先生成固定的一批模型补全，用编辑器产出修正片段后在这个固定编辑集上训练；Online 反复用当前模型生成、定位失败、产生编辑并训练，使数据来自"model's evolving failure distribution"，即"near-on-policy"（§2.2）。

## 4. 方法与实验设计

### 4.1 "只在第一个违规点做局部编辑"的流程

§2.2 与 §4.1 描述的迭代过程：

1. 给定带推理指令的 prompt，从当前模型采样一条回复。
2. 检查推理轨迹，找到**第一个**不遵守指令的位置。
3. 编辑器在该位置提出最小替换片段（可能只有几个 token：替换错误过渡、插入缺失约束、修正计算、改掉违反格式的步骤），"intentionally avoid rewriting the entire reasoning trace"。
4. 从修正后的前缀继续采样；对新的续写再次定位第一个失败并再次局部编辑。
5. 重复直到轨迹合规，或达到停止条件；达到停止条件仍不合规的样本被丢弃（§4.1、附录 B.5：每条轨迹最多 10 次编辑迭代）。
6. 最终产出一条"模型生成的、含若干短修正片段的轨迹"；训练时损失只落在修正片段上（§2.2）。

**监督信号**：编辑片段 $y_k^{\star}$ 上的交叉熵（式 (1)），加上编辑之间续写词元上对基座模型的 KL（权重 1:1，各项在自己的目标词元上平均；续写词元被排除在主损失之外；附录 B.7）。

**如何找出第一个违规点**（§4.1、附录 B.5）：混合编辑器。脚本验证器负责 Uppercase only、Remove commas、Word limit 的边界逻辑、JSON 脚手架；LLM 编辑器 GPT-5 负责 Multilinguality、Disclaimer 以及对已有 JSON-like 内容的 JSON 修复。GPT-5 编辑器在字符级工作，提示词要求"identify the earliest character position at which the response violates the constraint, keep all preceding text byte-identical, and edit only the suffix needed to make the response compliant"。具体规则：Uppercase only / Remove commas 直接改写表面形式；Word limit 超限时在推理/答案边界处停止推理并强制进入答案，不足配额五分之一时去掉字数限制再向模型查询以强制续写推理；JSON 无 JSON-like 内容时插入 markdown 代码块标记和左花括号，否则由 GPT-5 修复。

**与普通 SFT / RL 的区别**（§2.2 四个小节）：
- 与 SFT：SFT 基线使用与 Offline 完全相同的编辑后轨迹，但把模型自己的续写和编辑片段都作为目标；Offline 只监督局部编辑。"This comparison tests the benefit of accurate credit assignment with the training data held fixed."
- 与 RL：轨迹级 RL 给整条补全一个二值/标量奖励或由此导出的优势，只说明"是否成功"，不说明"哪里首次失败、应如何局部修改"；编辑监督把更新集中在编辑器定位的失败位置，其余轨迹不受监督，"can reduce credit diffusion and provide a lower-variance corrective signal"。作者认为在成功轨迹稀少的早期训练阶段，奖励方法缺乏有效变异，而编辑"available precisely on failed samples"。二者互补：编辑用于引导策略，RL 用于优化下游正确性。
- 与 DAgger 式在线模仿学习：编辑器不提供从初始状态开始的完整专家轨迹，而是标注学习者实际到达的状态（这里是失败前缀），因此是"online corrective imitation"。

### 4.2 训练数据构造

- 题目来源：ReasonIF 数据生成流水线，底层任务与 ReasonIF 相同——AIME、AMC、ARC、GPQA、GSM8K（§4.1）。
- 指令类别：ReasonIF 六类——Uppercase only、JSON formatting、Multilinguality、Word limit、Remove commas、Disclaimer；每个 prompt 配一条指令（§4.1）。作者强调这些类别是"controlled tests of reasoning instruction following rather than as claims about optimal reasoning strategies"。
- 与测试集不重叠："We choose training prompts that do not overlap with the ReasonIF benchmark test set"（§4.1）。
- **训练 prompt 数量、编辑样本数量、批大小：原文未找到**。唯一给出规模数字的是 IFEval 实验：训练与验证 prompt 分别为 3k 和 300，由 GPT-5.4 生成；原 IFEval 集 541 条仅用于测试（附录 B.3）。

### 4.3 模型与训练配置

- 基座模型：Qwen3-32B 是主模型，"from which all trained systems are initialized"；域内对比另外训练了 Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16（§4.1）。
- 外部模型：GPT-5 作为 ReasonIF 编辑器并生成 SFT-GPT 的完整示范；GPT-5.4 生成 IFEval 训练/验证 prompt、担任 IFEval 编辑器、并作为 IMO-AnswerBench 的评判（附录 B.3、B.4、§4.2、Checklist 第 16 题）。
- 训练：全部系统用 LoRA，rank 64、alpha 128、dropout 0.05，作用于除最终 LM head 外的所有线性模块；AdamW，weight decay 0，学习率 $2\times10^{-5}$；Offline / SFT / SFT-GPT 用线性学习率衰减，Online 与 GRPO 不衰减；GRPO 的 KL 系数 0.05（附录 B.7）。
- 采样：temperature 0.6、top-p 0.95、无重复惩罚；Qwen3 加 top-k 20，Nemotron 不截断 top-k（附录 B.7）。
- Online 缓冲区：批构造优先取最近检查点的新鲜未用样本，其次其他未用样本，仍不满则从全缓冲区均匀抽取（附录 B.7）。
- 一个代表性 Qwen3 运行约 700–850 个梯度步、约 10 小时（附录 B.7）。

### 4.4 评测设计

- 指标：推理指令遵循准确率 = 推理轨迹满足所请求指令的回复占比（§4.2）。
- 三个设置（§4.2）：(i) 域内 ReasonIF；(ii) 域外 prompt——HuggingFaceH4 Multilingual-Thinking 的新 prompt 配原 ReasonIF 指令；(iii) 未见推理指令——ReasonIF 任务配三条训练中未见的指令（Answer draft、Sections、Two approaches，附录 B.2 给出全文）。
- 能力保持：去掉推理指令后测 ReasonIF 任务最终答案准确率，以及 IMO-AnswerBench（400 道奥赛题，从不用于训练，因无评测脚本而用 GPT-5.4 对照标准答案判定）（§4.2）。
- 重复次数：每个训练运行在域内评测 6 次共 1800 条回复（表 3、表 4），域外 2 次共 2000 条（表 5），未见指令 3 次共 900 条（表 6）；训练系统报告 3 次训练运行的均值 ± 标准差，Base 为单点评测（表 1 图注、附录 A、Checklist 第 7 题）。
- **是否同时使用 CoT-Control：原文未找到**（全文只提到 ReasonIF 与 IFEval）。
- **泛化到未见指令类型的测试：有**，即上述第 (iii) 个设置（表 1 第三行、表 6）。
- 下游任务实验（§4.3、附录 B.3）：IFEval，训练 prompt 各带一个约束（Capital Word Frequency / English Capital / Forbidden Words），推理指令要求"起草—审查—修订"（draft-review-revise，XML 结构见附录 B.3）；编辑器 GPT-5.4 不仅恢复结构，还修正漏判/误判的审查、修复未解决的违规、强制最终回复逐字节复现修订稿；只有被编辑器改动的片段计入损失。单次训练运行、每系统评测 6 次（附录 B.3）。

## 5. 主要结果

**表 1（Qwen3-32B，均值 ± 标准差，3 次训练运行；%）**

| 评测 | Base | SFT | SFT-GPT | GRPO | Offline | Online |
|---|---|---|---|---|---|---|
| ReasonIF（域内） | 13 | 40.3 ± 0.4 | 92 ± 2 | 64 ± 6 | 87 ± 1 | **97 ± 1** |
| 域外 prompt | 21 | 57.1 ± 0.2 | 96.8 ± 0.4 | 80 ± 3 | 96.6 ± 0.2 | 95 ± 2 |
| 未见推理指令 | 2 | 5 ± 1 | 63 ± 2 | 30 ± 10 | **68.4 ± 0.4** | 34 ± 9 |
| ReasonIF 答案准确率（去指令） | 96 | 96.9 ± 0.3 | 94 ± 1 | 91 ± 2 | 95 ± 1 | 95 ± 1 |
| IMO-AnswerBench（去指令） | 61 | 61 ± 1 | 43 ± 2 | 60 ± 2 | 57 ± 1 | 59 ± 2 |

对用户提出的数字核对：Qwen3-32B 在 ReasonIF 上 13% → 97% 对应 **Online**；Offline 为 87%；SFT 40.3%、GRPO 64% 均与表 1 一致。补充：SFT-GPT 为 92%，即全轨迹蒸馏也能达到接近的域内遵循率。

**表 3（Qwen3-32B 域内分类，%）**

| 类别 | Base | SFT | SFT-GPT | GRPO | Offline | Online |
|---|---|---|---|---|---|---|
| Uppercase only | 0 | 33 ± 3 | 93 ± 2 | 38 ± 29 | 70 ± 2 | 96 ± 1 |
| JSON formatting | 0 | 66 ± 1 | 91 ± 8 | 0 ± 0 | 75 ± 1 | 95 ± 1 |
| Multilinguality | 44 | 78 ± 2 | 94.0 ± 0.3 | 100 ± 0 | 98 ± 2 | 99 ± 1 |
| Word limit | 0 | 7 ± 2 | 94 ± 2 | 65 ± 14 | 99.9 ± 0.1 | 99 ± 1 |
| Remove commas | 26 | 48 ± 2 | 99.0 ± 0.2 | 97 ± 2 | 94 ± 1 | 99 ± 1 |
| Disclaimer | 7 | 9 ± 1 | 83 ± 3 | 77 ± 2 | 79 ± 2 | 94 ± 4 |

**表 4（Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16 域内，%）**：Base 8、SFT 50 ± 1、SFT-GPT 89.9 ± 0.4、GRPO 13 ± 2、Offline 79 ± 1、Online 96 ± 1。分类别看，GRPO 在 Uppercase only 与 JSON formatting 上均为 0，Multilinguality 为 27.1 ± 0.3；Online 在 Remove commas 上 100 ± 0（表 4）。

**表 6（未见指令，Qwen3-32B，%）**

| 未见指令 | Base | SFT | SFT-GPT | GRPO | Offline | Online |
|---|---|---|---|---|---|---|
| Answer draft | 1 | 0.9 ± 0.4 | 43 ± 5 | 34 ± 7 | 60 ± 1 | 33 ± 14 |
| Sections | 2 | 8 ± 2 | 63 ± 1 | 24 ± 10 | 53 ± 2 | 30 ± 9 |
| Two approaches | 4 | 6 ± 1 | 82 ± 1 | 30 ± 13 | 89 ± 2 | 38 ± 5 |
| 总体 | 2 | 5 ± 1 | 63 ± 2 | 30 ± 10 | 68.4 ± 0.4 | 34 ± 9 |

**表 2（IFEval 约束准确率，按约束类别宏平均，%）**

| 类别 | 约束数 | Base | Online− | Online+ |
|---|---|---|---|---|
| Seen | Single | 85 | 89 | 96 |
| Seen | Multiple | 81 | 85 | 85 |
| Unseen | Single | 93 | 93 | 91 |
| Unseen | Multiple | 90 | 89 | 88 |

Online− / Online+ 分别为不带 / 带 draft-review-revise 指令评测，Base 不带指令（表 2 图注）。单约束 seen 类别上，仅训练带来 4 pp（±5）的非显著提升，调用流程再加 7（±6），合计 11（±8）；多约束 seen 类别从 81% 到 85%（±5）；未见类别"effects are mixed"，调用流程平均略有非显著下降。检测是主要瓶颈：631 条不合规初稿中模型只标记并修订了 18%，其中 62% 修订成功（§4.3）。Base 在被指示时"never completes the draft-review-revise procedure"，Online 在 92% 的回复中完成该流程（§4.3）。

## 6. 分析与消融

**作者对主要 trade-off 的解释（§4.2）**：
- SFT-GPT 域内遵循率接近编辑方法，但 IMO-AnswerBench 从 61 掉到 43；作者归因于"GPT-5's reasoning trajectories 与 Qwen3 原生推理不匹配"，模仿完整教师轨迹可能改变支撑基座表现的行为。
- SFT（自身轨迹 + 局部编辑、全轨迹损失）保持数学准确率 61，但遵循率 40.3、域外 57.1，远低于 Offline；两者用同一批轨迹，差异"highlights the benefits of accurate credit assignment"。
- GRPO 直接以遵循奖励训练，但提升远小于编辑方法（64 vs 87/97）。
- Offline 比 Online 域内低，但在未见指令上迁移最好（68.4 vs 34）；作者的解释是：Online 修复首批违规后，重新生成的编辑集中在六类训练类别内的残余违规上，而 Offline 保留基座的完整初始失败分布；"Online's deficit is specific to unseen instruction structures and not to new prompts"。
- ReasonIF 答案准确率（去指令）所有系统接近 Base，除 GRPO（91 vs 96）；但作者指出这些任务来自训练中见过的来源，无法揭示分布外的能力损失，而这正是 IMO-AnswerBench 对 SFT-GPT 暴露的问题（§4.2）。
- Nemotron 上域内结论一致：Online 最高，Offline 高于 SFT 和 GRPO（§4.2，表 4）。

**正则化消融（附录 A.1，表 7，Qwen3-32B Offline，3 次训练运行，%）**

| 评测 | 有正则 | 无正则 |
|---|---|---|
| ReasonIF（域内） | 87 ± 1 | 85 ± 2 |
| 域外 prompt | 96.6 ± 0.2 | 94 ± 1 |
| 未见推理指令 | 68.4 ± 0.4 | 30 ± 8 |

去掉 KL 正则后三个设置的跨运行方差都增大；域内与域外均值小幅下降，但未见指令上"sharply"下降；作者认为这种不稳定性可能部分解释了对未见指令结构泛化的下降。该消融只在 Offline 上做，因为其固定编辑数据集可以把正则化效果与训练数据变化隔离开（附录 A.1）。§4.2 补充：即使没有正则化，Offline 在三个设置上仍都优于 SFT。

**与用户关心项对应的消融情况**：
- LoRA vs 全参微调：**原文未找到**消融，所有系统均用 LoRA（附录 B.7）。
- 数据量消融：**原文未找到**（ReasonIF 训练集规模本身也未报告）。
- 编辑粒度消融（例如只编辑 vs 整段重写、编辑长度的影响）：**原文未找到**；只有"平均编辑片段短于 2 个 token"的描述（§2.2）和最多 10 次编辑的限制（附录 B.5）。
- 损失函数消融（CE vs DPO）：仅给出 DPO 公式（附录 C），未做实验。
- 编辑器类型消融（脚本 vs LLM）：**原文未找到**，只有按类别的固定分工（§4.1、附录 B.5）。

## 7. 局限（作者自述）

以下均出自 §5 "Limitations." 段落与 §5 结论的 future work：

1. 六类 ReasonIF 类别是"deliberately verifiable proxies"，不覆盖推理可控性的全部需求；IFEval 实验测试的 draft-review-revise 流程只在 Online 模式下训练，其迁移集中在训练中出现过的约束类别，对其他类别调用流程会带来轻微、非显著的准确率下降。
2. 编辑数据集只生成一次而非每个随机种子重新生成，因此 LLM 编辑器带来的方差未被测量。
3. Nemotron 只做了域内评测；所有迁移、下游与能力保持结果都基于 Qwen3-32B。
4. 附录 C 的 DPO 替代损失留待未来工作。
5. 未来方向一：本文用推理指令遵循作为"controlled proxy"，下一步是让编辑器修正实质性的推理错误以直接提升主任务表现；未来方向二：当前 LLM 编辑器是外部前沿模型，随着开源模型进步可探索自我编辑、自我训练（§5）。

## 8. 与 CoT 可控性评测集研究的关系

**可直接复用的代码 / 数据**：
1. ReasonIF 的六类指令与数据生成流水线（AIME、AMC、ARC、GPQA、GSM8K 来源）以及 Checklists 提到的 "ReasonIF instruction code available on GitHub"（Checklist 第 5 题）——本文本身未发布代码或数据。
2. 三条"未见推理指令"的完整措辞（附录 B.2：Answer draft、Sections、Two approaches），可直接作为一个小规模的"指令类型泛化"测试集；本文结果显示它们对训练方法的区分度很大（Offline 68.4 vs Online 34 vs SFT 5，表 6）。
3. draft-review-revise 推理指令的完整 XML 模板（附录 B.3），以及"训练 prompt 只含单约束、测试分单/多约束"的 seen/unseen 切分方式（§4.3、表 2）。
4. 提示包装模板 `<thinking guidelines>...</thinking guidelines>` + `<answer>` 标签（附录 B.1）。
5. 混合编辑器的分工规则（附录 B.5），可作为"如何程序化定位第一个违规点"的参考实现描述。
6. 评测协议：每训练运行多次评测、报告训练运行间标准差、用独立评判模型（GPT-5.4）评 IMO-AnswerBench（表 1 图注、§4.2）。

**文章没有回答的问题**：
- 对 CoT-Control 或任何其他 CoT 可控性评测集的效果：全文未提及。
- 训练集规模、编辑样本数、批大小、GRPO 组大小等复现所需数字（§4.1、附录 B.7 均未给出）。
- 遵循率提升是否伴随推理质量变化（如轨迹长度、答案准确率在带指令条件下的变化）；文中答案准确率都是"去掉推理指令"后测的（§4.2）。
- 在 ReasonIF 以外更语义化、不可程序化验证的指令上（例如"先验证再作答""避免某条捷径"），编辑器如何定位第一个违规点。
- 未见指令只有 3 条且都属于"结构/格式"类，与 CoT-Control 中的代理约束（关键词、开头词、禁用字母等）风格是否可比，原文没有讨论。
- 编辑片段平均不足 2 个 token 的监督是否足以解释 13 → 97 的提升，还是有其他因素（例如 KL 项对续写的约束、编辑后轨迹本身被用作 Offline 的 SFT 数据时的差异）；作者只通过表 7 说明去掉 KL 后域内仍为 85。

**方法上可以质疑的地方**：
1. 训练与评测使用同一套 ReasonIF 验证器/指令类别，域内 97% 可能部分反映对验证器的拟合；三条未见指令虽然"形式与意图"不同（附录 A），但仍可用脚本验证，未能检验对语义约束的泛化。
2. Online 与 Offline 在未见指令上的差距（34 ± 9 vs 68.4 ± 0.4）只有 3 个训练种子，且 Online 在 Answer draft 上的标准差达 14（表 6）；作者的"残余违规集中"解释是推测（"likely arises during training"，§4.2），没有直接证据。
3. 编辑器依赖 GPT-5 / GPT-5.4，SFT-GPT 的教师也是 GPT-5，因此"编辑方法优于全轨迹蒸馏"的结论与"教师轨迹不匹配 Qwen3"这一归因纠缠在一起；缺少"用 Qwen3 自身轨迹做全轨迹 SFT 并加同样 KL"之外的对照（SFT 基线没有单独 KL 项，附录 B.4）。
4. 无正则化时 Offline 在未见指令上降到 30 ± 8（表 7），说明编辑方法对未见指令的泛化在很大程度上依赖 KL 正则，而非局部编辑本身。
5. IFEval 实验只有单次训练运行（附录 B.3），且 seen-single 上的 +11（±8）在 95% 置信区间下并不显著。
6. 能力保持只测了数学（IMO-AnswerBench 与 ReasonIF 任务）和 IFEval，没有通用基准；摘要中"largely preserving the model's skills on untargeted tasks"的范围实际限于这些任务。

## 9. 待核实事项

1. ReasonIF 实验的训练 prompt 数量、编辑样本数量、批大小、GRPO 组大小与 rollouts 数：原文未找到。
2. arXiv 摘要页的提交历史（v1 具体日期）未被工具抽取出来；本报告采用 PDF 页眉的 "19 Nov 2026"。
3. 图 1 只读到图注，未逐 token 核对图中的编辑轮次示意。
4. ReasonIF 验证器对各类别的具体判定规则依赖 ReasonIF 原文 [1]，本文未复述。
5. "open reasoning models comply on fewer than 25% of ReasonIF traces"是本文引用 [1,2] 的说法，不是本文测量；本文 Qwen3-32B Base 为 13%（表 1）、Nemotron Base 为 8%（表 4）。
6. 表 5（域外 prompt）中 Base 的 Multilinguality 为 5、Word limit 为 81，与域内（44、0）差异很大，原文未解释这种类别基线差异的来源。
7. 是否有后续版本或代码发布：截至 v1 的 Checklist 明确回答不包含代码与数据；arXiv 摘要页未显示代码链接。
8. 表 2 的 Online− / Online+ 与 Base 的评测是否使用同一批 IFEval 541 条 prompt：附录 B.3 只说原 IFEval 集仅用于测试，未明说每个格子是否覆盖全部 541 条。
9. 调研提纲中提到的 "CoT-Control" 在原文中不存在；"LoRA / 全参""数据量""编辑粒度"三项消融在原文中均未找到，本报告第 6 节已逐项标明。
