# Research-Map Canonical Data Schema & Validation Specification (`v1.0`)

> **Scope**: Authoritative data contract, file lifecycle specification, state machine rules, `RM-*` epistemic validation rulebook, HTML `ATLAS_DATA` injection contract, and pure-chat `STATE.md` fallback grammar for the `research-map` skill.

---

## 1. Workspace Layout & File Lifecycle Responsibilities

A standard filesystem workspace stores all canonical state inside `<project_root>/.research-map/` (UTF-8 without BOM, LF or CRLF line endings):

```text
<project_root>/
└── .research-map/
    ├── atlas.json      # Canonical graph topology, node facets, anchors, and latest L0/L1 sync snapshot
    ├── adr.jsonl       # Append-friendly Architecture/Research Decision Records (1 JSON object per line)
    ├── ledger.tsv      # Chronological execution, experiment, or philological reading log (9-column TSV)
    ├── issues.json     # Follow-up questions and verification history, keyed to research nodes (optional in existing projects)
    ├── atlas.html      # Standalone interactive Cartographic Warm-Paper UI (compiled via --render)
    └── STATE.md        # 2-minute cold-start digest & pure-chat single-file fallback (exported or hand-maintained)
```

| File | Primary Role | Read Cadence | Write Cadence | Source-of-Truth Scope |
| :--- | :--- | :--- | :--- | :--- |
| [`issues.json`](issue-branches.md) | Questions attached to existing nodes. | When reviewing a branch | Append a dated entry when its investigation advances. | Question status, sources and resolution evidence |
| `atlas.json` | Global research graph, territories, frontier/folded/locked nodes, verified anchors, and `sync_digest` (`l0_pulse` + `<= 3` `l1_deltas`). | Every **Cold Start** & **Sync** turn | Updated in place on **Init / Sync / Fold / Lock / Audit** | Current state & topology |
| `adr.jsonl` | Immutable record of major methodological pivots, scope gates, and claim-locking justifications (`interpretation_bound`). | **Cold Start** (accepted ADRs) & **Lock / Audit** | Append new line or supersede status on **Checkpoint / Lock** | Epistemic commitments & bounds |
| `ledger.tsv` | Append-only chronological trail of experiments, ablations, negative runs, edition collations, and literature sweeps. | **On-demand only** (never bulk-read on Cold Start!) | Append row(s) on every empirical/textual execution step | Raw provenance & dead-end trace |
| `atlas.html` | Zero-dependency interactive visual folio embedding compiled `window.ATLAS_DATA`. | Opened by researcher in browser | Re-compiled via `validate_atlas.py <dir> --render` | Derived presentation artifact |
| `STATE.md` | Ultra-compact `<2k token` human/LLM snapshot; doubles as standalone state carrier when no filesystem workspace exists. | **Cold Start** in pure-chat sessions | Exported via `--export-state-md` or edited directly in pure-chat mode | Portable / pure-chat state |

---

## 2. Node Lifecycle State Machine

Every node in `atlas.json["nodes"]` follows a strict five-state epistemic lifecycle. Transitions into `folded` and `locked` are **hard-gated** by `validate_atlas.py`.

```mermaid
stateDiagram-v2
    [*] --> exploring : Spawn question / hypothesis / branch
    exploring --> active : Commit active execution / reading plan
    active --> exploring : De-prioritize back to backlog
    active --> blocked : Hit missing data, tooling bug, or inaccessible edition
    blocked --> active : Blocker resolved via new anchor or pivot
    exploring --> folded : Pruned early (requires fold_meta + trace)
    active --> folded : Falsified / negative run / textual refutation (RM-FOLD-001/002)
    blocked --> folded : Abandoned due to intractable blocker (RM-FOLD-001/002)
    active --> locked : Verified anchors + Accepted ADR + Domain gates (RM-LOCK-001/002, RM-HUM-001/002)
    locked --> active : Re-opened if new counter-evidence supersedes ADR
    folded --> active : Revived if blocking assumption changes
```

### Status Semantics

| `status` | Meaning | Hard Entry Invariants |
| :--- | :--- | :--- |
| `"exploring"` | Candidate question, unverified hypothesis, or unscheduled design branch. | Valid `facets` and `territory_id`. |
| `"active"` | Current execution frontier actively consuming experiments, builds, or textual collation. | Concrete `next_action` strongly recommended. |
| `"blocked"` | Frontier stalled by an explicit external dependency, missing primary edition, or hardware/env bottleneck. | Document blocker cause in `summary` or `sync_digest.l1_deltas`. |
| `"folded"` | Falsified hypothesis, unstable parameter regime, refuted dating claim, or pruned scope branch. **Never deleted.** | `RM-FOLD-001` (`fold_meta` with `fold_reason >= 10` chars + `salvage_value`) **AND** `RM-FOLD-002` (`>= 1` valid `anchor_refs` OR `>= 1` `ledger.tsv` row). |
| `"locked"` | Epistemically verified conclusion or frozen architectural baseline ready for downstream citation/dependency. | `RM-LOCK-001` (`>= 1` `verified: true` anchor with non-empty `locator` & `quote_or_metric`) **AND** `RM-LOCK-002` (`lock_meta.adr_id` -> `accepted` ADR covering node with `decision` & `interpretation_bound`), plus `RM-HUM-001/002` when humanities/textual. |

---

## 3. `atlas.json` Complete Schema (`schema_version: "1.0"`)

### 3.1 Top-Level Object

| Key | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `schema_version` | `"1.0"` | Yes | Exact string `"1.0"`. |
| `project` | `Project` | Yes | Global project identity, paradigm, North Star question, and cold-start summary. |
| `sync_digest` | `SyncDigest` | Yes | Latest turn synchronization pulse (`l0_pulse`) and incremental delta slots (`<= 3`). |
| `territories` | `Territory[]` | Yes | High-level thematic regions partitioning the research map (`>= 1` recommended). |
| `nodes` | `Node[]` | Yes | Research graph nodes across all territories and lifecycle states. |
| `edges` | `Edge[]` | Yes | Directed epistemic/causal links (`derives`, `supports`, `refutes`, `tests`, `supersedes`, `depends_on`). |
| `anchors` | `Anchor[]` | Yes | Verbatim empirical metrics, code artifacts, primary classical loci, DOIs, or negative traces. |
| `audit_findings` | `AuditFinding[]` | Yes | Recorded epistemic or structural audit items (`[]` when clean). |

### 3.2 `project` Object

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `str` | Non-empty, slug/ID | Stable project identifier (e.g., `"proj-tang-suiye"`). |
| `title` | `str` | Non-empty | Human-readable research project title. |
| `domain` | `str` (enum) | `"compute_sim"` \| `"eng_system"` \| `"humanities_text"` \| `"lit_scoping"` \| `"hybrid"` | Primary research methodology paradigm. |
| `north_star` | `str` | Non-empty (`RM-COLD-001`) | Core overarching research question or falsifiable thesis driving the entire map. |
| `created_at` | `str` | ISO-8601 string | Workspace creation timestamp (e.g., `"2026-11-20T09:00:00Z"`). |
| `updated_at` | `str` | ISO-8601 string | Latest state mutation timestamp. |
| `cold_start_summary` | `str` | Non-empty (`RM-COLD-001`) | 2–5 sentence executive orientation enabling any agent/human to grasp current global state in `<2 min` without reading `ledger.tsv`. |

### 3.3 `sync_digest` Object

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `seq` | `int` | `>= 0` | Monotonically increasing synchronization sequence counter. |
| `timestamp` | `str` | ISO-8601 string | Timestamp of this sync digest. |
| `l0_pulse` | `str` | Non-empty (`RM-COLD-001`) | 1–2 sentence headline status relative to `project.north_star`. |
| `l1_deltas` | `L1Delta[]` | **`len <= 3`** (`RM-SYNC-001`) | At most **3** high-signal incremental changes from the latest research cycle. |

**`L1Delta` item fields**:
- `node_id` (`str`, required): Must match an existing `nodes[].id` (`RM-SYNC-001`).
- `kind` (`str`, enum): `"advance"` \| `"fold"` \| `"lock"` \| `"pivot"` \| `"blocker"`.
- `summary` (`str`, required): Concise 1-line delta explanation.
- `anchor_id` (`str`, required; use `""` only for pure `"blocker"`/`"pivot"` deltas not yet tied to an anchor; if non-empty, must resolve in `anchors[]`).

### 3.4 `territories[]` Item Object

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `str` | Unique non-empty | Territory identifier (e.g., `"T-CHRON"`, `"T-KERNEL"`). |
| `title` | `str` | Non-empty | Editorial title of this research region. |
| `question` | `str` | Non-empty | Sub-question governing this territory. |
| `order` | `int` | `>= 0` | Display and reading order across territories. |
| `color_token` | `str` | Non-empty | Cartographic pigment token (`"cobalt"`, `"ochre"`, `"jade"`, `"cinnabar"`, `"plum"`, `"amber"`). |
| `summary` | `str` | Non-empty | Brief scope note for the territory hull. |

### 3.5 `nodes[]` Item Object

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `str` | Unique non-empty | Node identifier (e.g., `"N-Q1"`, `"N-H1"`, `"N-EXP-02"`, `"N-CLM-01"`). |
| `territory_id` | `str` | Resolves to `territories[].id` | Owning territory (`RM-GRAPH-001`). |
| `parent_id` | `str \| null` | `null` or resolves to `nodes[].id`, acyclic | Structural parent node in the hypothesis/question tree (`RM-GRAPH-001`). |
| `title` | `str` | Non-empty | Crisp node headline (clamped to 2 lines on Territory cards). |
| `kind` | `str` (enum) | `"question"` \| `"hypothesis"` \| `"experiment"` \| `"design"` \| `"textual_claim"` \| `"synthesis"` \| `"milestone"` | Epistemic role of the node. |
| `status` | `str` (enum) | `"exploring"` \| `"active"` \| `"blocked"` \| `"locked"` \| `"folded"` | Lifecycle status. |
| `confidence` | `float` | `0.0 <= confidence <= 1.0` | Calibrated epistemic confidence score (`0.0`–`1.0`). |
| `summary` | `str` | Non-empty | Concise substantive summary (displayed in `Focus` drawer). |
| `facets` | `NodeFacets` | Required 4-key object | Domain-adaptive methodology facets (`object`, `method`, `anchor_spec`, `gate_rule`). |
| `anchor_refs` | `str[]` | Every ID resolves to `anchors[].id` | Evidence anchors attached to this node. |
| `adr_refs` | `str[]` | Every ID resolves to `adr.jsonl` | Linked ADR IDs governing this node. |
| `fold_meta` | `FoldMeta \| null` | Required if `status == "folded"` | `{ "folded_at": str, "fold_reason": str (>=10 chars), "salvage_value": str }`. |
| `lock_meta` | `LockMeta \| null` | Required if `status == "locked"` | `{ "locked_at": str, "adr_id": str, "gate_passed": [str] }`. |
| `next_action` | `str \| null` | `str` or `null` | Immediate next empirical/textual step (`null` when `locked` or `folded`). |
| `position` | `Position \| null` | `{ "x": number, "y": number } \| null` | Optional canvas coordinates; when `null`, UI performs deterministic territory tree auto-layout. |

**`facets` sub-object** (all 4 keys required strings):
- `object`: Research object / corpus / workload / target module.
- `method`: Experimental protocol / ablation design / philological collation method / review matrix.
- `anchor_spec`: Expected evidence format required to settle this node.
- `gate_rule`: Explicit falsification or lock criterion for this node.

### 3.6 `edges[]` Item Object

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `from` | `str` | Resolves to `nodes[].id`, `from != to` | Source node ID (`RM-GRAPH-001`). |
| `to` | `str` | Resolves to `nodes[].id`, `from != to` | Target node ID (`RM-GRAPH-001`). |
| `relation` | `str` (enum) | `"derives"` \| `"supports"` \| `"refutes"` \| `"tests"` \| `"supersedes"` \| `"depends_on"` | Semantic edge relation rendered on Bézier connectors. |
| `label` | `str \| null` | Optional short string or `null` | Optional compact edge annotation. |

### 3.7 `anchors[]` Item Object

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `str` | Unique non-empty | Anchor identifier (e.g., `"ANC-001"`). |
| `kind` | `str` (enum) | `"metric_run"` \| `"commit_artifact"` \| `"primary_text"` \| `"literature_doi"` \| `"negative_trace"` | Evidence modality. |
| `title` | `str` | Non-empty | Human-readable label for the evidence item. |
| `locator` | `str` | Non-empty for locked refs | Exact pinpoint locator: classical edition/juan/page (`《新唐书·地理志》中华书局1975年点校本卷43下页1153`), run artifact path + seed, git commit SHA, or DOI + section/table. |
| `quote_or_metric` | `str` | Non-empty for locked refs | Verbatim classical/archival quotation OR exact numerical metric summary (`mean ± std`, throughput, error bound). |
| `source_tier` | `str` (enum) | `"primary"` \| `"secondary"` \| `"derived"` | Epistemic tier: `"primary"` (first-hand primary text, archaeological/archival document, raw direct experiment/benchmark), `"secondary"` (modern scholarship, secondary review/citation), `"derived"` (synthetic calculation, heuristic interpolation). |
| `verified` | `bool` | `true` \| `false` | Whether the locator and verbatim quote/metric have been directly verified against the source. |
| `ledger_id` | `str \| null` | `null` or resolves to `ledger.tsv` | Originating execution/reading log row ID (`RM-GRAPH-001`). |
| `created_at` | `str` | ISO-8601 string | Creation timestamp. |

### 3.8 `audit_findings[]` Item Object

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `str` | Unique non-empty | Finding identifier (e.g., `"AUD-001"`). |
| `severity` | `str` (enum) | `"blocker"` \| `"warning"` \| `"info"` | Severity tier. |
| `rule_code` | `str` | e.g., `"RM-HUM-002"` | Associated rule code. |
| `node_id` | `str \| null` | `null` or resolves to `nodes[].id` | Target node (or `null` if workspace-level). |
| `message` | `str` | Non-empty | Diagnostic description. |
| `remediation` | `str` | Non-empty | Actionable fix instruction. |

---

## 4. `adr.jsonl` & `ledger.tsv` Specifications

### 4.1 `adr.jsonl` (JSON Lines — 1 JSON object per non-empty line)

Every non-empty line in `.research-map/adr.jsonl` MUST parse as a JSON object with these exact keys:

```json
{
  "id": "ADR-001",
  "timestamp": "2026-11-26T14:20:00Z",
  "title": "采信调露元年（679）碎叶筑城置镇说并界定史料推论边界",
  "status": "accepted",
  "domain": "humanities_text",
  "node_ids": ["N-CLM-01"],
  "context": "传世史籍对安西四镇中碎叶置镇年代存在贞观、调露、长寿三说歧异。",
  "decision": "锁定碎叶城由王方翼于调露元年（679）筑立并正式列置安西四镇。",
  "alternatives_folded": ["N-H1: 贞观二十二年（648）初置四镇即含碎叶说"],
  "anchor_refs": ["ANC-001", "ANC-002"],
  "consequences": "下游军政地理考辨以679年为碎叶入列四镇之确切上限。",
  "interpretation_bound": "一手正史与出土文书互证仅锁定调露元年（679）筑城列镇及开元七年（719）十姓可汗移驻史实；670—678年间碎叶川是否设有临时唐军守捉属推论假说，不得作为定论引用。"
}
```

- `status`: `"proposed"` \| `"accepted"` \| `"superseded"` \| `"rejected"`.
- `domain`: `"compute_sim"` \| `"eng_system"` \| `"humanities_text"` \| `"lit_scoping"` \| `"hybrid"`.
- `node_ids`: `str[]` (each must resolve in `atlas.json["nodes"]`).
- `anchor_refs`: `str[]` (each must resolve in `atlas.json["anchors"]`).
- `alternatives_folded`: `str[]` (IDs or concise labels of folded alternative branches).
- `interpretation_bound`: `str | null` (**REQUIRED non-empty** on any `"accepted"` ADR backing a `"locked"` node under `RM-LOCK-002`, and **`>= 15` stripped characters** when backing a single-primary-anchor humanities claim under `RM-HUM-002`).

### 4.2 `ledger.tsv` (UTF-8 Tab-Separated Values)

Line 1 MUST be the exact 9-column tab-separated header:

```tsv
ledger_id	timestamp	node_id	phase	action	input_or_edition	outcome_or_metric	decision_impact	anchor_id
```

Column rules:
1. `ledger_id`: Unique row ID (e.g., `L-001`).
2. `timestamp`: ISO-8601 timestamp.
3. `node_id`: Must resolve to `atlas.json["nodes"][].id` (`RM-GRAPH-001`).
4. `phase`: Workflow step (`init`, `explore`, `experiment`, `collation`, `ablation`, `fold`, `lock`, `audit`).
5. `action`: Concrete operation executed.
6. `input_or_edition`: Exact config/seed/dataset (`compute_sim`/`eng_system`) OR exact classical edition/juan/folio (`humanities_text`) OR query/corpus (`lit_scoping`).
7. `outcome_or_metric`: Measured values, error trace, or textual finding (escape tabs/newlines as spaces).
8. `decision_impact`: How this step affected node status/confidence.
9. `anchor_id`: Linked `anchors[].id`, or `""` / `"-"` if no standalone anchor was minted.

---

## 5. HTML Injection Contract (`window.ATLAS_DATA`)

`assets/atlas-template.html` contains the exact marker pair:

```javascript
window.ATLAS_DATA = /*__ATLAS_DATA_START__*/ { ... } /*__ATLAS_DATA_END__*/;
```

When `python scripts/validate_atlas.py <dir> --render <out.html>` runs:
1. It executes full validation first (exiting non-zero on any `"blocker"` finding unless `--force` is passed).
2. It compiles `ATLAS_DATA` containing **all top-level keys of `atlas.json`** (`schema_version`, `project`, `sync_digest`, `territories`, `nodes`, `edges`, `anchors`, `audit_findings`) **PLUS**:
   - `"adrs"`: Parsed array of ADR objects from `adr.jsonl`.
   - `"ledger"`: Parsed array of row dicts from `ledger.tsv` (keyed by the 9 header names).
   - `"validation"`: `{ "passed": bool, "error_count": int, "warning_count": int, "checked_at": str, "findings": [...] }`.
3. It serializes JSON with UTF-8 preservation (`ensure_ascii=False`) and escapes closing script tags (`</script` -> `<\/script`, case-insensitive) before splicing strictly between `/*__ATLAS_DATA_START__*/` and `/*__ATLAS_DATA_END__*/`.

---

## 6. Validation Rulebook (`RM-*`)

`scripts/validate_atlas.py` enforces all 10 canonical rule codes across `.research-map/` workspaces, `atlas.json`, and `STATE.md`:

| Rule Code | Name | Default Severity | Exact Invariant Checked |
| :--- | :--- | :---: | :--- |
| `RM-SCHEMA-001` | Structural & Enum Validity | `blocker` | Required files/sections exist; UTF-8 JSON/JSONL/TSV/Frontmatter parse cleanly; `schema_version == "1.0"`; required fields, types, `confidence in [0,1]`, and all enums (`domain`, `kind`, `status`, `relation`, `source_tier`, `severity`) are valid. |
| `RM-COLD-001` | 2-Minute Cold-Start Completeness | `blocker` | `project.north_star`, `project.cold_start_summary` (in JSON mode), and `sync_digest.l0_pulse` (`## L0 Pulse` in `STATE.md`) MUST all be non-empty strings. |
| `RM-SYNC-001` | L1 Delta Cap (`<= 3`) & Sync Refs | `blocker` | `len(sync_digest.l1_deltas) <= 3` (**hard error if `> 3`**); every delta has non-empty `summary`, valid `node_id` in `nodes[]`, and valid `anchor_id` (when non-empty) in `anchors[]`. |
| `RM-LOCK-001` | 无锚点不锁定 (Verified Anchor Gate) | `blocker` | Every node with `status == "locked"` MUST have `len(anchor_refs) >= 1`, and **every** referenced anchor must exist in `anchors[]` with `verified == true`, non-empty `locator`, and non-empty `quote_or_metric`. |
| `RM-LOCK-002` | 锁定必过门控 (Accepted ADR & Bound Gate) | `blocker` | Every node with `status == "locked"` MUST have non-null `lock_meta` (`locked_at`, `adr_id`, non-empty `gate_passed`), where `adr_id` resolves to an `"accepted"` ADR in `adr.jsonl` whose `node_ids` contains this node and whose `decision` and `interpretation_bound` are both non-empty. |
| `RM-FOLD-001` | 折叠必留痕—死因与回收 | `blocker` | Every node with `status == "folded"` MUST have non-null `fold_meta` with non-empty `folded_at`, `len(fold_reason.strip()) >= 10`, and non-empty `salvage_value`. |
| `RM-FOLD-002` | 折叠必有证据留痕 | `blocker` | Every node with `status == "folded"` MUST be backed by `>= 1` valid anchor in `anchor_refs` **OR** `>= 1` matching `node_id` row in `ledger.tsv`. |
| `RM-GRAPH-001` | 图谱引用完整性与无环约束 | `blocker` | All collection IDs (`territories`, `nodes`, `anchors`, `adrs`, `ledger`, `audit_findings`) are unique; `territory_id`, `parent_id`, `edges.from`/`to`, `node.anchor_refs`, `node.adr_refs`, `anchor.ledger_id`, `ledger.node_id`/`anchor_id`, `adr.node_ids`/`anchor_refs` resolve cleanly; `parent_id` chain has zero cycles and no self-loops. |
| `RM-HUM-001` | 人文史学一手史料门控 (防二手充一手) | `blocker` | When `project.domain == "humanities_text"` OR `node.kind == "textual_claim"`, any `locked` node MUST have `>= 1` verified anchor with `source_tier == "primary"`. Locking solely on `"secondary"` or `"derived"` sources is strictly blocked. |
| `RM-HUM-002` | 孤证不立与阐释边界门控 | `blocker` / `info` | When a `locked` humanities / `textual_claim` node has **only 1** verified `"primary"` anchor (单一原典孤证): if its accepted ADR lacks a substantive `interpretation_bound` (`len < 15` chars), emit **`blocker`**; if `len >= 15` chars, emit **`info`** reminder (`"单一原典孤证已由阐释边界限定"`). |

---

## 7. Pure-Chat Lightweight Fallback Specification (`STATE.md`)

When operating in a pure-chat environment without `.research-map/` files—or when handing off a `<2k token` snapshot across sessions—`STATE.md` acts as a self-contained, human-readable AND `validate_atlas.py`-verifiable artifact.

### 7.1 Canonical `STATE.md` Template

```markdown
---
schema_version: "1.0"
mode: "state_md"
project_id: "proj-tang-suiye"
domain: "humanities_text"
title: "唐代安西四镇中碎叶镇置废年代考辨"
north_star: "碎叶镇于何时正式列置为安西四镇之一，其间与焉耆之替置节点及史料互证边界何在？"
cold_start_summary: "已完成传世两唐书、《资治通鉴》与吐鲁番阿斯塔那出土文书的对读互证：证伪贞观二十二年初置即含碎叶之旧说（已折叠留痕），锁定调露元年（679）王方翼筑城列镇定论，当前正推进长寿元年（692）至开元七年（719）焉耆替碎叶之断限细考。"
sync_seq: 3
updated_at: "2026-11-27T16:30:00Z"
---

## L0 Pulse
调露元年（679）碎叶筑城入列四镇已获正史与吐鲁番文书双重一手互证锁定；正考辨开元七年（719）十姓可汗移驻碎叶后焉耆替入四镇之确切诏令月份。

## L1 Deltas (Max 3)
- [DELTA:lock] [NODE:N-CLM-01] 凭《新唐书·地理志》与阿斯塔那509号墓文书互证锁定调露元年（679）碎叶置镇 [ANCHOR:ANC-001]
- [DELTA:fold] [NODE:N-H1] 折叠“贞观二十二年（648）初置安西四镇即含碎叶”假说，回收早期四镇名目演变线索 [ANCHOR:ANC-003]
- [DELTA:advance] [NODE:N-ACT-02] 启动开元七年（719）《册府元龟》卷999与《通鉴》卷212关于焉耆替碎叶条目的异文比勘 [ANCHOR:ANC-004]

## Territories & Frontier Nodes
### [T-01] 碎叶始置年代考辨 — 碎叶何时首次成为唐安西四镇之建制军镇？
- [NODE:N-Q1] [STATUS:active] [KIND:question] **碎叶初入安西四镇之建制年代与军政背景** (conf: 0.90) — 统摄贞观说、调露说与吐蕃争夺期建制演变 [ANCHOR:ANC-001] [ADR:ADR-001]

### [T-02] 焉耆替置与碎叶罢镇断限 — 开元初年碎叶何时移交突骑施并由焉耆正式替入四镇？
- [NODE:N-ACT-02] [STATUS:active] [KIND:textual_claim] **开元七年（719）十姓可汗移驻碎叶与焉耆替置四镇系年考** (conf: 0.72) — 待核《册府元龟》原刻影印本卷次异文 [ANCHOR:ANC-004] [ADR:-]

## Folded Dead-Ends (Archive)
- [NODE:N-H1] [STATUS:folded] [TERRITORY:T-01] **贞观二十二年（648）平龟兹后初置四镇即含碎叶说** | FoldReason: 《通鉴》贞观二十二年条系后世追叙统称，与《旧唐书·王方翼传》永隆/调露筑碎叶城之本证直接抵牾 | Salvage: 揭示唐代史臣常以晚出“四镇”习称逆推贞观政区，为后续排查统称型史料提供校勘通例 [ANCHOR:ANC-003] [LEDGER:L-002]

## Locked Claims & ADRs
- [NODE:N-CLM-01] [STATUS:locked] [TERRITORY:T-01] [KIND:textual_claim] **调露元年（679）王方翼筑碎叶城，碎叶正式列为安西四镇之一** — 两唐书本传、地理志与吐鲁番出土文书纪年互证闭合 [ANCHOR:ANC-001(primary,verified),ANC-002(primary,verified)] [ADR:ADR-001(accepted)]
  - Bound: 一手正史与出土文书互证仅锁定调露元年（679）筑城列镇史实；咸亨元年至仪凤三年（670—678）碎叶川有无唐军临时戍守属推论假说，不纳入锁定定论。

## Recent Ledger Tail
| ledger_id | timestamp | node_id | phase | action | input_or_edition | outcome_or_metric | decision_impact | anchor_id |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| L-001 | 2026-11-25T10:00:00Z | N-CLM-01 | collation | 比勘碎叶筑城本证 | 《新唐书》卷43下《地理志七下》中华书局1975年点校本页1153 | 明确记载调露元年王方翼筑碎叶城，四镇始含碎叶 | 提供核心传世一手本证 | ANC-001 |
| L-002 | 2026-11-25T15:30:00Z | N-H1 | fold | 核验贞观二十二年四镇名目 | 《资治通鉴》卷199中华书局1956年标点本页6267及胡三省注 | 证实系后世追叙统称，无贞观置碎叶镇之实证 | 折叠N-H1并提炼追叙统称校勘通例 | ANC-003 |
```

### 7.2 Machine-Parsable Grammar Rules for `STATE.md`

When `validate_atlas.py` receives a `STATE.md` file (detected by `.md` suffix or `mode: "state_md"` frontmatter):
1. **YAML Frontmatter (`RM-SCHEMA-001`, `RM-COLD-001`)**:
   - Must start with `---` and contain `schema_version: "1.0"`, `mode: "state_md"`, valid `domain` enum, non-empty `title`, non-empty `north_star`, and non-empty `updated_at`.
2. **Required Sections (`RM-SCHEMA-001`)**:
   - `## L0 Pulse` (non-empty prose -> `RM-COLD-001`)
   - `## L1 Deltas` (prefix match `## L1 Deltas`; counts all top-level bullet items `- ` / `* ` / `1. ` -> `<= 3` enforced by `RM-SYNC-001`; if placeholder `_None_` / `（暂无）` is the sole line, count is `0`)
   - `## Territories & Frontier Nodes`
   - `## Folded Dead-Ends`
   - `## Locked Claims & ADRs`
   - `## Recent Ledger Tail`
3. **Locked Node Inline Tags (`RM-LOCK-001`, `RM-LOCK-002`, `RM-HUM-001`, `RM-HUM-002`)**:
   - Any node bullet with `[STATUS:locked]` (or placed under `## Locked Claims & ADRs`) MUST carry:
     - Non-empty `[ANCHOR:<id>(...)]` (neither `-` nor `none`, and none marked `unverified` / `verified=false` -> `RM-LOCK-001`).
     - Non-empty `[ADR:<id>(accepted)]` (or `[ADR:<id>]` not marked `proposed`/`rejected`/`superseded` -> `RM-LOCK-002`) AND an indented `- Bound: <text>` line (non-empty -> `RM-LOCK-002`).
     - When `domain == "humanities_text"` or `[KIND:textual_claim]`: at least one anchor in `[ANCHOR:...]` must carry `(primary...)` (`RM-HUM-001`); if exactly 1 primary anchor is present, `Bound:` must be `>= 15` chars (`RM-HUM-002`).
4. **Folded Node Inline Tags (`RM-FOLD-001`, `RM-FOLD-002`)**:
   - Any node bullet with `[STATUS:folded]` (or placed under `## Folded Dead-Ends`) MUST carry `FoldReason: <>=10 chars>`, `Salvage: <non-empty>`, and at least one non-empty `[ANCHOR:<id>]` or `[LEDGER:<id>]` (neither `-` nor `none`).
