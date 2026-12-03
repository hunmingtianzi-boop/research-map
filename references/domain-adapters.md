# Cross-Disciplinary Domain Adapters（跨学科范式适配与认知审计规范 `v1.0`）

本文档定义 `research-map` 如何将**同一套底层图谱与门控契约（`atlas.json` + `adr.jsonl` + `ledger.tsv`）**无损适配至四大核心科研范式（`compute_sim`、`eng_system`、`humanities_text`、`lit_scoping`）及跨学科复合模式（`hybrid`）。

在执行 **`Step 1: Init`**（设计版图与 `node.facets`）、**`Step 3: Fold / Checkpoint`**（核验锁定/折叠门控与撰写 ADR `interpretation_bound`）以及 **`Step 4: Audit`**（学科认知体检）时，以本规范为准绳。

---

## 1. 四大范式总览映射矩阵（Paradigm Mapping Matrix）

`atlas.json` 中每个节点均携带统一的四面体结构 `facets: { object, method, anchor_spec, gate_rule }`，前端 `Focus` 抽屉亦根据 `project.domain` 动态切换四面体展示标签：

| 维度 / 字段 | `compute_sim`<br>计算与仿真实验 | `eng_system`<br>工程与系统设计 | `humanities_text`<br>人文与史学文本考据 | `lit_scoping`<br>文献综述与立项探索 |
| --- | --- | --- | --- | --- |
| **UI 四面体标签**<br>`object`<br>`method`<br>`anchor_spec`<br>`gate_rule` | 1. 实验对象与算子规模<br>2. 数值方法与消融设计<br>3. 复现实验与指标锚点<br>4. 统计显著性与收敛门控 | 1. 目标子系统与负载边界<br>2. 架构机制与对比方案<br>3. 基准压测与提交产物<br>4. SLA/故障注入验收门控 | 1. 考辨命题与史料范围<br>2. 版本比勘与互证路径<br>3. 原典卷叶版本与旁证<br>4. 孤证门控与阐释边界 | 1. 综述子域与核心问题<br>2. 检索策略与雪球覆盖<br>3. 高可信DOI与最强基线<br>4. 覆盖度与立项止损门控 |
| **主力节点类型**<br>(`node.kind`) | `hypothesis`, `experiment`, `synthesis`, `milestone` | `question`, `design`, `experiment`, `milestone` | `question`, `textual_claim`, `hypothesis`, `synthesis` | `question`, `synthesis`, `hypothesis`, `milestone` |
| **主力锚点类型**<br>(`anchor.kind`) | `metric_run`, `negative_trace`, `commit_artifact` | `commit_artifact`, `metric_run`, `negative_trace` | `primary_text` (核心), `literature_doi`, `negative_trace` | `literature_doi`, `primary_text`, `negative_trace` |
| **锚点史料/证据层级**<br>(`source_tier`) | 实测日志为 `primary`；他人论文汇报值为 `secondary`；聚合推算为 `derived` | 本机/集群实测基准与提交为 `primary`；外部文档标称值为 `secondary` | **原典/出土文书/档案/碑刻为 `primary`**；近现代研究论著为 `secondary`；索引/转引汇总为 `derived` | 精读核验的原始论文数据表为 `primary`；综述二手转述为 `secondary`；元分析折算为 `derived` |
| **`ledger.tsv`**<br>`input_or_edition` | 配置哈希、数据集划分、精度/硬件、随机种子列表 | Git Commit、压测轨迹、拓扑配置、故障注入参数 | **精确书名·篇卷·版本·叶次/页码**或馆藏文书号 | 检索式、数据库时间窗、滚雪球种子文献 DOI |
| **`ledger.tsv`**<br>`outcome_or_metric` | 均值±标准差、收敛步数、显存/吞吐、NaN 发散步 | 吞吐 QPS、P50/P99/P999 延迟、RSS 内存、恢复耗时 | 原文逐字摘录、异文比勘结果、纪年/职官吻合度 | 命中/纳入篇数、最强基线指标边界、正反证据冲突点 |
| **ADR 必写核心**<br>`interpretation_bound` | 成立的张量尺度、分布内/外范围、硬件与精度前提 | 承诺的负载上限、故障模型假设、不保证的退化工况 | **严格三分：字面记载 / 互证史实 / 推论假说（禁推边界）** | 空白成立的评测前提、未覆盖邻近社区、资源可行域 |

### 1.1 节点五态（`status`）与语义边（`relation`）跨范式准则
- **五种状态**：`"exploring"`（待验候选问题/假说）、`"active"`（当前推进前沿）、`"blocked"`（因算力配额、压测集群、稀见善本未得或闭源数据受阻，待解阻而非证伪）、`"folded"`（被实验/反证推翻或触发熔断而折叠留痕）、`"locked"`（经核验锚点与 `accepted` ADR 双重门控锁定的定论/基线）。
- **六种有向边**：`"derives"`（母问题拆解衍生子命题）、`"tests"`（消融实验/压测/校勘方案检验某假说）、`"supports"`（实测指标或一手史料正向支撑论断）、`"refutes"`（负结果或异源史料证伪某假说）、`"supersedes"`（新架构/新考订替代已折叠旧说）、`"depends_on"`（下游综合或跨范式节点依赖上游已锁定基线）。

---

## 2. 范式一：`compute_sim`（计算与仿真实验）

适用于机器学习架构与训练消融、科学计算数值格式、物理/流体/分子动力学仿真、运筹与算法实验。

### 2.1 方法论准则与常见认知陷阱
1. **反单种子挑樱桃（Anti-Cherry-Picking）**：任何宣称优于基线的 `locked` 节点，必须声明多随机种子（如 `seeds=[42,43,44]`）或网格收敛阶实测统计，严禁凭单次偶然高分锁定。
2. **算力与配置等权对齐（Compute/Config Parity）**：对比实验必须在 `facets.object` 与 `ledger.tsv` 中固定参数量、训练 Token/步数、数值精度（BF16/FP16/FP32）与硬件环境，防止把“多训一倍算力”误判为结构增益。
3. **数值发散与负结果高价值折叠**：遇到梯度爆炸、FP16 下溢、CFL 条件失稳或消融无增益时，必须转为 `status: "folded"` 并挂接 `negative_trace` 锚点，在 `salvage_value` 中提炼稳定的超参安全域（如“学习率上限 `< 3e-4`”或“需在 Softmax 前强制 FP32 累加”）。

### 2.2 字段映射规范
- `facets.object`：目标模型/方程/算子 + 数据集/网格尺度 + 硬件与数值精度（例：`Llama-1.3B 稀疏注意力算子 @ LongBench-32K, A100-80G BF16`）。
- `facets.method`：核心算法改动、控制变量组与消融矩阵（例：`块大小 B∈{32,64,128} 局部窗口+全局汇聚块，固定总活跃率 12.5%`）。
- `facets.anchor_spec`：要求产物路径、Commit SHA、随机种子集合与核心指标（例：`runs/<exp_id>/metrics.json#seeds=42,43,44 + git commit`）。
- `facets.gate_rule`：量化放行阈值（例：`3-seed PPL 退化 <= 0.15，吞吐 >= 2.2x FlashAttention-2，零 NaN 发散`）。
- `anchor.locator` 格式：`<相对路径或实验URI>#commit=<sha>;seeds=<list>`。

### 2.3 Step 4 `Audit` 学科认知体检清单
- [ ] 是否存在只汇报均值而隐去多随机种子方差或极端失败种子的锁定节点？
- [ ] 基线锚点是否为本环境重跑实测（`source_tier: "primary"`），还是直接抄录不同配置论文数字（`source_tier: "secondary"`）而未声明折算偏差？
- [ ] 已折叠的超参/结构死胡同是否在 `salvage_value` 中标定了明确的崩溃阈值，避免后续分支在同一失稳区重跑？
- [ ] `adr.jsonl` 的 `interpretation_bound` 是否限定了序列长度/网格分辨率外推边界？

### 2.4 标准 Schema `v1.0` 示例片段（`compute_sim`）

**`atlas.json` 节点与锚点片段**：
```json
{
  "nodes_snippet": [
    {
      "id": "N-SIM-02",
      "territory_id": "T-KERNEL",
      "parent_id": "N-SIM-01",
      "title": "Triton 块稀疏注意力（Block=64）在 FP32 在线重缩放下兼具吞吐与稳定性",
      "kind": "experiment",
      "status": "locked",
      "confidence": 0.92,
      "summary": "引入块级 FP32 log-sum-exp 在线重缩放后，32K 序列 3 组种子零发散，吞吐达稠密基线 2.41 倍。",
      "facets": {
        "object": "Block-Sparse Attention Kernel (B=64, sparsity=87.5%) @ PG19-32K, H100 BF16",
        "method": "对比纯 FP16 累加（N-SIM-02a）与寄存器级 FP32 max-shift 在线重缩放，3 seeds 固定 20B tokens",
        "anchor_spec": "实测汇总 JSON 含 seeds=[11,22,33] PPL 与 TFLOPs，附内核源码 commit",
        "gate_rule": "3-seed 平均 PPL 退化 <= 0.10；端到端前向+反向加速比 >= 2.2x；10k 步零 NaN"
      },
      "anchor_refs": ["ANC-SIM-02"],
      "adr_refs": ["ADR-SIM-01"],
      "fold_meta": null,
      "lock_meta": {
        "locked_at": "2026-11-27T14:30:00Z",
        "adr_id": "ADR-SIM-01",
        "gate_passed": ["PPL退化+0.06<=0.10", "加速比2.41x>=2.2x", "3-seed零NaN"]
      },
      "next_action": null,
      "position": { "x": 520, "y": 240 }
    },
    {
      "id": "N-SIM-02a",
      "territory_id": "T-KERNEL",
      "parent_id": "N-SIM-01",
      "title": "纯 FP16 块间指数累加方案（省去寄存器重缩放开销）",
      "kind": "hypothesis",
      "status": "folded",
      "confidence": 0.05,
      "summary": "步数超过 1,800 步后长距离汇聚块 logit 幅值突破 11.2，触发 FP16 上溢导致梯度全 NaN。",
      "facets": {
        "object": "Block-Sparse Attention 纯 FP16 累加分支 @ PG19-32K",
        "method": "移除块间 m_i 重缩放，直接累加 exp(QK^T) 以测试极限带宽上限",
        "anchor_spec": "崩溃步梯度范数转储与发散日志定位符",
        "gate_rule": "10k 步零上溢且吞吐增益额外 >= 8%"
      },
      "anchor_refs": ["ANC-SIM-01"],
      "adr_refs": ["ADR-SIM-01"],
      "fold_meta": {
        "folded_at": "2026-11-27T11:15:00Z",
        "fold_reason": "第 1842 步与 1910 步在两组独立随机种子下复现注意力汇聚列 exp 上溢（max logit=14.8 > FP16 安全阈），纯靠梯度裁剪无法根治。",
        "salvage_value": "实测测得寄存器重缩放仅占总耗时 3.1%，证实瓶颈在 HBM 块索引访存而非 SFU 指令，无需再优化指数近似。"
      },
      "lock_meta": null,
      "next_action": null,
      "position": { "x": 520, "y": 410 }
    }
  ],
  "anchors_snippet": [
    {
      "id": "ANC-SIM-01",
      "kind": "negative_trace",
      "title": "纯 FP16 累加第 1842 步上溢崩溃追踪",
      "locator": "runs/20261127_fp16_accum/crash_dump.json#commit=4b91e02;seeds=11,22",
      "quote_or_metric": "step=1842, sink_block_max_logit=14.82, grad_norm=NaN (reproduced on seed 11 & 22)",
      "source_tier": "primary",
      "verified": true,
      "ledger_id": "L-SIM-01",
      "created_at": "2026-11-27T11:10:00Z"
    },
    {
      "id": "ANC-SIM-02",
      "kind": "metric_run",
      "title": "Triton Block-64 FP32 重缩放 3-Seed 评测结果",
      "locator": "runs/20261127_blk64_fp32lse/summary.json#commit=9c72d18;seeds=11,22,33",
      "quote_or_metric": "PG19-32K PPL=8.41±0.02 (dense=8.35), speedup=2.41x, peak_vram=38.4GB, nan_count=0",
      "source_tier": "primary",
      "verified": true,
      "ledger_id": "L-SIM-02",
      "created_at": "2026-11-27T14:20:00Z"
    }
  ]
}
```

**`adr.jsonl` 单行记录**：
```jsonl
{"id":"ADR-SIM-01","timestamp":"2026-11-27T14:30:00Z","title":"锁定 Block=64 配合寄存器级 FP32 在线重缩放作为稀疏内核基线","status":"accepted","domain":"compute_sim","node_ids":["N-SIM-02","N-SIM-02a"],"context":"32K 长序列训练需兼顾 2x 以上吞吐加速与跨种子数值稳定性。","decision":"采用 Block=64 块稀疏布局，保留寄存器级 FP32 max-shift 在线重缩放，放弃纯 FP16 累加。","alternatives_folded":["N-SIM-02a"],"anchor_refs":["ANC-SIM-01","ANC-SIM-02"],"consequences":"承担 3.1% SFU 重缩放开销，换取 10k 步零 NaN 稳定收敛。","interpretation_bound":"该加速比与 PPL 无损结论限定于序列长度 8K-32K、稀疏度 <= 87.5% 的自回归语言建模；128K 以上超长上下文的检索针测试尚未覆盖，不可直接外推为长程精确检索无损。"}
```

**`ledger.tsv` 记录片段**：
```tsv
ledger_id	timestamp	node_id	phase	action	input_or_edition	outcome_or_metric	decision_impact	anchor_id
L-SIM-01	2026-11-27T11:10:00Z	N-SIM-02a	experiment	run_fp16_accum_ablation	commit=4b91e02; PG19-32K; H100x4; seeds=11,22	step=1842 NaN overflow (max_logit=14.82); SFU delta=3.1%	折叠纯FP16累加分支，确认瓶颈在HBM访存	ANC-SIM-01
L-SIM-02	2026-11-27T14:20:00Z	N-SIM-02	experiment	run_fp32_lse_3seed	commit=9c72d18; PG19-32K; H100x4; seeds=11,22,33	PPL=8.41±0.02; speedup=2.41x; 0 NaN in 10k steps	满足全部门控，晋升锁定为默认稀疏内核	ANC-SIM-02
```

---

## 3. 范式二：`eng_system`（工程与系统设计）

适用于存储与数据库引擎、分布式调度与一致性协议、编译器与运行时、网络数据面、软硬件协同系统。

### 3.1 方法论准则与常见认知陷阱
1. **反均值幻觉，严控尾延迟（Tail-Latency First）**：禁止仅凭平均吞吐或空载微基准锁定架构方案；`gate_rule` 与 `quote_or_metric` 必须显式包含负载分位点（P50 / P99 / P999）及背压表现。
2. **故障注入与恢复不变量（Crash & Fault Invariants）**：涉及状态持久化、并发锁或跨节点通信的 `design` 节点，必须验证异常路径（进程强杀 `SIGKILL`、磁盘慢写、网络分区/丢包）下的数据不变量与恢复时间（RTO）。
3. **显式记录架构权衡代价（Trade-off Accounting）**：工程设计没有免费午餐；在 `adr.jsonl` 的 `consequences` 与 `interpretation_bound` 中必须写明写放大、内存占用上限、运维复杂度或不支持的访问模式。

### 3.2 字段映射规范
- `facets.object`：目标组件边界、读写比例、并发规模与硬件约束（例：`WAL 日志组提交层 @ NVMe Gen4, 256 并发写线程, 4KB payload`）。
- `facets.method`：核心数据结构/并发机制与压测+故障注入方法（例：`无锁环形缓冲双缓冲切换 + fio 慢盘注入 + kill -9 崩溃回放校验`）。
- `facets.anchor_spec`：源码提交哈希 + 压测原始分布文件 + 一致性校验报告定位符。
- `facets.gate_rule`：吞吐、尾延迟上限、内存包络与零数据丢失不变量（例：`P99 <= 1.8ms @ 120k IOPS；100 次随机强杀回放零校验和错误`）。

### 3.3 Step 4 `Audit` 学科认知体检清单
- [ ] 是否存在只测单一小负载 Happy Path、未验证高并发竞争或背压退化的锁定设计？
- [ ] 锁定的 `commit_artifact` / `metric_run` 是否记录了精确 Git SHA 与机器拓扑，保证可重现剖析？
- [ ] 被淘汰的复杂设计（如细粒度锁死锁或零拷贝生命周期泄漏）是否已折叠并在 `salvage_value` 中沉淀压测复现脚本？
- [ ] ADR 的 `interpretation_bound` 是否明确标定了触发退化的临界负载（如单实例连接数或值大小上限）？

### 3.4 标准 Schema `v1.0` 示例片段（`eng_system`）

**`atlas.json` 节点与锚点片段**：
```json
{
  "nodes_snippet": [
    {
      "id": "N-SYS-03",
      "territory_id": "T-STORAGE",
      "parent_id": "N-SYS-01",
      "title": "无锁批次组提交（Group Commit 双槽轮转）方案通过 P99 与强杀回放门控",
      "kind": "design",
      "status": "locked",
      "confidence": 0.95,
      "summary": "以单 Leader 聚合 fsync 替代每线程独立刷盘，256 并发下 P99 降至 1.42ms，500 轮断电模拟零丢已确认事务。",
      "facets": {
        "object": "本地键值引擎 WAL 刷盘子系统 @ Linux 6.8 io_uring, NVMe SSD, 256 并发写",
        "method": "原子指针双槽轮转收集批次 + CRC32C 帧头校验 + 随机 SIGKILL 恢复测试器",
        "anchor_spec": "源码 Commit + YCSB-A 延迟分位点 JSON + 500 轮故障注入审计日志",
        "gate_rule": "吞吐 >= 110k ops/s；P99 <= 2.0ms；P999 <= 5.0ms；500 轮崩溃恢复零静默损坏"
      },
      "anchor_refs": ["ANC-SYS-02"],
      "adr_refs": ["ADR-SYS-01"],
      "fold_meta": null,
      "lock_meta": {
        "locked_at": "2026-11-27T16:05:00Z",
        "adr_id": "ADR-SYS-01",
        "gate_passed": ["134k_ops>=110k", "P99=1.42ms<=2.0ms", "P999=3.85ms<=5.0ms", "500轮强杀零损坏"]
      },
      "next_action": null,
      "position": { "x": 480, "y": 260 }
    }
  ],
  "anchors_snippet": [
    {
      "id": "ANC-SYS-02",
      "kind": "commit_artifact",
      "title": "WAL 双槽组提交实现与 YCSB-A + Crash-Monkey 验证报告",
      "locator": "git:7e21a9f::bench/wal_group_commit_256t.json",
      "quote_or_metric": "ops_sec=134200, p50=0.38ms, p99=1.42ms, p999=3.85ms, crash_cycles=500/500_clean, rss=64MB",
      "source_tier": "primary",
      "verified": true,
      "ledger_id": "L-SYS-04",
      "created_at": "2026-11-27T15:55:00Z"
    }
  ]
}
```

**`adr.jsonl` 单行记录**：
```jsonl
{"id":"ADR-SYS-01","timestamp":"2026-11-27T16:05:00Z","title":"采用双槽无锁组提交替代逐请求 io_uring fsync 队列","status":"accepted","domain":"eng_system","node_ids":["N-SYS-03"],"context":"256 并发小事务写场景下，逐请求独立 fsync 触发 NVMe 控制器写栅栏排队，P99 飙升至 14.6ms。","decision":"引入 64MB 双槽无锁环形缓冲，由当值 Leader 线程统一提交合并写与单次 fdatasync。","alternatives_folded":[],"anchor_refs":["ANC-SYS-02"],"consequences":"固定常驻内存增加 128MB；单并发极低负载下因无合并伙伴会比直写多 18us 指针切换开销。","interpretation_bound":"本 SLA 结论适用于单条事务 <= 64KB、本地单盘 NVMe 场景；若单条大 Value >= 1MB 或底层挂载跨可用区网络块存储，双槽缓冲会触发队头阻塞，须启用大对象旁路写通道。"}
```

**`ledger.tsv` 记录片段**：
```tsv
ledger_id	timestamp	node_id	phase	action	input_or_edition	outcome_or_metric	decision_impact	anchor_id
L-SYS-04	2026-11-27T15:55:00Z	N-SYS-03	experiment	ycsb_a_and_crash_monkey	git:7e21a9f; 256 threads; 4KB payload; 500x SIGKILL	134.2k ops/s; P99=1.42ms; P999=3.85ms; 0 corruption	通过全部SLA与容错门控，锁定WAL组提交架构	ANC-SYS-02
```

---

## 4. 范式三：`humanities_text`（人文与史学文本考据 · 深度规范）

适用于中国古代史/世界史考据、古典文献学与版本校勘、出土简牍与敦煌吐鲁番文书研究、金石碑刻互证、思想史概念源流考辨。本范式将乾嘉考据学“无征不信”、王国维“二重证据法”及现代史料批判学严格编码为机器可检的图谱约束。

### 4.1 精确版本与出处著录规范（`anchor.locator` 铁律）
**严禁使用模糊书名（如 `"《新唐书》"`、`"《资治通鉴》载"`）或凭大模型记忆改写古文充当锚点！** 所有 `primary_text` 锚点的 `locator` 必须精确到可覆核的**书名·篇卷·版本·叶次/页码（或馆藏编号）**：

1. **现代整理点校本（传世核心典籍）**：
   - 格式：`《书名·卷次·篇名》，整理本出版机构与年份，册数（可选），第X页`
   - 示例：`《新唐书·卷四〇·地理志四》，中华书局1975年标点本，第1046页`
2. **古籍善本 / 刻本 / 影印本（涉及异文校勘必用）**：
   - 格式：`《书名》卷X〈篇名〉，版本系统（藏所或影印丛书），叶X正/背（a/b）行X`
   - 示例：`《宋会要辑稿·职官四四之二二》，中华书局1957年影印本，第3368页上栏`；或 `《文苑英华》卷六四五，宋嘉泰四年刻本（国家图书馆藏），叶八a行三`
3. **出土简牍、敦煌吐鲁番文书、金石拓片与原始档案**：
   - 格式：`原件馆藏/考古出土号《拟题》，录校本/图录书名·卷册，出版机构年份，页码/行号`
   - 示例：`阿斯塔那509号墓文书《开元二十一年西州蒲昌府牒》（73TAM509:8/12），唐长孺主编《吐鲁番出土文书》肆，文物出版社1996年，第118页第4–7行`

### 4.2 史料层级严辨与“禁二手充一手”门控（`RM-HUM-001`）
每个锚点必须诚实标注 `source_tier`：
- **`"primary"`（一手史料）**：研究对象同时代或直接传世的原始典籍、诏敕奏议、出土简帛文书、墓志碑刻、原始档案、当事人书信日记。
- **`"secondary"`（二手论著）**：近现代学者的专著、考证论文、学术综述、今人校点本的现代按语/译文。
- **`"derived"`（衍生工具/未核转引）**：数据库检索计数、二手年表、或**从近现代论文中转引但尚未亲自核对原书卷页的史料**（凡未核对原书者，`verified` 必须设为 `false`，或诚实标为 `derived`/`secondary`）。

> **硬阻断规则 `RM-HUM-001`**：当 `project.domain == "humanities_text"` 或任意节点的 `kind == "textual_claim"` 时，任何 `status: "locked"` 节点**必须至少关联 1 条 `verified: true` 且 `source_tier == "primary"` 的锚点**。若仅凭近现代学者论文（`secondary`）或未核转引（`derived`）试图锁定史实/文本论断，校验器立即抛出 `RM-HUM-001` Blocker 予以阻断！二手论著的作用是启发问题（`exploring`）、提供对立假说或在 ADR 中交代学术史对话，绝不可替代原典证据。

### 4.3 “孤证不立”门控与多重互证机制（`RM-HUM-002`）
- **理想锁定（异源互证）**：优先追求**不同史源系统**的独立证据互证（如：传世官修正史 + 出土墓志/文书；或中土行记 + 域外碑铭档案）。注意：若《新唐书》系直接袭钞《旧唐书》同一史源，二者在史源学上同出一源，须在 `facets.method` 中辨明史源袭用关系，不可伪充两项独立证据。
- **孤证锁定门控（`RM-HUM-002`）**：古代史研究中常遇仅存唯一一手记载（`primary` 锚点数量 == 1）的情形。此时：
  1. 若对应 `accepted` ADR 的 `interpretation_bound` 缺失或空泛（`< 15` 字），`validate_atlas.py` 直接以 **`RM-HUM-002` Blocker 阻断锁定**；
  2. 唯有在 `interpretation_bound` 中显式将该节点锁定的事实降维限定于**“某书字面孤证记载”**、严禁外推为普遍制度或既成实效时，方可放行锁定，且系统持续保留一条 `RM-HUM-002` 审慎提示（待后续新出墓志/文书互证）。

### 4.4 默证审视原则（Argument from Silence Guard）
**严禁草率推论“某书未载 = 当时必无此事/此制”！** 运用默证（Argumentum ex silentio）前，必须在 `facets.gate_rule` 与 `Audit` 中通过双重审视：
1. **体例必载性核验**：该文献按其编纂体例、时间断限与详略惯例，若此事存在是否**百分之百必载**？（例如地方方志失载中央密奏，绝不构成否定证据）。
2. **存世完备性与讳饰排他**：是否排除了卷帙散佚、避讳删削、详内略外等史料幸存者偏差？
- 未同时满足上述两点时，基于“未见记载”的判断最多停留在 `exploring` / `active`，或仅锁定“现存某文献未见著录”这一文献学观察，绝不可锁定“历史上不存在”的本体论定论。

### 4.5 异文校勘与反证折叠留痕（`RM-FOLD-001` / `RM-FOLD-002`）
面对传世文献间的纪年抵牾、职官矛盾或版本异文（形讹、音讹、避讳改字、钞本夺叶），**严禁择取有利记载而静默抹除反证**：
- 被证伪的旧说、误读或伪夺异文分支必须设为 `status: "folded"`，在 `fold_meta.fold_reason` 中详述考据证伪链条（如：干支朔闰推算不合、墓志出土证实正史纪年系传抄倒文），并在 `fold_meta.salvage_value` 中提炼史源学收获（如：揭示某政书编纂时所据底本年代下限），同时挂接对应原典/反证锚点与 `ledger.tsv` 比勘记录。

### 4.6 强制三层阐释边界（`adr.interpretation_bound` 三分法）
人文史学课题中，每条 `accepted` ADR 的 `interpretation_bound` **必须显式切分以下三个认知层次**，彻底根绝“一分史料说十分话”的过度阐释：
1. **【字面记载】**：经核验的一手史料原文逐字说了什么（含句读与异文交代）。
2. **【互证史实】**：综合异源证据（或孤证限定）后，在何种时空与制度范围内可确认为可靠史实。
3. **【推论假说 / 禁推边界】**：哪些关于动机、实际执行广度或长期影响的说法仍属研究者推论，**严禁在下游综合节点中直接当作既定史实引用**。

### 4.7 Step 4 `Audit` 学科认知体检清单
- [ ] 所有 `locked` 节点的 `primary_text` 锚点是否均具完整“书名·篇卷·版本·页码/叶次”且原文字句已核验（`verified: true`）？
- [ ] 是否存在将同源袭抄的两部后出史书（如晚出类书照录前代正史）误算作独立多重互证的情况？
- [ ] 是否存在违反 `RM-HUM-001`（拿今人论文结论直接锁定史实）或 `RM-HUM-002`（单一孤证却外推全局）的节点？
- [ ] 现存反证史料与异文是否均已显式建模（通过 `refutes` 边或 `folded` 分支留痕），而非被选择性忽略？
- [ ] 是否存在未经体例与散佚审视而滥用“史无明文”作否定推论（默证谬误）的节点？

### 4.8 标准 Schema `v1.0` 示例片段（`humanities_text`）

**`atlas.json` 节点与锚点片段**：
```json
{
  "nodes_snippet": [
    {
      "id": "N-HUM-02",
      "territory_id": "T-CHRONO",
      "parent_id": "N-HUM-01",
      "title": "调露元年（679）王方翼筑碎叶城并入安西四镇体系考实",
      "kind": "textual_claim",
      "status": "locked",
      "confidence": 0.94,
      "summary": "合校《新唐书·地理志》《资治通鉴》长编考异与张说撰《王方翼神道碑》三系史源，确认碎叶筑城系调露元年秋，纠正高宗初年已常设四镇之泛说。",
      "facets": {
        "object": "唐高宗调露元年（679）碎叶城营建年代与安西四镇建置沿革",
        "method": "正史地理志、编年考异与唐人当代神道碑（《张燕公集》）异源三书对读及干支历朔核验",
        "anchor_spec": "至少两条不同史源系统的一手原典精确卷页引文，辅以近现代专著学术史对照",
        "gate_rule": "一手原典互证无历朔抵牾；辨明二手论著分歧；ADR 明确切分字面记载、互证史实与禁推边界"
      },
      "anchor_refs": ["ANC-HUM-01", "ANC-HUM-02", "ANC-HUM-03"],
      "adr_refs": ["ADR-HUM-01"],
      "fold_meta": null,
      "lock_meta": {
        "locked_at": "2026-11-27T16:40:00Z",
        "adr_id": "ADR-HUM-01",
        "gate_passed": ["一手原典双源互证通过", "RM-HUM-001通过", "三层阐释边界已核定"]
      },
      "next_action": null,
      "position": { "x": 540, "y": 220 }
    },
    {
      "id": "N-HUM-02a",
      "territory_id": "T-CHRONO",
      "parent_id": "N-HUM-01",
      "title": "据晚出类书系年定碎叶筑城于咸亨元年（670）说",
      "kind": "hypothesis",
      "status": "folded",
      "confidence": 0.08,
      "summary": "咸亨元年四月吐蕃陷安西罢四镇，王方翼时尚在肃州刺史任，类书系年实因混同罢四镇诏与重置筑城事而致误。",
      "facets": {
        "object": "咸亨元年（670）碎叶筑城异说考辨",
        "method": "比勘王方翼历官仕履碑传系年与咸亨元年安西罢镇诏敕月日",
        "anchor_spec": "原典历官纪年原文及干支矛盾定位符",
        "gate_rule": "人物行历与西域军政系年零冲突方可成立"
      },
      "anchor_refs": ["ANC-HUM-02"],
      "adr_refs": ["ADR-HUM-01"],
      "fold_meta": {
        "folded_at": "2026-11-27T16:20:00Z",
        "fold_reason": "张说《赠左卫大将军王公神道碑》明载方翼于仪凤间方迁安西都护府长史，咸亨元年（670）吐蕃陷安西罢四镇时绝无在碎叶筑城之可能。",
        "salvage_value": "厘清了晚出政书/类书将“咸亨罢四镇”与“调露复置筑碎叶”两条注文连抄夺字之致误机制，可复用于焉耆镇复置年代校勘。"
      },
      "lock_meta": null,
      "next_action": null,
      "position": { "x": 540, "y": 400 }
    }
  ],
  "anchors_snippet": [
    {
      "id": "ANC-HUM-01",
      "kind": "primary_text",
      "title": "《新唐书·地理志四》载调露元年王方翼筑碎叶城",
      "locator": "《新唐书·卷四〇·地理志四》，中华书局1975年标点本，第1046页",
      "quote_or_metric": "调露元年，都护王方翼筑碎叶城，四面十二门，为屈曲隐出伏没之状。",
      "source_tier": "primary",
      "verified": true,
      "ledger_id": "L-HUM-01",
      "created_at": "2026-11-27T15:10:00Z"
    },
    {
      "id": "ANC-HUM-02",
      "kind": "primary_text",
      "title": "张说《赠左卫大将军王公神道碑》载方翼迁安西副都护筑碎叶城",
      "locator": "张说《张燕公集·卷一八·赠左卫大将军王公神道碑》，四部丛刊景明嘉靖本，叶六b至七a",
      "quote_or_metric": "仪凤岁……迁安西副都护，筑碎叶镇城，立四面十二门，皆屈曲作隐伏出没之势，五旬而毕。",
      "source_tier": "primary",
      "verified": true,
      "ledger_id": "L-HUM-02",
      "created_at": "2026-11-27T15:40:00Z"
    },
    {
      "id": "ANC-HUM-03",
      "kind": "literature_doi",
      "title": "近现代关于安西四镇碎叶建置沿革之代表性考证对照",
      "locator": "松田寿男《古代天山历史地理学研究》，中央民族学院出版社1987年中译本，第298–305页",
      "quote_or_metric": "梳理仪凤至调露间阿史那都支乱平后以碎叶代焉耆列四镇之政局背景（作为二手学术脉络参证，不单独作史实锁定源）。",
      "source_tier": "secondary",
      "verified": true,
      "ledger_id": "L-HUM-03",
      "created_at": "2026-11-27T16:00:00Z"
    }
  ]
}
```

**`adr.jsonl` 单行记录**：
```jsonl
{"id":"ADR-HUM-01","timestamp":"2026-11-27T16:40:00Z","title":"核定王方翼于调露元年（679）筑碎叶镇城并折叠咸亨元年误说","status":"accepted","domain":"humanities_text","node_ids":["N-HUM-02","N-HUM-02a"],"context":"关于碎叶何时正式筑城并列安西四镇，传世地理志注文与晚出类书系年存在咸亨、仪凤、调露诸歧说。","decision":"依据唐代当代碑刻《王公神道碑》与《新唐书·地理志》异源互证，锁定王方翼于仪凤末至调露元年（679）任安西副都护期间五旬筑成碎叶城；折叠咸亨元年说。","alternatives_folded":["N-HUM-02a"],"anchor_refs":["ANC-HUM-01","ANC-HUM-02","ANC-HUM-03"],"consequences":"为后续开元七年十姓可汗移驻碎叶以前的唐军驻防下限建立稳固纪年基点。","interpretation_bound":"【字面记载】《新唐书·地理志》载调露元年筑碎叶城，《王公神道碑》载仪凤岁迁副都护后五旬筑成（调露元年六月改元，上半年仍称仪凤四年，二书实相密合）；【互证史实】679年王方翼主持修筑碎叶镇城一事确凿无疑；【推论假说/禁推边界】碑志所称“十二门屈曲隐伏”之具体考古城址平面与现存阿克·贝希姆遗址哪一期夯土墙完全对应，尚需考古地层碳十四报告互证，不可仅据文献字面直接坐实遗址分期。"}
```

**`ledger.tsv` 记录片段**：
```tsv
ledger_id	timestamp	node_id	phase	action	input_or_edition	outcome_or_metric	decision_impact	anchor_id
L-HUM-01	2026-11-27T15:10:00Z	N-HUM-02	collation	check_xintangshu_locus	《新唐书·卷四〇·地理志四》中华书局1975年本第1046页	核实注文“调露元年，都护王方翼筑碎叶城，四面十二门”无校勘异文	建立正史地理志一手锚点	ANC-HUM-01
L-HUM-02	2026-11-27T15:40:00Z	N-HUM-02	collation	collate_zhangshuo_epitaph	张说《张燕公集·卷一八》四部丛刊景明嘉靖本叶六b-七a	碑文系于仪凤四年（同年六月改元调露）迁副都护后五旬筑毕，同时证伪咸亨说	完成碑史异源互证并折叠N-HUM-02a	ANC-HUM-02
L-HUM-03	2026-11-27T16:00:00Z	N-HUM-02	collation	cross_check_secondary_scholarship	松田寿男《古代天山历史地理学研究》1987年本第298-305页	核对学界关于仪凤四年改元调露之历法衔接解释一致	补充二手学术史语境（标为secondary）	ANC-HUM-03
```

---

## 5. 范式四：`lit_scoping`（文献综述与立项探索）

适用于新课题开题立项、系统性文献范围综述（Scoping Review）、研究空白真伪核验（Gap Verification）、跨领域方法迁移可行性评估。

### 5.1 方法论准则与常见认知陷阱
1. **双向滚雪球与跨术语覆盖（Bidirectional Snowballing & Synonym Matrix）**：禁止只搜单一热门关键词便宣称“尚无人研究”！必须记录种子文献的**后向参考文献（Backward）+ 前向施引文献（Forward）+ 邻近学科同义术语检索式**（例如系统界称 `KV-cache offloading`、体系结构界称 `tiered CXL memory paging`）。
2. **最强基线反稻草人铁律（Strongest-Baseline Anti-Strawman Rule）**：评估立项空间时，必须锚定近 12–18 个月内**最强竞争范式（Strongest SOTA Baseline）**的精确假设与失效边界，严禁拿三年前的弱基线烘托伪创新。
3. **矛盾证据显式综合（Contradiction Synthesis）**：当两篇高可信论文得出相反结论时，必须同时建为 `literature_doi` 锚点，用 `supports` / `refutes` 边连接至 `synthesis` 节点，剖析造成分歧的隐藏工况变量（数据规模、评测泄漏、超参调优预算）。
4. **立项熔断机制（Pre-Registered Kill-Switch Criteria）**：在 `facets.gate_rule` 中预先写死课题放弃条件，一旦触发立即果断 `Fold` 止损，防止沉没成本拖延：
   - **撞车/红海熔断（Crowded/Scooped Kill-Switch）**：若已有 `>= 2` 篇直接工作在相同假设下解决了目标增益的 `> 80%`，且本团队无独特评测/理论抓手，立即折叠该立项分支。
   - **资源/可观测性熔断（Feasibility Kill-Switch）**：若复现最低门槛超出可用算力/数据/史料预算 `> 3x` 且无法构造保真缩比代理（Scaling Proxy），立即折叠并在 `salvage_value` 中剥离可低成本验证的子问题。

### 5.2 字段映射规范
- `facets.object`：拟探索的子方向/研究空白声明及目标评测场景。
- `facets.method`：检索数据库、时间窗、跨社区同义检索式与正反滚雪球轮次。
- `facets.anchor_spec`：代表性最强基线 DOI/arXiv 定位符（具体到章节、图表编号与实验设定）。
- `facets.gate_rule`：空白真实性判据 + 最强基线差距阈值 + 预设熔断红线（Kill-Switch）。
- `anchor.locator` 格式：`DOI:<doi> :: <Section/Table/Figure>` 或 `arXiv:<id>v<n> :: <Section/Table>`。

### 5.3 Step 4 `Audit` 学科认知体检清单
- [ ] 立项主张是否经过了跨社区异名术语检索与前向施引滚雪球核验，排除了“换词撞车”？
- [ ] 选定的对比基线是否为当前公认最强路线（而非易击败的稻草人基线）？
- [ ] 所有被引关键文献的 `quote_or_metric` 是否核对了原文具体图表与实验前提（`verified: true`），杜绝仅凭摘要二手臆断？
- [ ] 已触发拥挤或算力不可行红线的候选题目是否及时 `folded` 并在 `salvage_value` 提炼出细分切口？

### 5.4 标准 Schema `v1.0` 示例片段（`lit_scoping`）

**`atlas.json` 节点与锚点片段**：
```json
{
  "nodes_snippet": [
    {
      "id": "N-LIT-03",
      "territory_id": "T-GAP",
      "parent_id": "N-LIT-01",
      "title": "立项切口锁定：多轮工具调用 Agent 场景下的跨轮次非对称 KV 压缩空白",
      "kind": "synthesis",
      "status": "locked",
      "confidence": 0.89,
      "summary": "经两轮双向滚雪球排查 46 篇近两年工作，现有方法集中于单轮长文档静态驱逐；在多轮工具返回追加写场景下存在重计算放大盲区，满足立项准入（下游转入 SWE-bench 20-turn 轨迹重放实验）。",
      "facets": {
        "object": "多轮交互式 Tool-Use Agent（20+ turns）中的增量 KV-Cache 驱逐与误差累积问题",
        "method": "Semantic Scholar + arXiv (2024.01-2026.11) 跨社区检索（ML: token eviction / Systems: prefix KV paging）+ 双向滚雪球 2 轮",
        "anchor_spec": "至少 2 篇最强近期基线原文图表实测边界（含多轮退化证据），精确至 Table/Figure",
        "gate_rule": "无同假设直接撞车工作；最强单轮 SOTA 在多轮工具轨迹上退化 >= 12%；单卡 80G 可在 48h 内完成原型评测（Kill-Switch 未触发）"
      },
      "anchor_refs": ["ANC-LIT-01", "ANC-LIT-02"],
      "adr_refs": ["ADR-LIT-01"],
      "fold_meta": null,
      "lock_meta": {
        "locked_at": "2026-11-27T17:00:00Z",
        "adr_id": "ADR-LIT-01",
        "gate_passed": ["46篇滚雪球零直接撞车", "最强基线多轮退化15.4%>=12%", "单卡预算可行"]
      },
      "next_action": null,
      "position": { "x": 500, "y": 250 }
    },
    {
      "id": "N-LIT-02",
      "territory_id": "T-GAP",
      "parent_id": "N-LIT-01",
      "title": "候选方向 A：单轮长文档静态注意力头稀疏驱逐策略改进",
      "kind": "hypothesis",
      "status": "folded",
      "confidence": 0.10,
      "summary": "触发红海撞车熔断：2025–2026 年已有十余篇顶会工作将单轮 Ruler/Needle 压缩比推至 8x 无损，边际增益小于 1.5%。",
      "facets": {
        "object": "单轮 Prefill 静态长上下文注意力头分配策略",
        "method": "前向施引追踪 SnapKV / AdaKV / DuoAttention 施引簇（共 68 篇）",
        "anchor_spec": "代表性近期 SOTA 在 Ruler-32K 上的饱和指标表",
        "gate_rule": "若近一年 >= 3 篇顶会工作在 8x 压缩下精度损失 < 1%，立即触发红海熔断"
      },
      "anchor_refs": ["ANC-LIT-01"],
      "adr_refs": ["ADR-LIT-01"],
      "fold_meta": {
        "folded_at": "2026-11-27T16:45:00Z",
        "fold_reason": "触发预设红海撞车熔断（Crowded Kill-Switch）：单轮 Prefill 头级预算分配已被 AdaKV 及其后续 6 篇变体充分饱和，8x 压缩准确率差距仅剩 0.8%。",
        "salvage_value": "发现上述全部单轮 SOTA 均依赖『查询已知的末段观察窗』假设，一旦迁入多轮动态追加工具观察便失效，直接催生 N-LIT-03 立项切口。"
      },
      "lock_meta": null,
      "next_action": null,
      "position": { "x": 500, "y": 420 }
    }
  ],
  "anchors_snippet": [
    {
      "id": "ANC-LIT-01",
      "kind": "literature_doi",
      "title": "头级自适应 KV 预算分配在单轮基准趋于饱和而在未知后续查询下受限",
      "locator": "arXiv:2407.11550v2 :: Section 4.2, Table 2 & Appendix C",
      "quote_or_metric": "Single-turn Ruler-32K retains 99.1% at 20% cache budget, but relies on static final-window observation prior to generation.",
      "source_tier": "primary",
      "verified": true,
      "ledger_id": "L-LIT-01",
      "created_at": "2026-11-27T16:30:00Z"
    },
    {
      "id": "ANC-LIT-02",
      "kind": "literature_doi",
      "title": "多轮 Agent 轨迹评测揭示单轮 KV 驱逐策略在跨轮次工具调用下显著掉点",
      "locator": "DOI:10.48550/arXiv.2502.04321 :: Section 3.3, Figure 4",
      "quote_or_metric": "Static observation-window eviction drops 15.4% task success on 20-turn tool-use trajectories due to premature eviction of early schema tokens.",
      "source_tier": "primary",
      "verified": true,
      "ledger_id": "L-LIT-02",
      "created_at": "2026-11-27T16:50:00Z"
    }
  ]
}
```

**`adr.jsonl` 单行记录**：
```jsonl
{"id":"ADR-LIT-01","timestamp":"2026-11-27T17:00:00Z","title":"熔断单轮静态 KV 压缩红海方向，立项聚焦多轮工具调用增量保护机制","status":"accepted","domain":"lit_scoping","node_ids":["N-LIT-03","N-LIT-02"],"context":"课题组计划在单卡 80G 预算下寻找推理期显存优化高价值切口。","decision":"折叠已高度内卷的单轮静态头级分配路线（N-LIT-02），正式立项推进多轮 Tool-Use Agent 跨轮次语法/工具定义锚点保护与非对称重计算策略（N-LIT-03）。","alternatives_folded":["N-LIT-02"],"anchor_refs":["ANC-LIT-01","ANC-LIT-02"],"consequences":"实验评测基准从单轮 LongBench/Ruler 切换为多轮 Agent 轨迹重放，需额外构建确定性工具桩以隔离外部 API 波动。","interpretation_bound":"该立项空白结论基于截至 2026-11 的公开论文（ML + Systems 双社区检索词覆盖）；仅适用于多轮追加外部工具观察且上下文复用率高的交互负载，不宣称在单轮摘要任务上优于现有 AdaKV 类基线。"}
```

**`ledger.tsv` 记录片段**：
```tsv
ledger_id	timestamp	node_id	phase	action	input_or_edition	outcome_or_metric	decision_impact	anchor_id
L-LIT-01	2026-11-27T16:30:00Z	N-LIT-02	fold	forward_citation_scan	seed=arXiv:2407.11550v2; window=2024.07-2026.11; hits=68	6篇直接变体在8x单轮压缩下精度损失<1%，依赖末段观察窗	触发红海熔断折叠N-LIT-02，剥离出多轮失效假设	ANC-LIT-01
L-LIT-02	2026-11-27T16:50:00Z	N-LIT-03	explore	cross_community_query	query=("multi-turn agent" AND ("KV eviction" OR "prefix paging")); screened=46	最强单轮策略在20-turn工具调用掉点15.4%，尚无工具Schema感知驱逐方案	确认真实研究空白且资源可行，锁定立项切口N-LIT-03	ANC-LIT-02
```

---

## 6. 跨学科复合编排协议：`hybrid`（Multi-Paradigm Composition）

当单一课题横跨两种及以上认知范式时（例如：**数字人文与计算文献学** `humanities_text` + `compute_sim`、**机器学习系统** `compute_sim` + `eng_system`、或**先文献立项再转入实验攻关** `lit_scoping` -> `compute_sim`），将 `project.domain` 设为 `"hybrid"`，并遵守以下四条复合编排铁律：

1. **按版图分治与节点类型自动触发硬门控（Node-Kind Gate Routing）**：
   - 将不同范式的子任务划分至独立的 `territories`（例如 `T-PHILOLOGY` 负责底本源流考辨，`T-STYLOMETRY` 负责文体统计建模）。
   - **即使 `project.domain == "hybrid"`，只要某节点的 `kind == "textual_claim"`，`validate_atlas.py` 与前端 `Auditor` 仍强制激活 `RM-HUM-001`（禁二手充一手）与 `RM-HUM-002`（孤证不立与阐释边界）！** 决不允许以“数字人文”为由绕过原典核验。
2. **ADR 逐条绑定主导范式（Per-ADR Domain Tagging）**：
   - 在 `adr.jsonl` 中，每条决策记录的 `"domain"` 字段应填写该决策实际遵循的具体子范式（如 `"humanities_text"` 或 `"compute_sim"`），以便审查者按对应范式核验其 `interpretation_bound`。
3. **跨范式依赖与认知隔离边（Cross-Paradigm Epistemic Boundary）**：
   - 用 `edges` 中的 `relation: "depends_on"` 或 `"supports"` 显式连接跨范式节点，但**严禁直接用计算相关性替代史学/物理因果证明**。
   - 典型示例（计算文献学伪书考辨）：`experiment` 节点（N-gram / 词向量聚类发现某篇章用词偏离作者常模 `p < 0.01`）只能作为 `supports` 旁证输入至 `textual_claim` 节点；该 `textual_claim` 若要锁定“后人窜入”结论，仍必须具备 `primary_text` 版本/引书目录学锚点，并在 ADR `interpretation_bound` 中严格区分“计量文体异常”与“文献学伪作定谳”。
4. **阶段跃迁平滑演进（Lifecycle Handoff）**：
   - 当课题从前期 `lit_scoping` 立项探索进入实质研发时，无需废弃原图谱：将 `project.domain` 升级为 `"hybrid"`（或目标主范式），保留已锁定的 `N-LIT-*` 空白论证节点与已折叠的红海死胡同作为上游根基，在其下新建实验或系统版图（通过 `derives` 边衔接），实现从开题调研到终局结项的全生命周期连续留痕。
