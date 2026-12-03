---
name: research-map
description: >-
  创建、更新和恢复跨学科科研进度地图（research map）。用于跟踪多阶段研究、假设分支、讨论发现的问题、
  实验或文献证据和决策，生成可离线打开的交互式 HTML Atlas。支持密集关系全图、连续缩放、跨阶段拖动、
  问题旁支台账、证据门控和 STATE.md 交接。适用于计算仿真、工程系统、人文考据、文献调研及混合课题。
---

# Research Map（跨学科科研地图与认知门控引擎 `v1.0`）

`research-map` 将长周期跨学科研究收敛为**两分钟极速冷启动、无锚点不锁定、死胡同必留痕、L0/L1 渐进披露**的结构化状态机与暖白纸感六视图 Atlas。它专治四类长程科研失控：**跨会话上下文漂移**、**无证据支撑的幻觉定论**、**失败分支被静默删除导致重复踩坑**、以及**底层原始日志淹没核心决策对话**。

---

## 1. 工作区形态、范式枚举与图谱原语

### 1.1 五大学科范式枚举（`project.domain`）
- `"compute_sim"`：计算与仿真实验（数值计算、机器学习训练与消融、物理/算法仿真）
- `"eng_system"`：工程与系统设计（存储/分布式系统、编译器与内核、软硬件协同架构权衡）
- `"humanities_text"`：人文与史学文本考据（传世典籍版本校勘、出土简牍文书碑刻互证、年代与制度考辨）
- `"lit_scoping"`：文献综述与立项探索（双向滚雪球调研、最强基线反稻草人对齐、矛盾综合、立项止损熔断）
- `"hybrid"`：跨学科复合课题（按版图与节点类型组合多范式门控，如数字人文、ML Systems）

### 1.2 两种持久化运行模式（`schema_version: "1.0"`）
1. **标准工作区模式（首选）**：在项目根目录维护 `.research-map/`（UTF-8 无 BOM）：
   - `atlas.json`：全局图谱拓扑（`project`、`sync_digest`、`territories`、`nodes`、`edges`、`anchors`、`audit_findings`）
   - `adr.jsonl`：架构/学术决策记录（每行 1 个 JSON 对象，固化 `decision`、`alternatives_folded`、`interpretation_bound`）
   - `ledger.tsv`：按时间只增不删的实验/压测/读书校勘台账（严格 9 列：`ledger_id	timestamp	node_id	phase	action	input_or_edition	outcome_or_metric	decision_impact	anchor_id`）
   - `atlas.html`：零依赖单文件暖白纸感六视图地图（`Territory [1]` / `Workbench [2]` / `Auditor [3]` / `Evidence [4]` / `Focus [F]` / `⌘K`）
   - `issues.json`：讨论中对已有步骤提出的疑问，按父节点挂载，并保留逐次复核记录。新建工作区自带空台账，旧工作区也可按需添加。
   - `STATE.md`（可选导出）：供跨会话轻量交接的单文件快照
2. **纯对话轻量退化模式（无持久文件系统时）**：维护单一 `STATE.md`（含 `mode: "state_md"` YAML 头与机读标签），可直接由 [`scripts/validate_atlas.py`](scripts/validate_atlas.py) 校验。

### 1.3 节点生命周期与语义边速查
- **节点类型（`node.kind`）**：`"question"` | `"hypothesis"` | `"experiment"` | `"design"` | `"textual_claim"` | `"synthesis"` | `"milestone"`
- **节点五态（`node.status`）**：
  - `"exploring"`（候选问题/待验假说） $\rightarrow$ `"active"`（当前活跃执行前沿） $\rightarrow$ `"blocked"`（受困于缺失数据/善本/环境）
  - `"folded"`（**已证伪/止损死胡同**，硬门控要求保留死因与回收价值，**严禁删除节点**）
  - `"locked"`（**已核验定论/冻结基线**，硬门控要求已核验锚点 + `accepted` ADR + 阐释边界）
- **有向语义边（`edge.relation`）**：`"derives"`（衍生子问题） | `"supports"`（正向支撑） | `"refutes"`（反证证伪） | `"tests"`（实验/校勘检验） | `"supersedes"`（迭代替代旧方案） | `"depends_on"`（跨模块/跨范式前置依赖）
- **证据锚点类型（`anchor.kind`）**：`"metric_run"` | `"commit_artifact"` | `"primary_text"` | `"literature_doi"` | `"negative_trace"`（层级 `source_tier`: `"primary"` | `"secondary"` | `"derived"`）

### 1.4 启用边界与反过度工程准则（When to Use vs Skip）
- **立即启用 `research-map`**：多轮演进课题、多分支假说比选、系统架构权衡、消融矩阵实验、跨版本古籍/碑志互证考辨、开题系统性文献调研，或用户要求“建科研地图 / 恢复上次研究进度 / 折叠死胡同 / 导出 Atlas”。
- **免建图直答（避免重器轻用）**：单步概念问答、一次性几十行语法修补、或无需假设分支与证据留痕的简单文本润色。

---

## 2. 按需渐进加载表（On-Demand Reference Loading）

**严禁在日常 `Sync` 回合一次性读取全部 `./references/*` 文档！** 严格按当前动作按需加载，将常规回合上下文开销控制在 2,000 tokens 以内：

| 当前执行阶段 / 触发条件 | 按需读取的参考文件 | 何时必须跳过加载（防上下文膨胀） |
| --- | --- | --- |
| **常规 `2. Sync`**（熟悉字段，仅追加台账、锚点并更新 `<= 3` 条 L1 增量） | **不读取任何 `./references/*`**；直接更新文件并运行 [`scripts/validate_atlas.py`](scripts/validate_atlas.py) | 日常 80% 以上的实验/阅读推进回合均跳过 |
| **`1. Init` 立项建图**、切换学科范式、编写 `node.facets`、撰写人文三层 `interpretation_bound`、或执行 **`4. Audit` 认知审计** | [`references/domain-adapters.md`](references/domain-adapters.md)（仅精读当前 `domain` 对应章节与 `hybrid` 复合规则） | 节点四面体规格与门控准则已定型且未做认知审计时跳过 |
| 手工构造/修复 JSON·JSONL·TSV、排查 `RM-*` 校验报错、或手写纯对话 `STATE.md` 语法标签 | [`references/data-schema.md`](references/data-schema.md) | 通过 `--init` 建库且 `validate_atlas.py` 校验全绿时跳过 |
| 定制前端视觉与交互、检查暖白纸感六视图密度上限或核对 `window.ATLAS_DATA` 注入标记 | [`references/ui-spec.md`](references/ui-spec.md) 与模板 [`assets/atlas-template.html`](assets/atlas-template.html) | 直接调用 `--render` 生成标准 `atlas.html` 时跳过 |
| 需要对照完整端到端样板工作区（人文史学考据 / 计算仿真实验）核验写法 | [`examples/tang-silk-road-philology/`](examples/tang-silk-road-philology/) 或 [`examples/sparse-attention-sim/`](examples/sparse-attention-sim/) | 已有现成工作区结构可循时跳过 |

---

## 3. 两分钟极速冷启动协议（2-Minute Cold-Start Protocol）

任何新会话接手已有课题时，必须在 **< 2 分钟、< 2,000 tokens** 内恢复全局战略态势。**冷启动阶段严禁通读 `ledger.tsv` 历史全表、原始训练日志、长篇论文全文或已折叠分支的底层报错文件！**

### 路径 A：`.research-map/` 标准工作区读取顺序
1. **读北极星与最新脉搏**：读取 `atlas.json` 顶层 `project`（`domain`, `north_star`, `cold_start_summary`）与 `sync_digest`（`seq`, `l0_pulse`, `l1_deltas`）。
2. **读活跃前沿与负向护栏**：读取 `territories[]`；在 `nodes[]` 中完整读取 `status` 为 `"active"`、`"blocked"`、`"exploring"` 的前沿节点；对 `"locked"` 节点仅读取 `id`、`title`、`lock_meta.adr_id`；对 `"folded"` 节点仅读取 `id`、`title`、`fold_meta.fold_reason`（载入“禁重复踩坑清单”）。
3. **读生效边界与台账尾行**：在 `adr.jsonl` 中仅过滤 `status == "accepted"` 的记录（提取 `decision` 与 `interpretation_bound`）；在 `ledger.tsv` 中**仅读取表头与末尾最多 5 行**。
4. **输出冷启动就绪确认**：先用 3–4 行简报向用户复述当前 `L0 Pulse`、活跃前沿节点与下一步 `next_action`，再开始实质操作。

### 路径 B：纯对话 `STATE.md` 读取顺序
1. 读取 YAML 头信息（`domain`, `title`, `north_star`, `cold_start_summary`, `updated_at`）、`## L0 Pulse`、`## L1 Deltas (Max 3)`、`## Territories & Frontier Nodes` 与 `## Locked Claims & ADRs`（重点关注 `- Bound:` 行）。
2. 扫读 `## Folded Dead-Ends (Archive)` 中的 `FoldReason` 与 `Salvage`，避免重蹈已证伪路径。

### 冷启动就绪复述模板（新会话首轮简短确认）
```markdown
**⚡ 2-Minute Cold-Start 已恢复**（`seq #<N>` · `<domain>` · 锁定 `<L>` / 活跃 `<A>` / 已折叠 `<F>`）
- **北极星与脉搏**：<复述 1 句 l0_pulse>
- **负向禁行护栏**：已载入 `<F>` 条折叠死胡同（含 `<关键已折叠节点ID与简短死因>`），本轮绝不重复试错。
- **本轮推进目标**：聚焦 `<active_node_id>` 执行 `<next_action>`。
```

---

## 4. 四大硬门控不变量与十条校验规则（Hard Gating Invariants）

所有状态落盘均受 [`scripts/validate_atlas.py`](scripts/validate_atlas.py) 与 `atlas.html` 内置 `Auditor` 视图双重硬门控约束：

| 核心不变量 | 规则代码 | 强制门控判定标准 |
| --- | --- | --- |
| **契约、拓扑与冷启动完整** | `RM-SCHEMA-001`<br>`RM-GRAPH-001`<br>`RM-COLD-001` | 文件/章节、UTF-8 编码、`schema_version: "1.0"`、9 列 TSV 表头及全部枚举合法（`RM-SCHEMA-001`）；全局 ID 唯一，所有节点/边/锚点/ADR/台账交叉引用闭合且 `parent_id` 无环（`RM-GRAPH-001`）；`north_star`、`cold_start_summary`、`l0_pulse` 均非空（`RM-COLD-001`）。 |
| **L1 增量 ≤ 3** | `RM-SYNC-001` | `len(sync_digest.l1_deltas) <= 3`（**超过 3 条立即报 Blocker**），且每条增量的 `node_id` 与非空 `anchor_id` 必须真实可解析；倒逼高信噪比归纳。 |
| **无锚点不锁定** | `RM-LOCK-001`<br>`RM-LOCK-002` | 凡 `status == "locked"` 节点：① `anchor_refs` 至少含 1 个存在于 `anchors[]`、`verified == true` 且 `locator` 与 `quote_or_metric` 均非空的锚点（`RM-LOCK-001`）；② `lock_meta` 非空，`adr_id` 指向 `adr.jsonl` 中 `status == "accepted"`、覆盖该节点且 `decision` 与 `interpretation_bound` 均非空的 ADR（`RM-LOCK-002`）。 |
| **折叠必留痕** | `RM-FOLD-001`<br>`RM-FOLD-002` | 凡 `status == "folded"` 节点：① 严禁删除节点，`fold_meta` 必须具备 `len(fold_reason.strip()) >= 10` 的具体死因与非空 `salvage_value` 回收价值（`RM-FOLD-001`）；② 必须关联至少 1 个有效锚点（如 `negative_trace`）**或**在 `ledger.tsv` 留有匹配 `node_id` 的执行/校勘记录（`RM-FOLD-002`）。 |
| **一二手史料严辨与防过度阐释** | `RM-HUM-001`<br>`RM-HUM-002` | 当 `project.domain == "humanities_text"` 或 `node.kind == "textual_claim"` 时：① **严禁仅凭 `secondary`（近现代二手论著）或 `derived` 锚点锁定节点**，必须具备 `>= 1` 条 `verified: true` 且 `source_tier == "primary"` 的一手原典/档案/出土文书锚点（`RM-HUM-001`）；② 若仅凭**唯一 1 条 `primary` 锚点（孤证）**锁定，对应 ADR 的 `interpretation_bound` 必须 `>= 15` 字并明确限定阐释边界（缺失即报 Blocker，齐备则输出 `info` 孤证提示，`RM-HUM-002`）。 |

### 常见门控阻断速修指引（Blocker Quick-Fix）
- 命中 **`RM-SYNC-001`**：检查 `sync_digest.l1_deltas` 是否超出 3 条，合并次要进展至 `ledger.tsv`，仅保留前 3 条关键跃迁。
- 命中 **`RM-LOCK-001` / `RM-HUM-001`**：若尚未核对原书卷页或未跑完复现实验，先将节点退回 `"active"` 或 `"blocked"`，切勿伪造 `verified: true` 或将二手论著篡改为 `"primary"`。
- 命中 **`RM-LOCK-002` / `RM-HUM-002`**：在 `adr.jsonl` 补齐 `status: "accepted"` 决策并写实 `interpretation_bound`（不少于 15 字，明确适用前提与禁推范围），再回填节点 `lock_meta.adr_id`。
- 命中 **`RM-FOLD-001` / `RM-FOLD-002`**：补全 `fold_meta.fold_reason`（`>= 10` 字）与 `salvage_value`，并在 `ledger.tsv` 或 `anchors[]` 补挂支撑该死胡同判定的实测/比勘记录。

---

## 5. 五步核心控制流与标准 CLI 调用（Five-Step Core Control Flow）

下表的 `<skill_dir>` 指当前这份 `SKILL.md` 所在目录，`<dir>` 指课题项目目录。Windows 上可用项目 Python 的完整路径或 `py -3` 运行这些命令。

| 命令用途 | 标准 CLI 调用格式 |
| --- | --- |
| **初始化工作区** | `python "<skill_dir>/scripts/validate_atlas.py" --init <dir> --domain <domain> --title "<title>" --north-star "<question>"` |
| **常态门控校验** | `python "<skill_dir>/scripts/validate_atlas.py" <path>`（`<path>` 支持 `.research-map/` 目录、`atlas.json` 或 `STATE.md`） |
| **机读体检报告** | `python "<skill_dir>/scripts/validate_atlas.py" <path> --json`（封版严检可附加 `--strict` 将告警升为阻断） |
| **生成可缩放的科研地图** | `python "<skill_dir>/scripts/validate_atlas.py" "<项目路径>" --strict --interactive --render`，输出 `.research-map/atlas.html`。可在 `--render` 后指定 HTML 文件路径。 |
| **导出冷启动快照** | `python "<skill_dir>/scripts/validate_atlas.py" <dir> --export-state-md <out.md>` |

### Step 1: `Init`（立项建图与范式定标）
1. 与用户对齐可证伪/可回答的北极星问题 `north_star` 及主导范式 `domain`（跨领域课题选 `"hybrid"`）。
2. 阅读 [`references/domain-adapters.md`](references/domain-adapters.md)，运行 `--init` 创建 `.research-map/` 工作区。
3. 规划 1–4 个正交版图（`territories`，指定色标 `color_token`: `"cobalt"` | `"ochre"` | `"jade"` | `"cinnabar"` | `"plum"` | `"amber"`），并为首批根节点与假说节点补全四面体 `facets`（`object`, `method`, `anchor_spec`, `gate_rule`）。
4. **建图自检清单**：
   - [ ] `north_star` 是否具备明确的证伪/判别标准（而非宽泛口号）？
   - [ ] 每个初始活跃节点（`status: "active"`）是否均已填写具体可执行的 `next_action`？
   - [ ] 运行 `validate_atlas.py <dir>` 是否退出码为 `0`？

### Step 2: `Sync`（轻量增量同步）
1. **先落台账与证据**：将本轮实验、压测、古籍校勘或文献筛查追加一行至 `ledger.tsv`（字段内严禁含原始换行或制表符，统一替换为空格）；产生关键实测产物、原典卷页摘录或失败日志时，登记至 `atlas.json["anchors"]` 并标注真实的 `source_tier` 与 `verified` 布尔值。
2. **再更状态与脉搏**：更新目标节点 `status`、`confidence`（`0.0`–`1.0`）、`next_action`；刷新 `project.updated_at` 与 `project.cold_start_summary`；覆写 `sync_digest`（`seq + 1`，更新 `l0_pulse`，精选 **不超过 3 条** `l1_deltas`，类型限 `"advance"` | `"fold"` | `"lock"` | `"pivot"` | `"blocker"`）。
3. **反噪音与合并铁律（Anti-Noise Rules）**：
   - 语法报错修复、环境重装、网络超时重跑等工程琐事**只记入 `ledger.tsv`，严禁膨胀为新图谱节点**。
   - 若单轮推进涉及超过 3 项变动，必须在 `l1_deltas` 中只保留最具战略影响的前 3 项（优先级：`lock` > `fold` > `blocker` > `pivot` > `advance`），其余细节留存 `ledger.tsv`。
   - 每次修改后立即执行 `validate_atlas.py <dir>` 确认 `RM-SYNC-001` 等规则全绿。

### Step 3: `Fold / Checkpoint`（死胡同折叠与里程碑锁定）
- **`blocked` 与 `folded` 严格区分**：
  - 暂缺外部条件（如待借阅善本影印件、待申请多卡配额、待修复测试桩）设为 `status: "blocked"`，并在 `next_action` 写明解阻路径；
  - 假设已被实测数据/原典反证推翻，或触发立项熔断红线，必须果断设为 `status: "folded"`。
- **折叠死胡同核查单（`Fold`）**：
  - [ ] 节点仍保留在 `nodes[]` 中（**绝不物理删除**），`next_action` 置为 `null`；
  - [ ] `fold_meta` 已完整写入 `folded_at`、不少于 10 字的具体死因 `fold_reason`、以及可供后续分支复用的 `salvage_value`（`RM-FOLD-001`）；
  - [ ] 已挂载至少 1 个有效锚点（如 `negative_trace`）或在 `ledger.tsv` 中存在对应 `node_id` 行（`RM-FOLD-002`），必要时向新方案连出 `"refutes"` 或 `"supersedes"` 边。
- **锁定结论核查单（`Checkpoint / Lock`）**：
  - [ ] 节点 `facets.gate_rule` 逐条核验通过，`next_action` 置为 `null`；
  - [ ] `anchor_refs` 非空，所有引用锚点均满足 `verified: true` 且 `locator`、`quote_or_metric` 非空（`RM-LOCK-001`）；
  - [ ] 若为 `humanities_text` 或 `textual_claim`，至少含 1 条 `source_tier: "primary"` 一手史料锚点（`RM-HUM-001`）；
  - [ ] 已在 `adr.jsonl` 追加 `status: "accepted"` 决策，明确 `alternatives_folded` 与非空 `interpretation_bound`（人文孤证须 `>= 15` 字并按**【字面记载】/【互证史实】/【推论假说】**三分，`RM-LOCK-002`、`RM-HUM-002`）；
  - [ ] 节点 `lock_meta` 已绑定上述 `adr_id` 与 `gate_passed` 列表。

### Step 4: `Audit`（独立认知与结构体检）
1. 运行 `validate_atlas.py <path> --json`（里程碑交付前可加 `--strict`）检查全部 `RM-*` 规则零 Blocker。
2. 对照 [`references/domain-adapters.md`](references/domain-adapters.md) 的学科体检清单逐条排查方法论盲区（如：单种子偶然性、算力不等权对比、遗漏 P99 尾延迟与崩溃恢复、二手论著冒充一手原典、同源史料伪互证、滥用默证、稻草人弱基线），将发现记入 `audit_findings[]`（含 `severity`: `"blocker"` | `"warning"` | `"info"` 及可执行 `remediation`）。

### Step 5: `Render`（暖白纸感 Atlas 渲染与交付）

交付科研地图时使用上表的 `--interactive --render`。HTML 内嵌界面、研究图和本次导出的旁支数据，可单独复制给读者。新工作区带有 `issues.json`，只用 `--render` 也会生成这一版。已有自定义模板或二次发布脚本的项目，沿用项目的刷新入口。按需加 `--export-state-md`，交付时链接到实际生成的 HTML。

全图优先展示活跃阶段，放大后各阶段按研究顺序从左到右排列。点阶段只定位镜头，两种视图保留同一组当前可见的节点、有向边与问题旁支。遇到较长的正式题名，给阶段、节点或问题补一个能区分相邻条目的 `short_title`；详情保留原题。见[可直接打开的示例](examples/sparse-attention-sim/atlas.html)和[版图交互规范](references/ui-spec.md)。

讨论中发现老步骤可能有误时，先按父节点和疑问查重。同一问题沿用编号，记录来源和下一步验证。后续进展追加到历史，解决时附可复核的证据。字段和重新导出方法见[问题旁支台账](references/issue-branches.md)。

---

## 6. 纯对话退化模式 `STATE.md` 速查骨架

无文件工作区时，严格按以下六节结构与机读内联标签维护单一 `STATE.md`（详见 [`references/data-schema.md`](references/data-schema.md) 第 7 节；该文件可直接传入 `validate_atlas.py STATE.md` 校验）：

```markdown
---
schema_version: "1.0"
mode: "state_md"
project_id: "proj-tang-suiye"
domain: "humanities_text"
title: "唐代安西碎叶镇置废年代考辨"
north_star: "碎叶镇于何时正式列置为安西四镇之一，其间史料互证与推论边界何在？"
cold_start_summary: "已合校《新唐书·地理志》与《王方翼神道碑》锁定调露元年（679）筑城置镇定论，折叠咸亨元年旧说，当前推进开元七年替置细考。"
sync_seq: 2
updated_at: "2026-11-27T17:00:00Z"
---

## L0 Pulse
调露元年（679）碎叶筑城置镇已获碑史双重一手互证锁定；当前聚焦开元七年（719）焉耆替碎叶之诏令系年。

## L1 Deltas (Max 3)
- [DELTA:lock] [NODE:N-01] 凭《新唐书·地理志》与《王公神道碑》互证锁定调露元年筑碎叶城 [ANCHOR:ANC-01]
- [DELTA:fold] [NODE:N-03] 折叠咸亨元年筑城误说并回收类书连抄夺字校勘通例 [ANCHOR:ANC-02]

## Territories & Frontier Nodes
### [T-01] 碎叶始置与替置考 — 碎叶何时入列及移出安西四镇建制？
- [NODE:N-02] [STATUS:active] [KIND:textual_claim] **开元七年焉耆替碎叶诏令月份比勘** (conf: 0.70) — 待核《册府元龟》卷999影印本异文 [ANCHOR:-] [ADR:-]

## Folded Dead-Ends (Archive)
- [NODE:N-03] [STATUS:folded] [TERRITORY:T-01] **咸亨元年（670）碎叶筑城说** | FoldReason: 《王公神道碑》明载仪凤末方迁安西副都护，咸亨元年吐蕃陷安西罢四镇绝无筑城可能 | Salvage: 厘清晚出类书连抄罢镇诏与复置注之致误机制 [ANCHOR:ANC-02] [LEDGER:L-02]

## Locked Claims & ADRs
- [NODE:N-01] [STATUS:locked] [TERRITORY:T-01] [KIND:textual_claim] **调露元年（679）王方翼筑碎叶城列置四镇** — 正史地理志与当代神道碑异源互证闭合 [ANCHOR:ANC-01(primary,verified),ANC-02(primary,verified)] [ADR:ADR-01(accepted)]
  - Bound: 【字面与互证史实】仅锁定679年王方翼筑碎叶镇城史实；【禁推边界】城址十二门屈曲平面与现存考古遗址具体夯土分期对应关系尚待发掘报告互证，不作定论外推。

## Recent Ledger Tail
| ledger_id | timestamp | node_id | phase | action | input_or_edition | outcome_or_metric | decision_impact | anchor_id |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| L-01 | 2026-11-27T15:10:00Z | N-01 | collation | check_locus | 《新唐书·卷四〇·地理志四》中华书局1975年本第1046页 | 核实调露元年王方翼筑碎叶城注文无异文 | 确立正史一手本证 | ANC-01 |
| L-02 | 2026-11-27T15:40:00Z | N-03 | fold | check_epitaph | 张说《张燕公集·卷一八》四部丛刊本叶六b-七a | 证实仪凤四年改元调露时筑城，证伪咸亨说 | 折叠N-03并完成碑史互证 | ANC-02 |
```

---

## 7. L0 / L1 / L2 / L3 四级渐进披露对话输出规范

对话输出与 `atlas.html` 六视图严格协同分工，确保主对话永远高信噪比、不刷屏：

| 披露层级 | 承载内容 | 对话输出规则 | 对应 `atlas.html` 视图 |
| --- | --- | --- | --- |
| **L0 北极星脉搏** | 1–2 句话概括距离 `north_star` 的全局进展、收敛度与核心瓶颈 | **每轮必出**（置于回复首行） | 顶栏脉搏条 + `Workbench [2]` |
| **L1 关键增量** | 本轮**最多 3 条**关键跃迁（`advance`/`fold`/`lock`/`pivot`/`blocker`），附节点与锚点/ADR ID | **每轮必出**（严守 `<= 3` 条配额） | `Territory [1]` 卡片 + `Workbench [2]` 三槽格 |
| **L2 门控与证据摘要** | 特定节点的四面体 `facets`、ADR `interpretation_bound`、死胡同 `fold_meta` 或体检计分卡 | **按需输出**（仅在 `Lock`、`Audit` 或用户追问“为何放弃某分支/证据何在”时展开） | `Focus [F]` 抽屉 + `Auditor [3]` + `Evidence [4]` |
| **L3 原始执行痕迹** | 完整训练输出、火焰图原始采样、长篇古籍点校录文、百篇文献筛查明细表 | **默认严禁输出至对话**（落盘至产物文件与 `ledger.tsv` 定位符，仅在用户明令索取原文时展示） | `Workbench [2]` 台账检索 + 外部源文件定位符 |

### 标准回合回复模板（`Sync` / `Fold` / `Lock` 直接套用）

```markdown
**🧭 L0 北极星脉搏**（`seq #<N>` · `<domain>`）
<1–2 句话凝练交代距离 north_star 的全局收敛度、最新突破与当前核心瓶颈。>

**📌 L1 关键增量（本轮 <k>/3）**
- 🔒 **[LOCK]** `<node_id>` **<节点标题>**：<一句话结论与阐释边界摘要>（锚点：`<anchor_id>` · 决策：`<adr_id>`）
- 🗂️ **[FOLD]** `<node_id>` **<折叠分支标题>**：因 <核心死因> 折叠；回收：<salvage_value>（留痕：`<anchor_or_ledger_id>`）
- 🚀 **[ADVANCE]** `<node_id>` **<前沿节点标题>**：<关键进展或阶段实测指标>（锚点：`<anchor_id>`）

**⏭️ 下一步前沿与科研地图**
- **紧接动作**：`<active_node_id>` — <具体可执行的 next_action>
- **交互地图**：附生成的 `atlas.html` 的可点击绝对路径，并据实际校验结果报告状态。
```

### 独立体检回复模板（`Step 4: Audit` 专用）

```markdown
**🩺 Research-Map 认知与门控体检报告**（结论：`PASS` / `BLOCKED` · Blocker `0` · Warning `<w>` · Info `<i>`）
- **硬门控核验**：`RM-SCHEMA-001` 至 `RM-COLD-001` 校验完毕（L1 配额 `<k>/3`，锁定节点锚点与 ADR 覆盖率 `100%`，折叠死胡同留痕率 `100%`）。
- **学科认知审视**：<列出发现的 `RM-HUM-002` 孤证提示、基线对齐风险或整改动作；若全绿则写明已核验的关键方法论防线。>
```
