"""Attach the portable overview, camera and issue editor to the Atlas template."""

import json
import os
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "interactive"
STATUSES = {"待讨论", "待验证", "处理中", "待复核", "已解决", "已搁置"}


def read_issues(path: Path, atlas: dict) -> dict:
    """Load the optional sidecar. Parent links resolve against the actual research graph."""
    data = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {
        "version": 1, "nodes": {}, "issues": []
    }
    if (not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1
            or not isinstance(data.get("nodes"), dict) or not isinstance(data.get("issues"), list)):
        raise ValueError("issues.json must have version 1, a nodes object and an issues array")

    def text(value):
        return isinstance(value, str) and bool(value.strip())

    if not all(text(key) and text(title) for key, title in data["nodes"].items()):
        raise ValueError("issues.json nodes must map node IDs to nonempty titles")
    nodes = {n["id"]: n["title"] for n in atlas.get("nodes", [])
             if isinstance(n, dict) and text(n.get("id")) and text(n.get("title"))}
    seen = set()
    for i, issue in enumerate(data["issues"], 1):
        if not isinstance(issue, dict) or not all(text(issue.get(field)) for field in
                                                   ("id", "node", "title", "question", "source")):
            raise ValueError(f"issues.json entry {i} requires id, node, title, question and source")
        qid = issue["id"]
        if not re.fullmatch(r"Q-(?:00[1-9]|0[1-9][0-9]|[1-9][0-9]{2,})", qid) or qid in seen:
            raise ValueError(f"issues.json has an invalid or duplicate issue ID: {qid}")
        seen.add(qid)
        if issue["node"] not in nodes:
            raise ValueError(f"{qid} references unknown atlas node {issue['node']}")
        if any(not isinstance(issue.get(field), str) for field in ("next", "source_ref")):
            raise ValueError(f"{qid} requires string fields next and source_ref")
        if not isinstance(issue.get("history"), list) or not issue["history"]:
            raise ValueError(f"{qid} requires at least one history entry")
        for event in issue["history"]:
            if not isinstance(event, dict):
                raise ValueError(f"{qid} history entries must be objects")
            day = event.get("date")
            try:
                if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
                    raise ValueError
            except ValueError as exc:
                raise ValueError(f"{qid} history requires a valid YYYY-MM-DD date") from exc
            status = event.get("status")
            if (not isinstance(status, str) or status not in STATUSES or not text(event.get("note"))
                    or not isinstance(event.get("evidence"), str)
                    or (status == "已解决" and not text(event["evidence"]))):
                raise ValueError(f"{qid} history has an invalid status, note or evidence")
    # The embedded ledger is the editor's optimistic-concurrency baseline.
    # Keep the exact sparse title cache read from disk, including an empty one.
    return data


def project_base_url(workspace: Path, output: Path) -> str:
    project = workspace.parent if workspace.name == ".research-map" else workspace
    try:
        relative = Path(os.path.relpath(project, output.parent)).as_posix()
        return quote(relative, safe="/.") + "/"
    except ValueError:  # Different Windows volumes require a file URL.
        return project.as_uri().rstrip("/") + "/"


def add_interactive_ui(html: str, project_base: str) -> str:
    """Extend the snapshot's renderer while retaining the validated research graph verbatim."""
    # Fail the staged publish if a renderer upgrade removes or duplicates an integration point.
    def replace(old: str, new: str, *, count: int = 1) -> None:
        nonlocal html
        if html.count(old) != count:
            raise ValueError(f"Atlas renderer integration point changed: {old[:80]}")
        html = html.replace(old, new, count)

    def replace_function(signature: str, body: str) -> None:
        # The generated atlas's top-level functions end at two-space indentation.
        matches = re.findall(re.escape("  function " + signature + " {") + r"\n.*?\n  \}", html, re.DOTALL)
        if len(matches) != 1:
            raise ValueError(f"Atlas renderer function changed: {signature}")
        replace(matches[0], f"  function {signature} {{\n    {body}\n  }}")

    def before(marker: str, code: str) -> None:
        replace(marker, code + "\n" + marker)

    def after(marker: str, code: str) -> None:
        replace(marker, marker + "\n" + code)

    def asset(name: str) -> str:
        return (ASSETS / name).read_text(encoding="utf-8")

    before("</nav>", '<button id="issue-list-btn" class="view-tab" type="button">问题台账</button>')
    before('<button id="map-fold-toggle"',
           '<button id="issue-visibility" class="fold-toggle-btn is-showing" type="button" '
           'aria-pressed="true">收起问题旁支</button>')
    after('<h2 class="fd-title">${esc(node.title)}</h2>', """
          <div class="issue-node-actions">
            <button class="node-link-pill" data-issue-list="${esc(node.id)}">关联问题</button>
            <button class="btn-quiet" data-issue-new="${esc(node.id)}">＋ 记录问题</button>
          </div>""")
    before("// Build Territory Hull Bounding Boxes",
           "window.ResearchIssueCanvas.arrange(posMap, visibleNodes);")
    replace("const CARD_W = 248;", "let CARD_W = 248;")
    replace("const CARD_H = 114;", "let CARD_H = 114;")
    before("    const layout = computeLayout(data, visibleNodes);",
           "    const metrics = window.ResearchIssueCanvas.nodeMetrics();\n"
           "    CARD_W = metrics.width;\n    CARD_H = metrics.height;")
    after("if (visibleNodes.length === 0) {",
          "      window.ResearchIssueCanvas.arrange(posMap, visibleNodes);")
    # Include attached questions inside the parent territory's boundary.
    union = """if (issueBounds) {
        minX = Math.min(minX, issueBounds.minX);
        minY = Math.min(minY, issueBounds.minY);
        maxX = Math.max(maxX, issueBounds.maxX);
        maxY = Math.max(maxY, issueBounds.maxY);
      }"""
    before("const tint = TERRITORY_TINTS[ter.color_token]",
           "const issueBounds = window.ResearchIssueCanvas.bounds(ter.id);\n      " + union)
    before("    applyStageTransform();\n  }\n\n  function countNodeAdrs",
           "    window.ResearchIssueCanvas.render();\n    window.ResearchAtlasNav.sync();\n"
           "    if (window.ResearchOverview.isOpen()) window.ResearchOverview.refresh();")
    after("    fitToViewport,", "    renderTerritory,\n    applyStageTransform,\n    getVisibleGraph,")
    after('data-node-id="${esc(n.id)}"', '          tabindex="0" aria-label="${esc(n.title)}，${esc(stMeta.zh)}"')
    before('    stage.querySelectorAll(".edge-group").forEach(el => {',
           '    stage.querySelectorAll(".atlas-issue-card, .issue-connector").forEach(el => {\n'
           '      el.classList.toggle("is-lineage", el.dataset.parentId === nodeId);\n    });')
    replace('onclick="AtlasApp.setTerritoryFilter(\'${esc(t.id)}\')"',
            'data-map-territory="${esc(t.id)}" onclick="AtlasApp.setTerritoryFilter(\'${esc(t.id)}\')"')
    after("      let pen = 0;", "      if (window.ResearchIssueCanvas.intersects(l - 4, t - 4, r + 4, b + 4)) pen += 12000;")
    replace('if (e.target.closest(".node-card") ||',
            'if (window.ResearchOverview.isOpen() || e.target.closest(".atlas-issue-card, .node-card") ||')
    after('vp.addEventListener("wheel", e => {',
          '      if (window.ResearchOverview.isOpen() || e.target.closest(".map-floating-bar")) return;')

    # The whole-project graph and the detailed phase canvas have independent
    # layouts so fitting the project never shrinks the text below reading size.
    replace_function("fitToViewport()", "window.ResearchMapReading.overview();")
    replace_function("zoomBy(delta, clientX, clientY)", "window.ResearchMapReading.zoom(delta, clientX, clientY);")
    replace('title="自适应全图视野 [0]">适配', 'title="查看全图 [0]">全图')
    replace("if (options.fit !== false) {\n      requestAnimationFrame(() => fitToViewport());",
            "if (options.fit !== false) {\n      window.ResearchMapReading.start();")
    replace("requestAnimationFrame(() => fitToViewport());", "window.ResearchMapReading.reflow();")
    replace("      fitToViewport();\n    }\n  }\n\n  function closeFocus",
            "      window.ResearchMapReading.frameNode(nodeId);\n    }\n  }\n\n  function closeFocus")
    replace('if (state.view === "territory") fitToViewport();',
            'if (state.view === "territory") window.ResearchMapReading.reflow();', count=2)
    replace("renderTerritory();\n    fitToViewport();", "renderTerritory();\n    window.ResearchMapReading.reflow();", count=4)

    for entry in ("function openFocus(nodeId) {", "function closeFocus() {", "function loadDataset(raw, options = {}) {"):
        after(entry, "    window.ResearchIssues.leave();")
    after("function loadDataset(raw, options = {}) {\n    window.ResearchIssues.leave();",
          "    window.ResearchIssues.loadDataset(raw);")
    before("    state.view = viewName;", '    if (viewName !== "territory" && window.ResearchIssues.ownsDrawer()) closeFocus();')
    after('focusBtn.classList.toggle("active", state.focusOpen);',
          "    if (state.focusOpen && window.ResearchIssues.ownsDrawer()) return;")
    after('window.addEventListener("keydown", e => {', '      if (document.querySelector("dialog[open]")) return;')
    replace('(e.key === "Enter" && state.selectedNodeId && !state.focusOpen)',
            '(e.key === "Enter" && state.selectedNodeId && !state.focusOpen && !e.target.closest?.("button, a, summary"))')

    style = "\n".join(asset(name) for name in ("canvas.css", "panels.css", "overview.css", "reading.css", "navigation.css"))
    before("</head>", f'<style id="atlas-issue-style">\n{style}\n</style>')
    scripts = "\n".join(f'<script>\n{asset(name)}\n</script>' for name in (
        "canvas.js", "app.js", "overview-labels.js", "overview.js", "reading.js", "atlas.js",
    ))
    base = json.dumps(project_base, ensure_ascii=True).replace("<", r"\u003c")
    setup = ("<script>window.ATLAS_ISSUES = window.ATLAS_DATA.issues_ledger; "
             f"window.ATLAS_PROJECT_BASE = {base};</script>")
    before("</body>", asset("panels.html") + "\n" + setup + "\n" + scripts)
    return html
