# FuncGEC：给 A 端的建库说明

日期：2026-12-16。这份文件给协调端（A 端）读，用来建立和 CotCtrlBench 同一套的 GitHub 协作仓库。执行端（B 端）在这台 GPU 服务器上，已经把实验跑到 CAPO E6。仓库里只放协议、规则、报告和代码说明。权重、原始数据和下面第 4 节标成「不要入库」的机器信息留在服务器上。

建议：私有仓库放协议和报告，另建一个公开的 `-status` 仓库只放看板。公开页面里不要出现主机名、内网地址、令牌、权重路径以外的内部账号信息。

---

## 0. 现在要 A 端做的事

按 `github-ab-collab-playbook`（CotCtrlBench 用的那一套）建仓库，不要开始新实验。

建完之后返回：

1. 私有仓库和看板地址。
2. 通道 Issue 编号和任务 Issue 编号。
3. 一段可以直接贴给服务器执行端的接入 prompt，格式与 `COT项目.md` 相同：先克隆、读 `AGENTS.md`、`python3 tools/coord.py --read`、领取第一个 `status:ready` 任务、长任务每 2 小时发 `[STATUS]`。
4. 这份说明里互相矛盾或无法执行的地方。

第一张任务只做一件事：B 端核对本地目录和这份说明是否一致，写一份盘点报告。不要开训练，不要重跑已经评完的评测。下一步实验等用户决定后再建卡。

---

## 1. 项目

### 1.1 方向

FuncGEC 做中文语法纠错，目标会议是 ACL 2027。基座是 Qwen3-8B。核心不是把模型换大，而是换范式：模型不输出整句，只输出 JSON 工具调用，由本地执行器在原句上做局部编辑。

```json
{"tool_calls":[{"name":"replace_text","arguments":{"old":"其它","new":"其他"}}]}
```

四个工具：

| 工具 | 作用 |
| --- | --- |
| `keep()` | 原句无错 |
| `replace_text(old, new)` | 把原句里的 `old` 换成 `new`。`new` 可以为空，等于删除 |
| `insert_after(anchor, text)` | 在 `anchor` 后面插入 `text` |
| `delete_text(old)` | 删除原句里的 `old`，奖励里等价于 `replace_text(old, "")` |

不用 `set_answer`、`replace_span`、`insert_text`、`delete_span`。`keep` 不能和其他调用混写。`old` 和 `anchor` 必须从原句原样抄出，不写字符下标。同一段原文出现几次并且都要改，就写几条相同的调用。只改其中一处时，把左右相邻原文一起抄进 `old`，使这段文字只出现一次。多处修改都相对原句，不相对已经改过的句子。执行失败的句子退回原句。

这个协议的用处：编辑区间互不重叠、执行结果确定、每条调用在 JSON 里有清楚边界。语料级的 ChERRANT 计数因此可以拆到每一次修改上。Seq2Seq 整句重写做不到这一点，CSRP 和 EARM 都只能给整句一个分数。

### 1.2 评测

两个测试集都没有「多处错误」的句子。

| 测试集 | 规模 | 有错 / 无错 | 指标 |
| --- | --- | --- | --- |
| NaCGEC test | 5869 | 5612 / 257 | ChERRANT 的 P / R / F0.5。F0.5 把精确率权重大约设成召回的 4 倍 |
| CSCD-NS test | 5000 | 2303 / 2697 | 官方句级纠正 P / R / F1，字段名 `S_C_p` / `S_C_r` / `S_C_f1` |

ChERRANT 文件里的数是 0 到 1，写成百分数时乘 100、保留两位。官方 CSCD 的 JSON 已经是百分数，按原文抄。预测和原句长度不同时，官方脚本先改回原句再计分，并报告 `length_mismatch_mapped_to_source`。句级完全一致（exact-match）单独记，不和 ChERRANT、官方句级放在同一列。5000 句全是 keep 时官方脚本会除零，这时召回和 F1 记 0，精确率写明无法计算。

替换主模型的规则：同一个温度 0 检查点必须同时满足 NaCGEC F0.5 > 49.42 且 CSCD 官方句级 F1 > 65.951。只过一条不换。

外部对照是 ACL 2026 的 CSRP（Qwen3-4B，CPT + CoT-SFT + GRPO，Seq2Seq）：NaCGEC F0.5 50.99，召回 35.60，CSCD F1 59.61。我们的 CSCD 更高，NaCGEC 的 F0.5 和召回都还低。

### 1.3 现在的主模型和起点

| 角色 | 检查点 | NaCGEC P / R / F0.5 | CSCD 官方句级 P / R / F1 |
| --- | --- | --- | --- |
| 基座 Qwen3-8B | 未训练 | 8.52 / 7.13 / 8.20 | 31.804 / 26.183 / 28.721 |
| SFT 主模型，也是几乎所有 RL 的起点 | 全量关思考，2.0 epoch，step 41008 | 47.35 / 42.84 / 46.37 | 65.203 / 66.392 / 65.792 |
| 现主模型 | B3 step 2400 | 55.13 / 34.94 / 49.42 | 69.557 / 62.701 / 65.951 |

全量 SFT 的召回 42.84 是目前单次采样的最高召回。后面所有 RL 都没有回到这个数。B3 把召回换成了精确率，两条替换线只有它同时过了。

B3 第 2400 步在温度 1.0 上的金标挑选是上界，不是温度 0 模型，不能当主模型：8 选 1 为 61.10 / 39.83 / 55.21，CSCD 句级 70.489；16 选 1 为 63.18 / 41.54 / 57.22，CSCD 句级 72.519。16 条里每句平均只有 1.6255 种不同预测，召回 41.54 仍低于 SFT 的 42.84。缺的修改常常根本不在采样里。

### 1.4 贡献（论文可以这么写，实验还没有同时保住两条线）

1. 纠错动作是工具调用，不是整句重写。过度纠正被协议卡住：模型只能改它显式抄出来的片段，无错句有一等公民的 `keep`。
2. 因为编辑不重叠，语料级 \(F_\beta\) 可以线性化成每条原子编辑的奖励「对了减阈值」。阈值 \(\tau^\ast\) 由训练过程自己的 TP / FP / FN 算出来，不是手调的效率项。
3. 同一次调用里，「改哪里」和「改成什么」可以分开给学分。
4. 漏改集中在少数几个决策 token 上（第一条是 keep 还是开始改；写完一条之后是结束还是再写一条），可以在这些位置做分叉。这一步的 800 步实验失败了，见 E5。

当前事实：精确率已经高于 SFT，召回停在大约 39，CSCD 还差主模型大约 0.5 个 F1。方法稿里「两条线同时保住」仍是待验证的假设，不要写成已经做到。

---

## 2. 实验

### 2.1 数据

训练只用各数据集自己的官方划分。不因为一句也出现在别的测试集里就从训练集删掉。只要求一份数据自己的 valid / test 不进它的 train。NaSGEC 里标成歧义、没有纠正文本的行跳过。构建脚本 `GEC_ACL2027/scripts/build_928_data.py`，种子 42。

| 来源 | 种类 | 规模 |
| --- | --- | --- |
| Lang8 + HSK | 二语语法 | 约 157 万行，大规模 SFT 抽 40 万 |
| FCGEC train filtered | 母语语法 | 35354 |
| CGED | 二语句法 | 20449 |
| CSCD-NS train | 母语拼写 | 30000，与 test 同分布 |
| WK271 | 拼写混合 | 346981，抽 6 万 |
| NaSGEC-Exam / Media / Thesis | 母语语法 | 3988 / 2000 / 800 |

大规模 SFT 数据在 `data/large_scale/`，共 656157 条：错句 511124，无错句 145033，无错比例 22.1%。母语无错句复制到 4 份，避免 Lang8 几乎全是错句时模型把 `keep` 学丢。混合后按种子 42 打乱，一个 step 里混着多个来源，不能用 step 号判断训到了哪个数据集。

RL 数据在 `data/FuncGEC_train_RL_b3/`，19200 条：

| 类型 | 条数 | `extra_info.reward_kind` |
| --- | --- | --- |
| 拼写错句 | 2378 | `spell` |
| 语法错句 | 7049 | `grammar` |
| 干净句 | 9773 | `clean` |

金标调用由 `GEC_ACL2027/scripts/extract_edits.py` 编出。单调用错句 6171 条，多调用错句 3256 条。

测试文件：

- `data/test/nacgec_test.src`、`nacgec_test.tgt`
- `data/test/cscd_ns_test.src`、`cscd_ns_test.tgt`

### 2.2 评测怎么跑

关思考，温度 0，`max_tokens` 4096，超时 300 秒，重试 2 次。提示词是 V6 规划器，全文在 `项目汇报/FuncGEC项目汇报.md` 第 3.3 节，也在 `实验日报/2026-11-04.md` 第 1 节。后来的日报不再重复粘贴，都指向那一版。SFT 的 loss 只打在 assistant 的 tool-call JSON 上，`enable_thinking=False`。

推理入口是 `V1TOOL/run_experiment.py`。执行器是 `V1TOOL/text_tools.py` 的 `TextToolExecutor`。NaCGEC 用 `gecsft` 环境的 `parallel-to-m2 -g char` 和 `compare-m2`。CSCD 用 `GEC_ACL2027/code/cscd-ime/evaluation` 里的官方 `calculate_metric`。

服务脚本 `GEC_ACL2027/scripts/vllm_serve.sh`：四张卡，端口 8000–8003，`--max-model-len 12288`，`--max-num-seqs 16`，bfloat16，只监听 127.0.0.1。关思考时不要加 `--reasoning-parser`。这个 12288 不要改。CAPO 的评测脚本实际只用 GPU 1、2、3 和端口 8000–8002，并发 48。更早的评测用过四端口、并发 64。停服务只用 `GEC_ACL2027/scripts/stop_vllm.sh`，它按 `/tmp/vllm-{端口}.pid` 和端口来停。不要 `pkill -f "vllm serve"`，机器上有别人的 vLLM。

### 2.3 SFT

全部从 Qwen3-8B 基座起，不从后来的 RL 主模型续训。启动脚本 `GEC_ACL2027/scripts/launch_sft.sh`，训练代码 `train_sft/train.py`，DeepSpeed ZeRO-2 配置 `train_sft/ds_zero2.json`。实际大规模训练的默认值是：2 epoch，每卡 batch 8，梯度累积 1，有效 batch 32，最大长度 1536，学习率 1e-5，warmup 比例 0.03，cosine，4 卡，关思考，种子 42。`train.py` 文件里的默认值更小（每卡 2、累积 4、长度 1024），以启动脚本传入的环境变量为准。约 4.0–4.1 秒一步。

下面每条路线只留一个综合最好的检查点。选取标准是短板最长：

\[
J=\min\left(\frac{F_{0.5}^{\mathrm{NaCGEC}}}{49.42},\ \frac{F_1^{\mathrm{CSCD}}}{65.951}\right)
\]

\(J\) 只在同一条路线内部比较。

| 路线 | 留下的检查点 | NaCGEC P / R / F0.5 | CSCD 官方句级 P / R / F1 | 说明 |
| --- | --- | --- | --- | --- |
| 早期混合 SFT-ALL | 该版 | 41.66 / 30.66 / 38.87 | 66.870 / 61.789 / 64.229 | 路线 2 之前 |
| 语法阶段 | 2.0 epoch，step 2680 | 44.01 / 33.23 / 41.33 | 70.597 / 60.573 / 65.202 | 旧主模型。1.0 epoch 的 CSCD 65.706 更高，但 F0.5 只有 40.91 |
| 路线 2 大规模 | 1.0 epoch，step 20505 | 45.11 / 37.31 / 43.30 | 70.288 / 57.317 / 63.143 | 656157 条，曾是主模型 |
| 路线 4 | 87k CoT，2.0 epoch，开思考 | 44.44 / 35.63 / 42.35 | 70.455 / 57.881 / 63.552 | 开思考没有赢过关思考 |
| 路线 5 | 1:1 CoT，2.0 epoch，开思考 | 47.98 / 34.02 / 44.34 | 59.429 / 63.222 / 61.267 | 错句配一条 keep |
| 路线 6 | 1:1 无 CoT，关思考 | 49.97 / 39.39 / 47.42 | 59.642 / 63.656 / 61.584 | NaCGEC 高，CSCD 掉。RL 路线 1 的起点 |
| B1 v2 | 全量思维链 3.0 epoch，开思考 | 43.40 / 38.41 / 42.30 | 60.461 / 55.84 / 58.059 | 不加第 4 个 epoch |
| 全量关思考 | 2.0 epoch，step 41008 | 47.35 / 42.84 / 46.37 | 65.203 / 66.392 / 65.792 | SFT 主模型。半个 epoch 的存档 10252 / 20504 / 30756 两条都更低 |

单源 2 epoch 的域内上限和跨到 NaCGEC 的落差很大（CSCD 单源打 NaCGEC 会掉到大约 5 分）。FCGEC 单源打 NaCGEC 有 48.08，但训练句和 NaCGEC test 重合 1877 条（测试集的 32%），不能当干净增益。这些数字不要和上表的官方句级 F1 混放。

同一批语法数据从 1.0 训到 3.0 epoch 时，有错句改对几乎不动，涨跌都在误报。这是覆盖天花板，不是再加 epoch 就能过去的。

### 2.4 RL 的公共设置

框架是改过的 verl，入口 `rl/train_grpo.py`。算法是 GRPO：

\[
A_i=\frac{R_i-\mu_G}{\sigma_G+10^{-6}}
\]

优势广播到该样本的响应 token，再按 PPO 裁剪。学习率 \(10^{-6}\)，没有 warmup，KL 系数 0，clip 低 0.2、高 0.28，梯度裁剪 1.0，权重衰减 0.01，熵系数 0，一个 PPO epoch。FSDP，优化器不 offload。vLLM 同步采样，温度 1.0，bfloat16，`enforce_eager`，`gpu_memory_utilization` 不超过 0.55。关思考：`enable_thinking=False`。prompt 最长 768，生成最长 512。B3 到 B6、E1、E2 是 4 卡、每卡 2 条 prompt、一组 16 条，一步 128 条。E3、E4、E6 当时只有三张空卡，是 3 卡、一步 96 条，显存比例 0.50。E5 是 4 卡、每条 prompt 12 条自由采样加 4 条分叉。

训练必须用 `setsid` 放到父进程 1，日志重定向到该路线自己的 `train.log`。窗口关掉不能把训练杀掉。NCCL 和 GLOO 的网卡是 `eno1`。vLLM 用 V0（`VLLM_USE_V1=0`），attention 后端 `FLASH_ATTN`。`PYTHONPATH` 要带上 `FuncGEC/rl`、`FuncGEC/rl/ray_sitecustomize` 和 `verl`。

除路线 1 以外，RL 都从全量 SFT 第 41008 步起，不从 B3、B4、B5 续训。

### 2.5 奖励路线

记原句 \(x\)，标准句 \(y\)，执行结果 \(\hat y\)。EARM 发布权重的句级分数是 \(s(x,u)\)，权重在 `/home/zoupeng/workspace/models/EARM_ZH`。各路线共用第 2.4 节的 GRPO，差别只在 \(R\)，以及学分写到哪些 token 上。公式以对应脚本为准。项目汇报里有两处和现有文件不一致，写在路线 1 和 EARM / B3 下面。

#### 路线 1：字符编辑软 F1，再压到 \([-1,1]\)

脚本 `rl/reward.py`。起点是路线 6，不是 41008。这一份奖励不按拼写和语法拆开。

干净句（\(x=y\)）：保持记 \(+1\)，任何改动记 \(-1\)。解析或执行失败记 \(-1\)。错句先算字符编辑软 F1，再压分：

\[
R=\mathrm{clip}\big(2F^2-1,\ -1,\ 1\big)
\]

软 F1 的做法：用 `difflib` 把 \(x\to\hat y\) 和 \(x\to y\) 拆成字符编辑。一条编辑的质量是

\[
w(e)=\sqrt{\max(1,\text{跨度长度})+\max(1,\text{替换文本长度})}
\]

两条编辑的相似度是位置分和文本分各一半。两边都是插入时，位置分是插入点是否相同；一边插入一边不是时，位置分为 0；否则位置分是跨度 IoU。文本分是替换串的 `SequenceMatcher.ratio`。按相似度从高到低贪心分配质量，得到软 TP，剩下的假设质量是 FP，剩下的标准质量是 FN，再算普通 F1。两边都没有编辑时 F1 为 1。

只评了第 1200 步：NaCGEC 50.60 / 37.30 / 47.23，CSCD 65.257 / 59.618 / 62.31。没有过双线。项目汇报把这条写成「拼写做对记 1、否则记 0，语法用软 F1」。现有 `reward.py` 对所有错句都走 \(2F^2-1\)，没有拼写的 0/1 分支。

#### EARM 主线：整句分数直接当奖励

脚本 `rl/earm_reward.py`。不区分拼写和语法。执行成功的句子，奖励就是 EARM 的句级分：

\[
R=s(x,\hat y)
\]

解析或执行失败记 \(-10\)。EARM 只看原句和候选句，不看 JSON，也不看标准句。7B 模型平时放在 CPU 上，打分时搬到一张 GPU，打完搬回去。

EARM 自己的训练损失是句级排序、编辑 token 加权排序和间隔项。我们用它时只读 \(s\)，没有编辑掩码：

\[
\mathcal L=\mathcal L_{\mathrm{rank}}+\lambda\mathcal L_{\mathrm{weighted}}+\mu\mathcal L_{\mathrm{margin}}
\]

\[
\mathcal L_{\mathrm{rank}}=-\log\sigma\big(s_{\mathrm{chosen}}-s_{\mathrm{rejected}}\big),\qquad
\mathcal L_{\mathrm{margin}}=\mathrm{ReLU}\big(1-(s_{\mathrm{chosen}}-s_{\mathrm{rejected}})\big)
\]

第 1200 步 NaCGEC 52.71 / 39.10 / 49.28，CSCD 5000 句全部 keep，F1 记 0。记 \(\delta(u)=s(x,u)-s(x,x)\)。在 9427 条训练错句上，\(\delta(y)\) 的中位数是 \(-3.53\)，拼写错句里 96.4% 的 \(\delta(y)\le 0\)。标准句被打得比原句低，策略就学会少改。\(|\delta(y)|\) 的中位数 4.9844 后来被 B6 当作温度。

项目汇报写的是「干净句保持记 1、改了记 −1」。现有 `earm_reward.py` 没有这条分支，干净句和错句一样返回 \(s(x,\hat y)\)。

#### B3：拼写改成 0/1，其余仍读 EARM

脚本 `rl/earm_reward_b3.py`。这是现主模型。

拼写错句（`reward_kind=spell`）：

\[
R=\mathbf 1[\hat y=y]
\]

错改和 keep 都是 0。拼写行的解析或执行失败也是 0，不记 −10。

语法错句和干净句：执行成功时 \(R=s(x,\hat y)\)，失败记 −10。

2400 步，每 600 步存档。第 2400 步是 55.13 / 34.94 / 49.42 和 69.557 / 62.701 / 65.951。召回在第 600 步已经是 34.85，后面停在 34.9 附近。目录 `rl/output/rl_earm_b3`。

项目汇报还写了「干净句保持记 1、改了记 \(s-1\)」。现有 `earm_reward_b3.py` 对非拼写行直接返回 \(s(x,\hat y)\)，没有 \(s-1\) 这一支。

#### B4：语法改成没有压分的软 F1

脚本 `rl/reward_recall.py`。不读 EARM。软 F1 与路线 1 的 `soft_f1` 相同，但不再套 \(2F^2-1\)。

| 行 | 执行成功 | 失败 |
| --- | --- | --- |
| 拼写 | \(\hat y=y\) 记 1，否则 0 | 0 |
| 干净句 | 保持记 \(+1\)，改了记 \(-1\) | \(-10\) |
| 语法错句 | \(R=F\)，即上面的字符编辑软 F1。错句上 keep 为 0 | \(-10\) |

800 步。综合最好是第 600 步：52.13 / 39.67 / 49.04，CSCD 68.162 / 61.355 / 64.58。第 800 步 CSCD 收到大量 keep，句级 F1 掉到 57.466。目录 `rl/output/rl_recall`。

#### B5：调用集软 F0.5，再按 Shapley 分到每条调用

脚本 `rl/reward_b5.py`。解析失败、执行失败，或 keep 与其他调用混写：\(R=-1\)。\(\hat y=y\)：\(R=1\)。否则

\[
R=\tfrac12 F_{0.5}(C,G)+\tfrac14 F_{0.5}^{\mathrm{real}}+\tfrac14 R_{\mathrm{call}}
\]

\(C\) 是预测调用定位后的编辑，\(G\) 是金标调用定位后的编辑。两条编辑在跨度类型相同的前提下

\[
s(e,g)=\tfrac12\mathrm{IoU}(\mathrm{span})+\tfrac12\mathrm{Ratio}(\mathrm{payload})
\]

再做匈牙利最大权匹配，得到软精确率、软召回，以及 \(\beta=0.5\) 的软 \(F_{0.5}\)。\(F_{0.5}^{\mathrm{real}}\) 是 \(\hat y\) 对 \(y\) 的字符编辑软 \(F_{0.5}\)。\(R_{\mathrm{call}}\) 是金标编辑被盖住的比例。两边都是 keep 时，调用集这项记 1；只有一边是 keep 时记 0。

句级 \(R\) 仍按 GRPO 得到组优势 \(A\)。组优势再按 Shapley 分到每条调用。调用数 \(m\le 4\) 时精确计算：

\[
\varphi_i=\sum_{S\subseteq N\setminus\{i\}}\frac{|S|!\,(m-|S|-1)!}{m!}\Big(v(S\cup\{i\})-v(S)\Big)
\]

\(v(S)\) 是只执行子集 \(S\) 时的句级 \(R\)。\(m>4\) 时用 8 个随机排列的边际贡献。中心化 \(\tilde\varphi_i=\varphi_i-\mathrm{mean}(\varphi)\)。属于第 \(i\) 条调用的 token，优势乘上 \((1+\tilde\varphi_i)\)；骨架 token 仍是 \(A\)。单调用句中心化后 \(\tilde\varphi=0\)，退回普通 GRPO。没有跑 \(\tilde\varphi\) 系数为 0 的消融。实现上，token 权重写在 verl 的 `b5_token_scale` 里，在 GRPO 优势算完之后相乘。

综合最好是第 600 步：54.18 / 38.01 / 49.93，CSCD 67.983 / 61.311 / 64.475。第 800 步召回更高，是 39.59，但 CSCD 只有 64.154。目录 `rl/output/rl_b5`。

#### B6：EARM 打得对的句子留 EARM，打反的句子用 \(F_2\)

脚本 `rl/reward_b6.py`。温度 \(\tau=4.984375\)，就是上面 \(|\delta(y)|\) 的中位数。记

\[
\delta(u)=s(x,u)-s(x,x),\qquad q=\sigma\big(\delta(\hat y)/\tau\big)
\]

拼写仍是 B3 的 0/1，失败也是 0。语法和干净句的失败记 \(-1\)。

干净句：保持记 1；改了记 \(q-1\)，落在 \((-1,0)\)。

语法错句：整句改对记 1。没改对时，先看 EARM 是否把标准句打得不高于原句，

\[
b=\mathbf 1[\delta(y)\le 0]
\]

\[
R=\begin{cases}
F_2 & b=1\\
\min(q,1/2) & b=0,\ F_2=0\\
q & b=0,\ F_2>0
\end{cases}
\]

\[
F_2=\frac{(1+2^2)PR}{2^2 P+R}=\frac{5PR}{4P+R}
\]

\(P,R\) 来自字符编辑的匈牙利软对齐，和 B5 的相似度定义相同。\(b=0\) 时排序仍由 EARM 决定，但一条完全没盖住标准编辑的改写不能超过 keep（keep 的 \(q\) 是 \(1/2\)）。\(b=1\) 时奖励就是偏召回的 \(F_2\)，keep 为 0。B6 不加 Shapley。

先训 800 步，再续到 1600，再续到 2400，共 12 个存档。综合最好是第 2400 步：55.87 / 36.42 / 50.48，CSCD 69.422 / 60.53 / 64.672。F0.5 和召回的高点在第 2200 步，是 55.14 / 39.12 / 50.96，但 CSCD 只有 62.753。十二步都没有同时过双线。目录 `rl/output/rl_b6`。不要从 2400 再加一个 epoch。

### 2.6 CAPO

设计稿：`RL方法fromOpus5.5/FuncGEC_RL方法设计_CAPO.md`。实现：`rl/reward_capo.py`。名字是暂定的。不用 EARM，不用软匹配，也不做 Shapley。

ChERRANT 的 \(F_\beta\)（语法 \(\beta=0.5\)，所以代码里 \(\beta^2=0.25\)）写成

\[
F_\beta=\frac{(1+\beta^2)\,TP}{D},\qquad
D=(1+\beta^2)\,TP+\beta^2 FN+FP
\]

\(G=TP+FN\) 是金标原子编辑数。在当前计数处，多写对一条和多写错一条的一阶变化去掉公因子之后，每条预测原子编辑的奖励是

\[
r(e)=\mathbf 1[e\in\mathcal G]-\tau^\ast,\qquad
\tau^\ast=\frac{TP}{TP+\beta^2 G+FP}
\]

句子奖励是这些项的和。实现就是

\[
R_{\mathrm{gram}}=TP\cdot(1-\tau^\ast)+FP\cdot(-\tau^\ast)
\]

keep、没有预测编辑时为 0。漏掉的金标不单独扣分，它通过 \(G\) 进入 \(\tau^\ast\)。在这个工作点上，一条候选编辑值得写出来，当且仅当模型认为它正确的概率高于 \(\tau^\ast\)。

\(\tau^\ast\) 用训练 rollout 的计数做 EMA，系数 0.95，再夹到 \([0.15,0.6]\)。冷启动文件从 E1 的 `rl/output/rl_capo/coldstart.json` 复制，语法大约 0.277，拼写大约 0.480。不用测试集计数。SFT 工作点对应的语法阈值大约 0.371，B3 大约 0.395。E1、E3、E4 训练中语法 \(\tau^\ast\) 都爬到了 0.55–0.60。环境变量 `CAPO_TAU_GRAM` 设了之后，奖励用这个固定值，EMA 只写进日志。不设置时仍走 EMA，所以已结束的路线不会被这次改动改变。

拼写按 CSCD 句级 F1（\(\beta=1\)）线性化，单位是句子而不是编辑：

\[
R_{\mathrm{spell}}=\begin{cases}
0 & \hat y=x\\
1-\tau^\ast_s & \hat y=y\neq x\\
-\tau^\ast_s & \text{其他改动}
\end{cases}
\qquad
\tau^\ast_s=\frac{TP_s}{TP_s+N^{\mathrm{err}}_s+FP_s}
\]

和 B3 的 0/1 相比，错改从 0 变成 \(-\tau^\ast_s\)。按 B3 的 CSCD 数字，\(\tau^\ast_s\approx 0.33\)。`CAPO_TAU_SPELL` 设了之后同样固定，不设则走 EMA。

干净句：keep 为 0；语法行的任何原子编辑记 \(-\tau^\ast\)，拼写行的整句改动记 \(-\tau^\ast_s\)。解析或执行失败记 \(-\rho\)，\(\rho=0.5\)。

字段学分把同一次调用里的「改哪里」和「改成什么」分开。检测对了记 \(\mathrm{det}=1\)（和某条金标编辑的区间有重叠），纠正对了记 \(\mathrm{cor}=1\)（该调用的原子编辑都属于金标）：

\[
r^{\mathrm{where}}=\mathrm{det}-\tau^\ast,\qquad
r^{\mathrm{what}}=\begin{cases}\mathrm{cor}-\tau^\ast & \mathrm{det}=1\\ -\tau^\ast & \mathrm{det}=0\end{cases}
\]

工具名和 `what` 用同一份学分。`old` / `anchor` 拿 \(r^{\mathrm{where}}\)，`new` / `text` 拿 \(r^{\mathrm{what}}\)。本步先算这两个字段奖励各自的标准差 \(s_{\mathrm{where}}\)、\(s_{\mathrm{what}}\)，再

\[
\phi=\mathrm{clip}\Big(\eta\,\frac{r}{s+10^{-6}},\ -0.9,\ 0.9\Big)
\]

\(\eta\) 默认 0.5。字段 token 的优势是组优势乘 \((1+\phi)\)，骨架 token 只用组优势。keep 只有组优势。\(\eta=0\) 时不返回字段区间，这一项关闭。设计稿写成的是 \(A+\eta\cdot r/s\)，代码和 verl 里的相乘是同一条路径，写协议时以代码为准。

E5 的分叉针对采样里根本没出现的修改。每个 prompt 12 条自由采样、4 条强制翻转闸门。闸门只有两类：第一条调用是 keep 还是开始改；写完一条调用之后是结束还是再写一条。分叉样本在闸门处不是从旧策略采的，重要性权重

\[
w=\mathrm{clip}\big(\pi_{\mathrm{old}}(a\mid\mathrm{prefix}),\ 0.05,\ 1\big)
\]

前缀不进 loss。组均值和组标准差只用自由采样。E4 不强制翻转，只把第一个工具名 token 的温度设为 1.5，该 token 再按训练策略在它上面的概率降权。E3、E4、E6 打开 `FILTER_GROUPS=1`：丢掉组内奖励方差为 0 的组，最多再生成 8 轮。

六次实验都从 SFT 41008 起，800 步，每 200 步保存。下表是每条路线按 \(J\) 留下的那一步。

| 实验 | 在上一条之上改了什么 | 留下的步 | NaCGEC P / R / F0.5 | CSCD 官方句级 P / R / F1 | 目录 |
| --- | --- | --- | --- | --- | --- |
| E1 | 只有原子编辑奖励，\(\eta=0\) | 600 | 54.87 / 35.79 / 49.58 | 69.57 / 58.967 / 63.831 | `rl/output/rl_capo` |
| E2 | 加上字段学分 | 600 | 54.94 / 38.25 / 50.53 | 69.238 / 61.572 / 65.18 | `rl/output/rl_capo_e2` |
| E3 | 丢掉零方差组。三卡，一步 96 条 | 400 | 54.04 / 38.99 / 50.17 | 69.392 / 61.919 / 65.443 | `rl/output/rl_capo_e3` |
| E4 | 第一个工具名 token 温度 1.5 | 600 | 53.77 / 38.63 / 49.86 | 71.302 / 59.227 / 64.706 | `rl/output/rl_capo_e4` |
| E5 | 12+4 强制分叉 | 400 | 55.09 / 35.33 / 49.55 | 75.175 / 51.411 / 61.062 | `rl/output/rl_capo_e5_800` |
| E6 | 与 E3 相同，但阈值固定 | 400 | 54.03 / 38.39 / 49.96 | 69.25 / 60.53 / 64.597 | `rl/output/rl_capo_e6` |

E1 的 F0.5 高点在第 800 步，是 49.85，召回 36.30，CSCD 只有 62.287。E2 的 F0.5 高点在第 400 步，是 50.68；召回高点在第 800 步，是 38.52，CSCD 65.177。E3 的 F0.5 高点在第 800 步，是 50.70；召回高点在第 600 步，是 39.07。这是目前 CAPO 里 F0.5 和 CSCD 的最好短板组合：第 400 步的句级 F1 65.443，距 65.951 还差 0.508。E4 的召回高点在第 800 步，是 39.21，也是所有 CAPO 里最高的召回，CSCD 只有 64.183。E5 从第 438 步起回答长度顶满 512，评测输出是 `]}` 重复到 4096 token，第 800 步召回掉到 32.46。短跑停在第 283 步附近，不要和 800 步重跑的目录混用。E6 的奖励全程用语法 0.35、拼写 0.33；旁边记下的自适应阈值仍爬到 0.6，但没有进入奖励。召回没有因此回到 42.84。

环境变量 `CAPO_TAU_GRAM` 和 `CAPO_TAU_SPELL` 不设置时，奖励仍走 EMA。已结束的路线不要靠改代码重跑。

### 2.7 已经结束、不要重做的事

不要再启动这些脚本，也不要重跑对应的评测脚本。重跑会覆盖 `GEC_ACL2027/results/` 里已经写好的结果：

`launch_capo.sh`、`launch_capo_e2.sh`、`launch_capo_e3.sh`、`launch_capo_e4.sh`、`launch_capo_e5.sh`、`launch_capo_e5_800.sh`、`launch_capo_e6.sh`、`launch_b6.sh`、`launch_b6_to_1600.sh`、`launch_b6_to_2400.sh`、`chain_b6_1600_to_2400.sh`、`launch_b5.sh`、`launch_earm_b3.sh`、`launch_earm_main.sh`，以及 `eval_capo.sh`、`eval_capo_e2.sh` 到 `eval_capo_e6.sh`、`eval_capo_e5_800.sh`、`eval_b6.sh`。

不要从 B1、路线 6、EARM 的短试跑或 EARM 主线第 1200 步初始化。不要开思考去评这些关思考训出来的权重。不要把金标 8 选 1 或 16 选 1 写成温度 0 的主模型。不要删全量 SFT、B3、B4、B5、B6 和 CAPO 的检查点来腾磁盘。不要把 `rl/model_main_vllm/model.safetensors` 改指到分片。不要把训练时的 vLLM 显存比例调到 0.55 以上。

这些禁令要写进 `communication.md`，作为常设授权的反面。新实验必须用新的输出目录和新的结果标签。

### 2.8 分数写在哪里

完整对照表和公式在 `项目汇报/中期review.md`。更早的叙述在 `项目汇报/FuncGEC项目汇报.md`（更新到 2026-11-20，还没有 E1 之后的结果）。月报 `项目汇报/11月月报.md` 只覆盖 E1–E3。逐日记录在 `实验日报/YYYY-MM-DD.md`。给下一个执行端看的禁令在 `实验日报/11.4handoff.md`，写到 2026-12-01，E6 已经评完，没有本项目的训练在跑。

原始分数：

- NaCGEC ChERRANT：`GEC_ACL2027/results/cherrant/<tag>_nothink_nacgec.cherrant.txt`
- CSCD 官方：`GEC_ACL2027/results/<tag>_nothink_cscd_official.json`
- 句级 exact-match：`GEC_ACL2027/results/<tag>_nothink_{nacgec,cscd}_summary.json`
- 逐句预测：同目录的 `*_predictions.jsonl`

CAPO 的标签是 `rl_capo`、`rl_capo_e2`、`rl_capo_e3`、`rl_capo_e4`、`rl_capo_e5_800`、`rl_capo_e6`，后面加 `_200` 到 `_800`。

---

## 3. 目录

工作副本：`/home/zoupeng/workspace/rl/FuncGEC`。全量 SFT 的单文件权重实际在 `/data/zoupeng/rl/FuncGEC/GEC_ACL2027/sft_output/qwen3_8b_sft_full/model.safetensors`，由 `rl/model_main_vllm/model.safetensors` 指过去。verl 源码在 `/home/zoupeng/workspace/rl/verl`，不在 FuncGEC 目录里面。基座在 `/home/zoupeng/workspace/models/Qwen/Qwen3-8B`。

```text
FuncGEC/
├── V1TOOL/                  执行器和评测入口 run_experiment.py、text_tools.py
├── train_sft/               SFT 训练 train.py、ds_zero2.json
├── GEC_ACL2027/
│   ├── scripts/             launch_sft.sh、vllm_serve.sh、stop_vllm.sh、eval_*.sh
│   ├── code/cscd-ime/       CSCD 官方评测
│   ├── datasets/            原始公开数据，体积大，不入库
│   ├── sft_output/          SFT 权重和评测用的 serve 软链，不入库
│   └── results/             预测、summary、cherrant、official JSON
├── data/
│   ├── large_scale/         656157 条 SFT 数据
│   ├── FuncGEC_train_RL_b3/ 19200 条 RL parquet
│   └── test/                NaCGEC 与 CSCD-NS 测试集
├── rl/
│   ├── train_grpo.py        verl 配置，环境变量驱动
│   ├── reward.py            路线 1
│   ├── earm_reward.py       EARM 主线
│   ├── earm_reward_b3.py    B3
│   ├── reward_recall.py     B4
│   ├── reward_b5.py         B5
│   ├── reward_b6.py         B6
│   ├── reward_capo.py       CAPO。固定阈值靠 CAPO_TAU_GRAM / CAPO_TAU_SPELL
│   ├── capo_align_server.py ChERRANT 对齐子进程
│   ├── capo_branch.py       E5 分叉
│   ├── capo_gate_temp.py    E4 闸门温度
│   ├── launch_*.sh          各路线启动脚本，已结束的不要再跑
│   ├── wait_eval_*.sh       训练退出后合并 FSDP 并评测
│   ├── model_main_vllm/     指向全量 SFT 41008 的评测目录
│   └── output/              各路线的 global_step_*、hf_step_*、train.log
├── RL方法fromOpus5.5/       CAPO 设计稿
├── 项目汇报/                汇报、中期 review、本文件
└── 实验日报/                逐日记录和 11.4handoff.md
```

`rl/output/` 里已有：`rl_route1`、`rl_earm_main`、`rl_earm_paper`、`rl_earm_b3`、`rl_recall`、`rl_b5`、`rl_b6`、`rl_capo`、`rl_capo_e2`、`rl_capo_e3`、`rl_capo_e4`、`rl_capo_e5`、`rl_capo_e5_800`、`rl_capo_e6`。每份 `hf_step_*` 大约 16GB，四块分片。FSDP 检查点更大。这些都不进 git。仓库里用一份清单写路径、步数和标签。

根目录下还有 V2 到 V7 的早期提示词脚本。现行评测提示词以 `实验日报/2026-11-04.md` 第 1 节为准，不是这些文件的最新改动。

---

## 4. 服务器和环境

这一节只给 A 端安排接入用。不要写进公开仓库，也不要写进看板。私有仓库的 `communication.md` 里用「B 端服务器」这个代号，不写主机名和地址。

| 项 | 值 |
| --- | --- |
| 主机名 | `user-R8428-G12` |
| 系统 | Linux 5.15.0-124-generic |
| 内网地址 | `10.129.165.194` |
| 用户 | `zoupeng` |
| GPU | 4 × NVIDIA A800 80GB PCIe。机器是共用的，默认最多用 3 张，留 1 张。不要停别人的进程 |
| 系统盘 | `/` 约 878GB，写说明时已用 84% |
| 数据盘 | `/data` 约 73TB，写说明时已用 94%，大约还剩 4.3TB。不要为了腾空间删检查点 |
| 训练网卡 | `eno1`。`NCCL_SOCKET_IFNAME` 和 `GLOO_SOCKET_IFNAME` 都设成它 |
| CUDA | PyTorch 报的是 12.4，4 张卡可见 |

环境都在 `/home/zoupeng/workspace/miniconda3/envs/`：

| 环境 | 用途 | 已核对的版本 |
| --- | --- | --- |
| `gecverl` | RL 训练。`rl/train_grpo.py` 用这个 Python | Python 3.12.12，torch 2.6.0+cu124，vLLM 0.8.5，transformers 4.51.1，ray 2.49.2 |
| `verl-agent` | SFT。`launch_sft.sh` 用这个环境的 `torchrun` | 未在写说明时再查 |
| `vllmenv` | 评测时的 `vllm serve` | 可执行文件 `.../vllmenv/bin/vllm` |
| `gecsft` | `parallel-to-m2`、`compare-m2`。Python 3.12.12，torch 2.6.0+cu124，transformers 5.3.0 | 没有 vLLM |
| `cherrant` | 另一个 ChERRANT 环境，torch 是 CPU 版。现行评测脚本不走它，走 `gecsft` 的两个可执行文件 | |

令牌只放在服务器的 `GH_TOKEN` 里。任何文档、日志和通道消息都不打印它。

写说明时，本项目没有训练或评测在跑。四张卡当时可能被别人占用。B 端接入后先报告空闲卡，不要假定四张都空着，也不要杀掉别人的服务。

---

## 5. 建议写进仓库的常设规则

这些规则来自已经踩过的坑，请放进 `AGENTS.md` 或 `communication.md`：

- 公开仓库不提交令牌、主机名、内网地址、模型权重、FSDP 优化器状态、原始训练集和测试集明文。
- 结果文件一旦写好就不覆盖。新运行用新标签。
- 温度 0 和金标挑选、句级 exact-match、ChERRANT、CSCD 官方句级，四套数不放进同一列。
- 训练用 `setsid`，父进程必须是 1。停 vLLM 只用 `stop_vllm.sh`。
- 长任务每 2 小时在通道发 `[STATUS]`，带 run-id、步数和日志路径。支持从已有 `global_step` 续跑，但已结束的路线禁止续跑。
- 同一台机器同时只跑一个本项目的执行端，避免两份训练抢卡。
- 通道里出现 `[NEEDS-USER]` 或开跑前检查没过，就停。检查至少包括：输出目录还没有 `global_step_200`、目标 GPU 空闲、没有别人的计算进程、结果标签不会覆盖已有文件。
- 第一批任务不包含新的训练。
