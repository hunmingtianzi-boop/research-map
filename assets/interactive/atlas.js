/* Navigation shared by the main canvas, question cards and bookmarked links. */
(() => {
  "use strict";
  const canvas = window.ResearchIssueCanvas;
  const issues = window.ResearchIssues;
  const toggle = document.getElementById("issue-visibility");
  const viewport = document.getElementById("map-viewport");
  const stage = document.getElementById("map-stage");
  const reading = window.ResearchMapReading;
  const controls = ".map-floating-bar,.map-zoom-bar,.nc-fold-chip,#focus-drawer";
  // The embedded Atlas reduces every wheel event to one fixed step. Both map
  // layers need the original trackpad deltas and pointer position instead.
  viewport.addEventListener("wheel", event => {
    event.stopImmediatePropagation();
    if (event.target.closest(controls)) return;
    if (!event.ctrlKey && (event.shiftKey || Math.abs(event.deltaX) > Math.abs(event.deltaY))) {
      const horizontal = event.shiftKey && Math.abs(event.deltaY) > Math.abs(event.deltaX) ? event.deltaY : event.deltaX;
      const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? viewport.clientWidth : 1;
      event.preventDefault();
      reading.stopZoom();
      reading.panBy(-horizontal * unit, 0);
      return;
    }
    reading.wheel(event);
  }, {capture:true, passive:false});

  // A drag can start on a label or card and continue across the viewport.
  // Native click handlers still receive a click whenever the mouse stays put.
  let drag = null, suppressClick = false;
  viewport.addEventListener("mousedown", event => {
    suppressClick = false;
    if (event.button !== 0 || event.target.closest(controls)) return;
    if (document.getElementById("atlas-free-layout") && event.target.closest("#nodes-layer .node-card,.th-head")) return;
    const overview = document.getElementById("map-overview");
    if (event.target === overview) {
      const bounds = overview.getBoundingClientRect();
      if (event.clientX >= bounds.left + overview.clientWidth || event.clientY >= bounds.top + overview.clientHeight) return;
    }
    event.stopImmediatePropagation();
    reading.stopZoom();
    drag = {x:event.clientX, y:event.clientY, active:false};
  }, true);
  window.addEventListener("mousemove", event => {
    if (!drag) return;
    const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
    if (!drag.active) {
      if (Math.hypot(dx, dy) < 4) return;
      drag.active = true;
      viewport.classList.add("is-panning");
    }
    reading.panBy(dx, dy);
    drag.x = event.clientX;
    drag.y = event.clientY;
  });
  function endPan() {
    if (!drag) return;
    suppressClick = drag.active;
    drag = null;
    viewport.classList.remove("is-panning");
  }
  window.addEventListener("mouseup", endPan);
  window.addEventListener("blur", endPan);
  viewport.addEventListener("click", event => {
    if (!suppressClick || event.detail === 0) return;
    suppressClick = false;
    event.preventDefault();
    event.stopImmediatePropagation();
  }, true);

  // Native Atlas writes the detail canvas's local scale after every pan.
  // Display one magnification across both layouts, with the full map at 100%.
  const zoomReadout = document.getElementById("zoom-readout");
  function syncZoomReadout() {
    const state = AtlasApp.getState();
    if (!state.data) return;
    const percent = window.ResearchOverview.isOpen() ? window.ResearchOverview.zoomPercent() :
      window.ResearchMapReading.detailZoomPercent(state.scale);
    const value = percent + "%";
    if (zoomReadout.textContent !== value) zoomReadout.textContent = value;
  }
  new MutationObserver(syncZoomReadout).observe(zoomReadout, {childList:true});

  function highlightQuestion(card) {
    AtlasApp.highlightLineage(card.dataset.parentId);
    for (const el of stage.querySelectorAll("[data-issue-id]")) {
      el.classList.toggle("is-lineage", el.dataset.issueId === card.dataset.issueId);
    }
  }
  stage.addEventListener("pointerover", event => {
    const card = event.target.closest(".atlas-issue-card");
    if (card && !card.contains(event.relatedTarget)) highlightQuestion(card);
  });
  stage.addEventListener("pointerout", event => {
    const card = event.target.closest(".atlas-issue-card");
    if (card && !card.contains(event.relatedTarget)) AtlasApp.clearLineage();
  });
  stage.addEventListener("focusin", event => {
    const question = event.target.closest(".atlas-issue-card");
    const node = event.target.closest(".node-card");
    if (question) highlightQuestion(question);
    else if (node) AtlasApp.highlightLineage(node.dataset.nodeId);
  });
  stage.addEventListener("focusout", () => AtlasApp.clearLineage());
  stage.addEventListener("keydown", event => {
    if (event.target.matches(".node-card") && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault();
      event.stopPropagation();
      AtlasApp.openFocus(event.target.dataset.nodeId);
    }
  });
  const toolbar = viewport.querySelector(".map-floating-bar");
  const filterPane = document.createElement("div");
  filterPane.id = "map-filter-pane";
  filterPane.hidden = true;
  filterPane.append(...Array.from(toolbar.children));
  const mapLabel = document.createElement("span");
  mapLabel.className = "atlas-map-context";
  const filterToggle = document.createElement("button");
  filterToggle.type = "button";
  filterToggle.id = "map-filters-toggle";
  filterToggle.className = "btn-quiet";
  filterToggle.setAttribute("aria-controls", filterPane.id);
  filterToggle.setAttribute("aria-expanded", "false");
  filterToggle.textContent = "筛选";
  const activeJump = document.createElement("button");
  activeJump.type = "button";
  activeJump.id = "map-current-node";
  activeJump.hidden = true;
  activeJump.addEventListener("click", () => window.ResearchMapReading.territory(activeJump.dataset.territory));
  toolbar.append(mapLabel, filterToggle, activeJump, filterPane);

  function stageName(title) {
    return title.replace(/^\s*\d+\.\s*/, "").replace(/\s*[（(][^（）()]*[）)]\s*$/, "").trim() || title;
  }

  function syncToolbar() {
    const state = AtlasApp.getState();
    if (!state.data) return;
    const all = state.data.territories;
    const stage = all.find(t => t.id === state.territoryFilter);
    const overview = window.ResearchOverview.isOpen();
    mapLabel.textContent = overview ? "科研全图" : stage ? stageName(stage.title) : "研究节点";
    const active = overview && state.data.nodes.find(n => n.status === "active" && state.layoutPositions.has(n.id));
    activeJump.hidden = !active;
    if (active) {
      const code = active.title.match(/^(?:BP-)?([A-Z]+\d[\w.′-]*)(?=\s|\/|·|$)/u)?.[1];
      activeJump.textContent = "进行中 · " + (code || window.ResearchOverviewLabels.node(active));
      activeJump.title = "查看当前阶段 · " + active.title;
      activeJump.setAttribute("aria-label", activeJump.title);
      activeJump.dataset.territory = active.territory_id;
    }
    for (const chip of document.querySelectorAll("#map-territory-filters [data-map-territory]")) {
      const item = all.find(t => t.id === chip.dataset.mapTerritory);
      if (item) {
        chip.textContent = stageName(item.title);
        chip.title = item.title;
      }
    }
  }

  function setFilters(open) {
    filterPane.hidden = !open;
    filterToggle.setAttribute("aria-expanded", String(open));
  }
  filterToggle.addEventListener("click", () => setFilters(filterPane.hidden));
  document.addEventListener("pointerdown", event => {
    if (!filterPane.hidden && !toolbar.contains(event.target)) setFilters(false);
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !filterPane.hidden) {
      event.stopPropagation();
      setFilters(false);
      filterToggle.focus();
    }
  }, true);
  new MutationObserver(syncToolbar).observe(viewport, {attributes:true, attributeFilter:["class"]});
  window.ResearchAtlasNav = {sync:syncToolbar};

  function showVisibility() {
    const shown = canvas.isVisible();
    const count = window.ATLAS_ISSUES.issues.length;
    toggle.setAttribute("aria-pressed", String(shown));
    toggle.classList.toggle("is-showing", shown);
    toggle.textContent = (shown ? "收起问题旁支" : "显示问题旁支") + " (" + count + ")";
  }

  function followBookmark() {
    const params = new URLSearchParams(location.hash.slice(1));
    if (params.has("issue")) {
      issues.openIssue(params.get("issue"));
    } else if (params.has("issues")) {
      issues.openList(params.get("issues") || undefined);
    } else if (params.has("branches")) {
      const records = window.ATLAS_ISSUES.issues;
      const recent = records.filter(issue => !["已解决", "已搁置"].includes(issue.history.at(-1).status))
        .sort((a, b) => b.history.at(-1).date.localeCompare(a.history.at(-1).date) || b.id.localeCompare(a.id));
      const issue = recent[0] || records.at(-1);
      if (issue) canvas.reveal(issue.id);
      else issues.openList();
    } else if (params.has("node")) {
      const node = params.get("node");
      if (AtlasApp.getState().data.nodes.some(item => item.id === node)) window.ResearchMapReading.node(node);
    }
  }

  document.getElementById("issue-list-btn").addEventListener("click", () => issues.openList());
  document.getElementById("focus-drawer-inner").addEventListener("click", event => {
    const trigger = event.target.closest("button[data-issue-list],button[data-issue-new]");
    if (!trigger) return;
    if (trigger.hasAttribute("data-issue-list")) issues.openList(trigger.dataset.issueList);
    else issues.addForNode(trigger.dataset.issueNew);
  });
  toggle.addEventListener("click", () => {
    canvas.setVisible(!canvas.isVisible());
    showVisibility();
  });
  window.addEventListener("issue-ledger-changed", showVisibility);
  window.addEventListener("issue-ledger-loaded", showVisibility);
  window.addEventListener("issue-canvas-visibility", showVisibility);
  window.addEventListener("hashchange", followBookmark);
  window.addEventListener("DOMContentLoaded", () => {
    showVisibility();
    // Resolve bookmarks after the initial stage index has been rendered.
    requestAnimationFrame(followBookmark);
  });
})();
