/* The reading camera keeps its screen anchor as the graph changes scale. */
(() => {
  "use strict";
  const MIN_SCALE = 1, EXIT_SCALE = .89, MAX_SCALE = 2.6, READING_SCALE = 1.22;
  // The same point on the zoom dial spans both layouts.
  const DETAIL_ENTRY_SCALE = 1.02, OVERVIEW_ENTRY_SCALE = 1.60;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let anchor = null;
  let overviewOrigin = null;
  let lastViewportWidth;
  let camera = null;
  let cameraFrame = 0;
  let changingScene = false;

  const state = () => AtlasApp.getState();
  const overviewUI = () => window.ResearchOverview;
  function paintCamera() {
    AtlasApp.applyStageTransform();
    // Native Atlas rounds its transform. On a canvas several thousand pixels
    // wide that rounding moves a distant node under a stationary pointer.
    const {panX, panY, scale} = state();
    document.getElementById("map-stage").style.transform = `translate(${panX}px, ${panY}px) scale(${scale})`;
  }
  const nodeCard = id => document.querySelector('#nodes-layer [data-node-id="' + CSS.escape(id) + '"]');
  const issueCard = id => document.querySelector('#issue-cards-layer [data-issue-id="' + CSS.escape(id) + '"]');

  function stopZoom() {
    cancelAnimationFrame(cameraFrame);
    cameraFrame = 0;
    camera = null;
  }

  function nearestDetail(clientX, clientY) {
    const hit = document.elementFromPoint(clientX,clientY)?.closest("#map-stage [data-node-id],#map-stage [data-issue-id]");
    if (hit && (hit.matches(".node-card") || hit.matches(".atlas-issue-card"))) return hit;
    let nearest, distance = Infinity;
    for (const card of document.querySelectorAll("#nodes-layer [data-node-id],.atlas-issue-card")) {
      const r = card.getBoundingClientRect();
      const dx = Math.max(0, r.left-clientX, clientX-r.right);
      const dy = Math.max(0, r.top-clientY, clientY-r.bottom);
      if (dx*dx + dy*dy < distance) { distance = dx*dx + dy*dy; nearest = card; }
    }
    return nearest;
  }

  function viewCenter() {
    const r = document.getElementById("map-viewport").getBoundingClientRect();
    const a = readingArea();
    return {clientX:r.left + a.x + a.width/2, clientY:r.top + a.y + a.height/2};
  }

  function preferredNode(territoryId) {
    const nodes = state().data.nodes.filter(n => state().layoutPositions.has(n.id) &&
      (!territoryId || n.territory_id === territoryId));
    return nodes.find(n => n.status === "active") || nodes.find(n => n.status === "blocked") || nodes[0];
  }

  // Drawer slides in from the right on desktop and from below on phones.
  // Use its final layout dimensions even during its opening transition.
  function readingArea() {
    const vp = document.getElementById("map-viewport");
    const drawer = document.querySelector("#focus-drawer.open");
    const toolbar = vp.querySelector(".map-floating-bar");
    const zoom = vp.querySelector(".map-zoom-bar");
    const bottomSheet = drawer && drawer.offsetWidth >= vp.clientWidth - 1;
    const width = vp.clientWidth - (drawer && !bottomSheet ? drawer.offsetWidth : 0);
    const height = vp.clientHeight - (drawer && bottomSheet ? drawer.offsetHeight : 0);
    const inset = Math.min(18, width * .04);
    const top = Math.min(toolbar.offsetTop + toolbar.offsetHeight + 12, height * .40);
    const bottom = Math.max(top + 1, Math.min(height - inset, zoom.offsetTop - 10));
    return {x:inset, y:top, width:Math.max(1, width - inset * 2), height:bottom - top};
  }

  function cardBounds(el) {
    return {x:el.offsetLeft, y:el.offsetTop, w:el.offsetWidth, h:el.offsetHeight};
  }

  // At a phase boundary show nearby research cards instead of centering an
  // empty stretch after the last card. The selected card stays fully visible.
  function alignPhase(area, card, scale) {
    const cards = [...document.querySelectorAll("#nodes-layer [data-node-id], .atlas-issue-card")];
    const boxes = cards.map(cardBounds);
    const s = state();
    function offset(rangeStart, size, min, max, current, selected, selectedSize) {
      const left = rangeStart - min * scale, right = rangeStart + size - max * scale;
      const aligned = left <= right ? (left + right) / 2 : Math.max(right, Math.min(left, current));
      return Math.max(rangeStart - selected * scale, Math.min(rangeStart + size - (selected + selectedSize) * scale, aligned));
    }
    s.panX = offset(area.x, area.width, Math.min(...boxes.map(b => b.x)), Math.max(...boxes.map(b => b.x + b.w)),
      s.panX, card.x, card.w);
    s.panY = offset(area.y, area.height, Math.min(...boxes.map(b => b.y)), Math.max(...boxes.map(b => b.y + b.h)),
      s.panY, card.y, card.h);
  }

  function place(card, parent) {
    if (!card) return false;
    stopZoom();
    overviewUI().hide();
    const area = readingArea();
    let box = cardBounds(card);
    if (parent) {
      const p = cardBounds(parent);
      const x = Math.min(p.x, box.x), y = Math.min(p.y, box.y);
      const w = Math.max(p.x + p.w, box.x + box.w) - x;
      const h = Math.max(p.y + p.h, box.y + box.h) - y;
      // Keep the relationship visible only when both cards remain legible.
      if (w * MIN_SCALE <= area.width && h * MIN_SCALE <= area.height) box = {x, y, w, h};
    }
    const s = state();
    s.scale = Math.max(MIN_SCALE, Math.min(READING_SCALE, area.width / box.w, area.height / box.h));
    s.panX = area.x + (area.width - box.w * s.scale) / 2 - box.x * s.scale;
    s.panY = area.y + (area.height - box.h * s.scale) / 2 - box.y * s.scale;
    if (!s.focusOpen && !parent && s.territoryFilter !== "all") alignPhase(area, box, s.scale);
    paintCamera();
    return true;
  }

  function frameNode(id) {
    const s = state(), n = s.data.nodes.find(item => item.id === id);
    if (!n) return;
    if (!s.layoutPositions.has(id)) {
      if (s.statusFilter !== "all" && s.statusFilter !== n.status) s.statusFilter = "all";
      if (s.territoryFilter !== "all" && s.territoryFilter !== n.territory_id) s.territoryFilter = "all";
      if (n.status === "folded") {
        s.showFolded = true;
        s.collapsedParentIds.delete(n.parent_id);
      }
      AtlasApp.renderTerritory();
    }
    anchor = {node:id};
    place(nodeCard(id));
  }

  function frameIssue(id) {
    const card = issueCard(id);
    if (!card) return;
    anchor = {node:card.dataset.parentId, issue:id};
    place(card, nodeCard(anchor.node));
  }

  function overview(opts = {fit:true}) {
    const s = state();
    if (s.view !== "territory") return;
    stopZoom();
    if (overviewUI().isOpen()) { overviewUI().show(opts); return; }
    if (opts.animate !== false && !opts.anchorId) {
      const point = Number.isFinite(opts.clientX) ? opts : viewCenter();
      const card = nearestDetail(point.clientX,point.clientY);
      if (card) opts = {...point,...opts,kind:card.dataset.issueId ? "issue" : "node",
        anchorId:card.dataset.issueId || card.dataset.nodeId};
    }
    const snapshot = opts.animate === false ? null : overviewUI().captureDetail(opts);
    changingScene = true;
    if (s.focusOpen) { overviewOrigin = null; AtlasApp.closeFocus(); }
    changingScene = false;
    overviewUI().show(opts,snapshot);
  }

  function framePhase(id) {
    stopZoom();
    const first = preferredNode(id);
    if (!first) { overviewUI().show(); return; }
    overviewUI().hide();
    const area = readingArea(), s = state();
    const ids = new Set(s.data.nodes.filter(node => node.territory_id === id).map(node => node.id));
    const all = [...document.querySelectorAll("#nodes-layer [data-node-id], .atlas-issue-card")]
      .filter(el => ids.has(el.dataset.nodeId || el.dataset.parentId)).map(cardBounds);
    const x = Math.min(...all.map(b => b.x)) - 7, y = Math.min(...all.map(b => b.y)) - 58;
    const right = Math.max(...all.map(b => b.x + b.w)) + 7, bottom = Math.max(...all.map(b => b.y + b.h)) + 7;
    const width = right-x, height = bottom-y;
    s.scale = Math.max(MIN_SCALE, Math.min(READING_SCALE, area.width / width, area.height / height));
    const lead = cardBounds(nodeCard(first.id));
    function center(start, space, lo, length, target, targetLength) {
      const size = length*s.scale;
      if (size <= space + 1) return start + (space - size)/2 - lo*s.scale;
      const preferred = start + space/2 - (target + targetLength/2)*s.scale;
      return Math.max(start + space - (lo+length)*s.scale, Math.min(start - lo*s.scale, preferred));
    }
    s.panX = center(area.x, area.width, x, width, lead.x, lead.w);
    s.panY = center(area.y, area.height, y, height, lead.y, lead.h);
    anchor = {node:first.id, phase:id};
    paintCamera();
  }

  function reflow() {
    const s = state();
    if (changingScene || !s.data || s.view !== "territory") return;
    if (!s.focusOpen && overviewOrigin) {
      const {kind, id} = overviewOrigin;
      overviewOrigin = null;
      overview({kind,anchorId:id,restoreCamera:true});
      const map = document.getElementById("map-overview");
      map.querySelector('[data-overview-' + kind + '="' + CSS.escape(id) + '"]')?.focus({preventScroll:true});
      return;
    }
    const width = document.getElementById("map-viewport").clientWidth;
    if (lastViewportWidth !== width) AtlasApp.renderTerritory();
    lastViewportWidth = width;
    if (overviewUI().isOpen()) { overviewUI().refresh(); return; }
    if (!s.focusOpen && s.territoryFilter !== "all") { framePhase(s.territoryFilter); return; }
    if (!s.focusOpen && anchor?.phase && !anchor.issue && preferredNode(anchor.phase)) {
      framePhase(anchor.phase); return;
    }
    if (anchor?.issue && issueCard(anchor.issue)) { frameIssue(anchor.issue); return; }
    const id = anchor?.node || s.selectedNodeId;
    const preferred = (id && nodeCard(id)) || nodeCard(preferredNode()?.id || "");
    if (preferred) {
      anchor = {node:preferred.dataset.nodeId};
      place(preferred);
    } else overview();
  }

  function closeDrawerForNavigation() {
    const s = state();
    if (s.focusOpen) {
      overviewOrigin = null;
      changingScene = true;
      AtlasApp.closeFocus();
      changingScene = false;
    }
  }

  function territory(id, clientX, clientY) {
    if (!state().data.territories.some(t => t.id === id)) return;
    const enter = () => {
      closeDrawerForNavigation();
      framePhase(id);
    };
    if (overviewUI().isOpen()) overviewUI().transitionToDetail(id,"territory",enter,clientX,clientY);
    else enter();
  }

  function start() {
    lastViewportWidth = document.getElementById("map-viewport").clientWidth;
    anchor = null;
    overviewOrigin = null;
    overview({animate:false});
  }

  function openRecord(kind, id, clientX, clientY) {
    const enter = () => {
      if (kind === "issue") window.ResearchIssues.openIssue(id);
      else AtlasApp.openFocus(id);
    };
    if (overviewUI().isOpen()) {
      overviewOrigin = {kind, id};
      overviewUI().transitionToDetail(id,kind,enter,clientX,clientY);
    } else enter();
  }

  function branch(territoryId, issueId) {
    const s = state();
    const nodes = new Set(s.data.nodes.filter(n => n.territory_id === territoryId).map(n => n.id));
    const issues = (window.ATLAS_ISSUES?.issues || []).filter(q => nodes.has(q.node));
    const target = issues.find(q => q.id === issueId) || issues.filter(q =>
      !["已解决","已搁置"].includes(q.history.at(-1).status)).at(-1) || issues.at(-1);
    territory(territoryId);
    if (target) window.ResearchIssues.openIssue(target.id);
  }

  function enterFromOverview(kind, id, clientX, clientY, remainingFactor = 1) {
    if (!overviewUI().isOpen() || !["node","issue"].includes(kind)) return;
    const marker = document.querySelector('[data-overview-' + kind + '="' + CSS.escape(id) + '"]');
    const nodeId = kind === "issue" ? marker?.dataset.parentNode : id;
    const node = state().data.nodes.find(n => n.id === nodeId);
    if (!marker || !node) return;
    const box = marker.getBoundingClientRect();
    const x = Math.min(box.right, Math.max(box.left, clientX));
    const y = Math.min(box.bottom, Math.max(box.top, clientY));
    const fx = (x - box.left) / box.width, fy = (y - box.top) / box.height;
    overviewUI().transitionToDetail(id,kind,() => {
      closeDrawerForNavigation();
      overviewUI().hide();
      const card = kind === "issue" ? issueCard(id) : nodeCard(id);
      if (!card) { framePhase(node.territory_id); return; }
      const vp = document.getElementById("map-viewport").getBoundingClientRect();
      const s = state();
      s.scale = DETAIL_ENTRY_SCALE;
      s.panX = x-vp.left - (card.offsetLeft + fx*card.offsetWidth)*s.scale;
      s.panY = y-vp.top - (card.offsetTop + fy*card.offsetHeight)*s.scale;
      anchor = {node:nodeId, issue:kind === "issue" ? id : null};
      paintCamera();
    },clientX,clientY);
    if (remainingFactor > 1.001) scaleBy(remainingFactor,clientX,clientY);
  }

  function advanceCamera(now) {
    cameraFrame = 0;
    if (!camera || state().view !== "territory" || overviewUI().isOpen()) { stopZoom(); return; }
    const {goal,clientX,clientY,time,response} = camera;
    const s = state(), prev = s.scale;
    const dt = Math.max(0,Math.min(64,now-time));
    camera.time = now;
    // Exponential approach in log scale gives the same feel at every zoom level
    // and refresh rate. Only the world transform changes during the gesture.
    const distance = Math.log(goal/prev);
    const arrived = Math.abs(distance) < .0005 || reducedMotion.matches;
    const next = arrived ? goal : prev*Math.exp(distance * -Math.expm1(-dt/response));
    const vp = document.getElementById("map-viewport").getBoundingClientRect();
    const x = clientX - vp.left, y = clientY - vp.top;
    s.panX = x - (x - s.panX) * next / prev;
    s.panY = y - (y - s.panY) * next / prev;
    s.scale = next;
    paintCamera();
    if (next <= EXIT_SCALE && goal <= EXIT_SCALE) {
      overview({clientX, clientY});
      const remaining = goal/EXIT_SCALE;
      if (remaining < .995) overviewUI().zoomBy(remaining,clientX,clientY);
    } else if (arrived) stopZoom();
    else cameraFrame = requestAnimationFrame(advanceCamera);
  }

  function scaleBy(factor, clientX, clientY, direct = false) {
    if (!Number.isFinite(factor) || factor <= 0 || factor === 1 || state().view !== "territory") return;
    if (!Number.isFinite(clientX) || !Number.isFinite(clientY)) ({clientX,clientY} = viewCenter());
    if (overviewUI().isOpen()) { overviewUI().zoomBy(factor,clientX,clientY,direct); return; }
    const prev = state().scale;
    const direction = Math.sign(factor-1);
    // A reversal starts from the visible scale, dropping any queued travel in
    // the old direction. Same-direction wheel ticks accumulate their distance.
    const base = camera?.direction === direction ? camera.goal : prev;
    const goal = Math.max(.55,Math.min(MAX_SCALE,base * factor));
    if (!camera && goal === prev) return;
    const now = performance.now();
    camera = {goal,clientX,clientY,direction,time:camera?.time ?? now-6,response:direct ? 28 : 61};
    if (!cameraFrame) advanceCamera(now);
  }

  function panBy(dx,dy) {
    if (overviewUI().isOpen()) { overviewUI().panBy(dx,dy); return; }
    const s = state();
    s.panX += dx;
    s.panY += dy;
    if (camera) {
      camera.clientX += dx;
      camera.clientY += dy;
    }
    paintCamera();
  }

  function wheel(e) {
    if (state().view !== "territory" || e.target.closest?.(".map-floating-bar,.map-zoom-bar,#focus-drawer")) return;
    if (overviewUI().isOpen()) { overviewUI().wheel(e); return; }
    const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? document.getElementById("map-viewport").clientHeight : 1;
    const delta = e.deltaY * unit;
    if (!delta || !Number.isFinite(delta)) return;
    e.preventDefault();
    scaleBy(Math.exp(Math.max(-.66,Math.min(.66,-delta*(e.ctrlKey ? .009 : .0025)))),e.clientX,e.clientY);
  }

  function zoom(delta, clientX, clientY) {
    scaleBy(Math.exp(delta*1.15),clientX,clientY);
  }

  window.ResearchMapReading = {
    node:(id,x,y) => openRecord("node",id,x,y), issue:(id,x,y) => openRecord("issue",id,x,y),
    start, territory, branch, frameNode, frameIssue, overview, reflow, zoom, wheel,
    scaleBy, panBy, stopZoom, enterFromOverview, minScale:MIN_SCALE, maxScale:MAX_SCALE,
    detailZoomPercent:scale => Math.round(100 * scale * OVERVIEW_ENTRY_SCALE / DETAIL_ENTRY_SCALE),
  };
})();
