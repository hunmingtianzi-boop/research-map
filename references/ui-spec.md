# Research Map UI Specification (`v1.0`) — Cartographic Editorial Warm-Paper

> **Design North Star**: *19th-century scientific expedition folio meets Kinfolk, Stripe Press, and Linear precision.*
> `atlas-template.html` renders `.research-map/` global research state into a calm, high-signal, zero-dependency standalone HTML instrument. It strictly forbids dark neon cyber/hacker themes, noisy SaaS admin dashboards, multi-pie-chart clutter, and raw paragraph dumps on the map canvas.

---

## 1. Visual Language & Design Tokens

### 1.1 Warm Archival Paper Surface Hierarchy

| CSS Variable | Hex | Role | Usage |
| :--- | :--- | :--- | :--- |
| `--paper-bg` | `#F6F3EA` | Primary archival paper ground | Viewport background, map canvas ground |
| `--paper-card` | `#FCFBF7` | Elevated folio sheet / card | Territory node cards, Workbench/Evidence cards, Focus drawer |
| `--paper-well` | `#ECE8DC` | Sunken subtle well | Filter bars, code/locus blocks, inactive segmented tabs |
| `--ink-rule` | `#DDD6C5` | Hairline border (1px) | Card strokes, table dividers, structural frames |
| `--ink-contour` | `#E6E0D0` | Cartographic graticule stroke | Map grid lines, coordinate ticks, subtle contour accents |

### 1.2 Editorial Ink Hierarchy

| CSS Variable | Hex | Contrast on `#FCFBF7` | Usage |
| :--- | :--- | :--- | :--- |
| `--ink-primary` | `#1D1C19` | ~15.8:1 (AAA) | Titles, node headlines, primary decisions, verbatim quotes |
| `--ink-secondary` | `#555047` | ~7.4:1 (AAA) | Summaries, method descriptions, secondary table cells |
| `--ink-muted` | `#847D70` | ~4.0:1 | Coordinates, timestamps, watermarks, folded captions |

### 1.3 Mineral Cartographic Status Pigments

Every research node carries one of five canonical epistemic statuses (`exploring`, `active`, `blocked`, `locked`, `folded`), mapped to natural mineral pigments rather than harsh traffic-light primaries:

| Status Enum | Label (ZH / EN) | Primary Pigment | Soft Tint | Border / Card Treatment |
| :--- | :--- | :--- | :--- | :--- |
| `locked` | 已锁定结论 / Locked | Verdigris Jade `#23634C` | `#E4F0EB` | Solid `#23634C` 1.5px accent left/top bar; crisp seal icon |
| `active` | 活跃推进 / Active | Compass Ochre `#B55422` | `#F8EAE1` | Solid `#B55422` accent bar; warm focal ring when active |
| `exploring` | 探索假说 / Exploring | Slate Cobalt `#35597E` | `#E7EFF6` | Crisp hairline `#BFD0E0`; open compass indicator |
| `blocked` | 门控受阻 / Blocked | Cinnabar `#9E3535` | `#F6E5E5` | Solid `#9E3535` warning border; explicit blocker badge |
| `folded` | 已折叠死胡同 / Folded | Warm Ash `#787266` | `#EBE7DD` | Dashed `1.5px dashed #B5AEA0`, `0.78` opacity, salvage tag |

### 1.4 Typography System (Zero External Font Dependency)

All font stacks degrade cleanly across Windows, macOS, and Linux offline environments:

- **Editorial Serif (`--font-serif`)**: `"Source Han Serif SC", "Noto Serif SC", "STSong", "Songti SC", "SimSun", Georgia, "Times New Roman", serif`
  - Used for: Project title, Territory headers, Focus drawer node title, ADR & Auditor section headings.
- **Crisp Sans (`--font-sans`)**: `"Inter", -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Segoe UI", sans-serif`
  - Used for: Node titles on compact cards, UI controls, tables, summaries, remediation steps.
- **Tabular Monospace (`--font-mono`)**: `"JetBrains Mono", "Cascadia Mono", "SFMono-Regular", Consolas, "Liberation Mono", monospace` (`font-variant-numeric: tabular-nums`)
  - Used for: Node/ADR/Anchor/Ledger IDs, edition/page loci, metrics, confidence percentages, graticule coordinates, rule codes (`RM-*`).

---

## 2. Strict Information Density Caps

To prevent cognitive overload during multi-week research sessions, `atlas-template.html` enforces hard layout caps:

1. **Top Navigation Bar (Single 58px Header)**:
   - **Left**: Cartographic Folio Emblem + Project Title (1 line truncated) + Domain Paradigm Badge (`计算仿真` / `系统设计` / `文史考据` / `综述立项` / `交叉融合`).
   - **Center-Left**: **L0 North Star Pulse** clamped to 1 single line (`max-width: 340px`, tooltip with full pulse & North Star question).
   - **Center-Right**: Primary View Switcher (`Territory [1]`, `Workbench [2]`, `Auditor [3]`, `Evidence [4]`) with live Auditor count pill.
   - **Right**: Mode/Dataset control (in standalone template showcase mode: compact **4-Paradigm Showcase Switcher**; in `--render` injected mode: locked **Project Live Badge** + `导入 JSON` trigger), `Focus [F]` toggle, and `⌘K` Command Palette button.
2. **Territory Node Card Cap (AT MOST 4 Elements)**:
   - **Element 1 (Header row)**: Monospace `node.id` + `kind` micro-label + mineral status pill/dot.
   - **Element 2 (Headline)**: `node.title` strictly clamped to **2 lines** (`-webkit-line-clamp: 2`).
   - **Element 3 (Compact Locus / Metric / Confidence Strip)**: 1-line compact tag showing confidence (`85%`) and primary facet cue or folded salvage tag.
   - **Element 4 (Tiny Evidence Footer)**: Micro count badges (`⚓ N 锚点`, `§ N ADR`, or `[已折叠 N 支 · 留痕可查]` toggle chip on parents of folded subtrees).
   - **FORBIDDEN on Map Canvas**: Raw multi-sentence `summary` paragraphs, full `facets` tables, verbatim quotes, or raw TSV logs. All L2/L3 detail belongs exclusively in `Focus`, `Workbench`, and `Evidence`.
3. **L1 Incremental Delta Cap (`RM-SYNC-001`)**:
   - `Workbench` displays a 3-slot editorial grid (`Slot 1/3`, `Slot 2/3`, `Slot 3/3`) visually reinforcing `len(sync_digest.l1_deltas) <= 3`. If a dataset violates this (>3), excess items are flagged in Cinnabar red and surfaced in `Auditor`.

---

## 3. Six-View Architecture & Interaction Contracts

### View 1: `Territory` (`[1]` — 可缩放科研版图)

The interactive renderer embeds the assets from [`assets/interactive/`](../assets/interactive/). Use the bundled renderer for delivery so the overview, camera, graph and issue drawer operate on the same data.

- The opening map packs territories into responsive columns. If a territory, research node or issue has a long title, supply an optional `short_title` on that record for the overview. Make it specific enough to distinguish neighboring entries. Keep the complete `title` for the tooltip and drawer. On narrow screens, allow the overview to extend vertically.
- Raising magnification blends the overview into full cards around the pointer or pinch midpoint. Retain explicit research edges, missing structural parent links and issue branches throughout the gesture. A territory heading moves the camera. Only explicit filters or folding change which nodes belong to the graph.
- In detail, territories follow project order from left to right. Reserve room beside a research node for its questions and route obstructed arrows through card gutters. Panning moves cards and connectors in the same coordinate system. An edge may extend beyond the viewport while the reader follows it.
- Drag from a card or a blank area. A click opens the record. A horizontal trackpad gesture or Shift + wheel pans. Vertical wheel, pinch and the zoom controls change magnification. Single-finger drag pans on touchscreens. The full-map control and `0` restore the overview. Honor the platform’s reduced-motion preference.
- To check an adapted theme or template, choose an actual cross-territory edge. Zoom into one endpoint, drag to the other, then drag back on a desktop and a narrow touch viewport. Both endpoints, their questions and the arrow must still belong to the visible graph. Check that a tap opens the correct full record after panning.

For changes to the renderer, the optional [camera and graph regression](../tests/interactive-map.cjs) and [issue saving regression](../tests/issue-save.cjs) run with `node --test tests/interactive-map.cjs tests/issue-save.cjs` from the skill folder. They use Playwright with Chromium. Set `PYTHON` and `CHROME_BIN` to select local executables. Rendering and reading a map require no browser automation packages.

- **Cartographic Frame & Pan/Zoom**:
  - Subtle `48px` paper graticule + major `240px` coordinate lines with faint latitude/longitude-style index ticks along the viewport border.
  - The control bar reports magnification against the opening map. The base template retains its original scale when rendered on its own.
- **Organic Territory Regions**:
  - Each item in `territories[]` (ordered by `order`) renders a soft rounded folio region (`rx: 20px`) tinted subtly by `color_token`, crowned with an editorial serif header (`T1 · 版图标题`) and italic/secondary research `question` subtitle.
- **Base template auto-layout (`position === null` before interactive card placement)**:
  - Hand-authored `atlas.json` files and `validate_atlas.py --init` workspaces often omit `x, y` coordinates (`position: null`).
  - When any node lacks `position`, the deterministic layout engine groups nodes by `territory_id` (sorted by `territory.order`), computes DAG/tree depth via `parent_id` and directed `edges`, orders siblings to minimize edge crossings (keeping `folded` branches neatly tucked below active/locked siblings), and assigns generous non-overlapping `{ x, y }` coordinates (`CARD_W = 248`, `CARD_H = 114`, `COL_GAP = 128`, `ROW_GAP = 50`, `TERRITORY_GAP = 94`).
  - Edge annotation pills evaluate parametric cubic Bézier curve candidates `B(t)` and de-collide against node card bounding boxes, territory header strips, and sibling edge labels so pills never overlap cards.
  - Even when partial or custom `position` values are supplied, a lightweight bounding-box collision pass resolves overlaps before computing Territory hull bounds.
- **Semantic Cubic Bézier Connectors**:
  - Horizontal/vertical curvature adapts smoothly to relative node positions (`C c1x,c1y c2x,c2y tx,ty`), styled by `edge.relation`:
    - `supports`: Solid Verdigris Jade (`#23634C`, `2px`), filled arrowhead.
    - `refutes`: Dashed Cinnabar (`#9E3535`, `2px`, `dasharray: 6 4`), open/barbed marker.
    - `tests` / `derives`: Warm Ink (`#6E675B`, `1.6px`).
    - `supersedes`: Dotted Ochre (`#B55422`, `dasharray: 3 4`).
    - `depends_on`: Slate Cobalt (`#35597E`, `dasharray: 5 3`).
  - Structural `parent_id` links without an explicit `edges[]` entry automatically render a quiet structural lineage curve so pure tree datasets never appear disconnected.
  - **Lineage Highlighting**: Hovering or selecting a node highlights its complete upstream ancestors and downstream descendants while softly dimming unrelated branches.
- **Dead-End Folding UX (`折叠死胡同`)**:
  - Toolbar & quiet floating legend include a global **`显示折叠死胡同 / 收起折叠死胡同 [H]`** toggle, and parent nodes with folded children render an interactive **`[已折叠 N 支 · 留痕可查]`** pill.
  - When collapsed, folded leaf subtrees hide cleanly from the canvas so active frontiers stay uncluttered, while preserving the parent badge count.
  - When expanded (default ON when showcasing dead-end traceability, toggleable per parent or globally), folded nodes appear as dashed Warm Ash ghost cards displaying their salvage badge; clicking opens full `fold_reason` and `salvage_value` in `Focus`.
- **Quiet Filter Legend Pill**:
  - Floating top-left pill bar filters nodes by `status` (`全部`, `已锁定`, `活跃`, `探索`, `受阻`, `已折叠`) and `territory_id`.

### View 2: `Focus` (`[F]` / Click Node / `Enter` — 焦点决策抽屉)

- Slide-over right folio drawer (`width: 480px`, `Esc` or close button to dismiss; never destroys canvas pan/zoom state).
- Sections rendered in strict progressive order:
  1. **Header**: Monospace `node.id` + `kind` badge + mineral `status` pill + Confidence meter (`0–100%`) + Territory breadcrumb.
  2. **Editorial Title & Summary**: Serif `node.title`, full `node.summary`, and highlighted `next_action` callout strip.
  3. **Dead-End Fold Banner (if `status === "folded"` or `fold_meta` present)**: Distinct archival ash box displaying `folded_at`, **死因诊断 (`fold_reason`)**, and **可回收资产 (`salvage_value`)**.
  4. **Domain-Adaptive 4-Facet Card (`facets`)**: Dynamic labels tailored to `project.domain` (and `node.kind === "textual_claim"`):

     | Facet Key | `compute_sim` (计算仿真) | `eng_system` (系统设计) | `humanities_text` (文史考据) | `lit_scoping` (综述立项) | `hybrid` (交叉融合) |
     | :--- | :--- | :--- | :--- | :--- | :--- |
     | `object` | 实验对象与算子规模 | 目标子系统与负载边界 | 考辨命题与史料范围 | 综述子域与核心问题 | 研究对象与边界 |
     | `method` | 数值方法与消融设计 | 架构机制与对比方案 | 版本比勘与互证路径 | 检索策略与雪球覆盖 | 研究方法与路径 |
     | `anchor_spec` | 复现实验与指标锚点 | 基准压测与提交产物 | 原典卷叶版本与旁证 | 高可信DOI与最强基线 | 证据锚点规格 |
     | `gate_rule` | 统计显著性与收敛门控 | SLA/故障注入验收门控 | 孤证门控与阐释边界 | 覆盖度与立项止损门控 | 锁定与折叠门控 |

  5. **Epistemic Gate Checklist**: Live pass/fail checks for `无锚点不锁定 (RM-LOCK-001)`, `ADR 门控与阐释边界 (RM-LOCK-002)`, `人文原典一二手门控 (RM-HUM-001/002)`, or `折叠留痕门控 (RM-FOLD-001/002)`.
  6. **Linked ADRs (`adr_refs` / `node_ids`)**: Full decision cards with `status` badge, `decision`, `alternatives_folded`, and a prominent **阐释边界 (`interpretation_bound`)** callout block.
  7. **Linked Evidence Anchors (`anchor_refs`)**: Verbatim cards displaying `source_tier` badge (`一手原典` / `二手文献` / `实测/衍生数据`), `verified` seal, monospace `locator`, and verbatim `quote_or_metric`.
  8. **Node Trajectory (`ledger`)**: Chronological rows matching `node.id`.
  9. **One-Click Agent Dispatch Actions**: Copy ready-to-paste prompts for Antigravity (`复制 Sync 推进指令`, `复制 Lock 锁定门控指令`, `复制 Fold 折叠留痕指令`).

### View 3: `Workbench` (`[2]` — 轨迹工作台)

- **Top Editorial Digest (2-Column Asymmetric Folio)**:
  - **Left — 2-Minute Cold-Start Brief**: Displays `project.north_star`, `project.cold_start_summary`, `updated_at`, node status distribution bar, and 1-click `复制 STATE.md 快照`.
  - **Right — Sync Digest (`Seq #N`)**: Highlighted **L0 Pulse** banner + **3-Slot L1 Incremental Deltas Grid** (`advance`, `lock`, `fold`, `pivot`, `blocker`). Empty slots render quiet dashed placeholders (`Slot 3/3 · 空闲配额 — 严守 L1 ≤ 3 降噪上限`) so the 3-item cap is unmistakably legible.
- **Chronological `ledger.tsv` Trajectory Table**:
  - Filterable by `phase`, `node_id`, and keyword search (`action`, `input_or_edition`, `outcome_or_metric`, `decision_impact`).
  - Clicking any `node_id` or `anchor_id` opens the target node directly in the `Focus` drawer.

### View 4: `Auditor` (`[3]` — 独立体检视图)

- **Dual-Source Validation Engine**:
  - Executes live client-side validation rules in JavaScript AND merges/deduplicates findings from `ATLAS_DATA.validation.findings` and `ATLAS_DATA.audit_findings`:
    - `RM-SCHEMA-001`: Required top-level `v1.0` structure, valid `domain` and node `status` enums.
    - `RM-COLD-001`: Non-empty `project.north_star`, `project.cold_start_summary`, and `sync_digest.l0_pulse`.
    - `RM-SYNC-001`: `sync_digest.l1_deltas.length <= 3` and valid `node_id` references.
    - `RM-LOCK-001`: Every `locked` node has `>= 1` resolved anchor in `anchors[]` with `verified === true` and non-empty `locator` + `quote_or_metric`.
    - `RM-LOCK-002`: Every `locked` node has `lock_meta.adr_id` pointing to an `accepted` ADR covering the node, with non-empty `decision` and `interpretation_bound`.
    - `RM-FOLD-001`: Every `folded` node has `fold_meta` with `fold_reason.trim().length >= 10` and non-empty `salvage_value`.
    - `RM-FOLD-002`: Every `folded` node has `>= 1` valid `anchor_refs` OR `>= 1` `ledger` row for `node.id`.
    - `RM-GRAPH-001`: Unique IDs; valid `territory_id`, `parent_id`, `edges.from`/`to`, `adr.node_ids`, `adr.anchor_refs`; cycle-free `parent_id` chain.
    - `RM-HUM-001`: When `project.domain === "humanities_text"` or `node.kind === "textual_claim"`, a `locked` node MUST include `>= 1` `source_tier === "primary"` verified anchor (blocks locking historical facts solely on `secondary` literature).
    - `RM-HUM-002`: Single-primary-source (`孤证`) check on humanities/textual `locked` claims — blocker if ADR `interpretation_bound` `< 15` chars; informational governance reminder when properly bounded.
- **Scorecard & Actionable Remediation**:
  - Top health banner (`PASS · 门控全绿` in Verdigris Jade or `BLOCKED · 发现阻断项` in Cinnabar) + rule matrix checklist + severity filter (`全部` / `Blocker` / `Warning` / `Info`).
  - Clicking any finding card opens the offending `node_id` in `Focus` or copies a targeted Agent remediation prompt.

### View 5: `Evidence` (`[4]` — 证据与锚点矩阵)

- **Archival Sub-Tabs / Split Matrix**:
  - **Evidence Anchors Ledger**: Filter by `source_tier` (`全部`, `primary 一手原典/实测`, `secondary 二手文献`, `derived 衍生计算`), `verified` (`已核验` / `待核验`), `kind`, and full-text query. Cards showcase monospace `id`, `locator`, verbatim `quote_or_metric` in a warm sunken well, and clickable node back-links.
  - **Architecture / Research Decision Records (`ADRs`)**: Filter by `status` (`accepted`, `proposed`, `superseded`, `rejected`). Displays full `context`, `decision`, `alternatives_folded` chips, `consequences`, and highlighted `interpretation_bound`.

### View 6: `⌘K` / `Ctrl+K` (全局指令与派发窗)

- Modal palette centered over a soft warm backdrop (`rgba(29, 28, 25, 0.24)`), triggered via `⌘K`, `Ctrl+K`, `/` (when outside inputs), or top-bar button.
- Full keyboard navigation: `↑` / `↓` to move selection, `Enter` to execute, `Esc` to dismiss.
- **Action & Search Groups**:
  1. **One-Click Workflows**:
     - Copy L0 + L1 Sync Report Markdown (`≤ 3` deltas)
     - Copy Canonical `STATE.md` 2-Minute Cold-Start Snapshot
     - Copy Agent Epistemic Audit Prompt
     - Toggle Dead-End Folded Branches (`显示/收起折叠死胡同`)
     - Export Current `ATLAS_DATA` (`atlas.compiled.json`)
     - Import Local `atlas.json` / Compiled JSON File (also supports drag-and-drop onto window)
  2. **Switch Views & Showcase Paradigms** (`Territory`, `Workbench`, `Auditor`, `Evidence`, plus 4 paradigm showcases when in template demo mode).
  3. **Instant Entity Jump**: Live fuzzy/substring search across all `nodes`, `adrs`, and `anchors` (selecting jumps straight to the entity and opens `Focus`).

---

## 4. `ATLAS_DATA` (`v1.0`) HTML Injection Contract

`scripts/validate_atlas.py <dir> --render <out.html>` injects the compiled workspace payload into `assets/atlas-template.html` by replacing the exact marker span:

```js
window.ATLAS_DATA = /*__ATLAS_DATA_START__*/ { ... } /*__ATLAS_DATA_END__*/;
```

### 4.1 Serializer & Runtime Safety Rules

1. **Exact Marker Preservation**: `assets/atlas-template.html` MUST contain `/*__ATLAS_DATA_START__*/` and `/*__ATLAS_DATA_END__*/` exactly once inside its inline `<script>` data block (never inside comments or string literals elsewhere in the file, so regex/slice replacement in `validate_atlas.py --render` is 100% deterministic).
2. **Script-Tag Escaping**: JSON injected between the markers escapes `</script>` as `<\/script>`.
3. **Standalone Showcase vs Injected Project Detection**:
   - In un-injected `assets/atlas-template.html`, `window.ATLAS_DATA` holds a complete, 100% schema-valid `v1.0` flagship showcase (`project.id: "atlas-template-showcase-humanities"`), accompanied by three additional built-in `v1.0` paradigm datasets (`compute_sim`, `eng_system`, `lit_scoping`) selectable via the top-bar **Paradigm Showcase Switcher**.
   - When `validate_atlas.py --render` injects a project dataset (where `project.id` does not carry the `"atlas-template-showcase-"` prefix), the UI automatically locks onto `window.ATLAS_DATA` in **Project Live Mode**, hiding demo showcase tabs while retaining local JSON import/export.
4. **Programmatic Inspection Hooks**:
   - `window.AtlasApp` exposes read/control helpers (`switchView(view)`, `openFocus(nodeId)`, `closeFocus()`, `toggleFolded(force)`, `openCmdK()`, `closeCmdK()`, `switchShowcase(key)`, `runAudit()`, `generateStateMd()`) for deterministic headless browser verification.
