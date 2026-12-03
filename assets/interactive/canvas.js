/* Question branches belong to the same world-coordinate system as the atlas. */
(() => {
  "use strict";
  const NODE_WIDTH = 248, NODE_HEIGHT = 102;
  const WIDTH = 194, HEIGHT = 70, ROW_GAP = 8, COL_GAP = 27;
  const palette = {
    "待讨论": "exploring", "待验证": "exploring", "处理中": "active",
    "待复核": "active", "已解决": "locked", "已搁置": "folded",
  };
  let visible = true;
  let selected = null;
  const boxes = new Map();

  function nodeMetrics() {
    const vp = document.getElementById("map-viewport");
    const viewportWidth = vp.clientWidth || window.innerWidth;
    const compact = viewportWidth < 565;
    const width = compact ? Math.max(148, Math.min(188, Math.floor((viewportWidth - 42) * .54))) : NODE_WIDTH;
    return {compact, width, height:NODE_HEIGHT, viewportWidth};
  }

  // Compact each authored column independently. Questions sit directly across
  // from their own step, with space reserved before positioning the next step.
  function arrangePhase(ordered, byNode, m, originX) {
    const gap = m.compact ? 22 : 64;
    const qw = m.compact ? Math.max(108, Math.min(152, m.viewportWidth - m.width - gap - 44)) : WIDTH;
    const qh = m.compact ? 88 : HEIGHT;
    // If a whole directed chain fits, use the atlas's horizontal reading
    // direction with questions hanging from their corresponding milestones.
    const step = m.width + 110;
    const isChain = ordered.length > 1 && ordered.every(({node}, i) => !i || node.parent_id === ordered[i-1].node.id);
    if (isChain && !m.compact && (ordered.length-1)*step + m.width + 80 <= m.viewportWidth) {
      ordered.forEach(({node,pos}, index) => {
        pos.x = originX + index*step;
        pos.y = 96;
        const issues = byNode.get(node.id) || [];
        issues.forEach((issue, i) => {
          boxes.set(issue.id, {issue, territory:node.territory_id, parent:pos, x:pos.x + (m.width-qw)/2,
            y:pos.y + m.height + 46 + i*(qh+24), w:qw, h:qh, phase:m, below:true, multiple:issues.length>1});
        });
      });
      return ordered.at(-1).pos.x + m.width;
    }
    let x = originX, columnMax = x, originalX = -Infinity, y = 96;
    for (const entry of ordered) {
      if (entry.pos.x - originalX >= m.width * .65) {
        if (Number.isFinite(originalX)) x = columnMax + 92;
        originalX = entry.pos.x;
        y = 96;
      }
      const pos = entry.pos, node = entry.node, issues = byNode.get(node.id) || [];
      pos.x = x; pos.y = y;
      const rows = Math.min(issues.length, m.compact ? 4 : 3);
      for (const [i, issue] of issues.entries()) {
        const qx = x + m.width + gap + Math.floor(i / rows) * (qw + COL_GAP);
        const qy = y + (m.height - qh) / 2 + (i % rows) * (qh + ROW_GAP);
        boxes.set(issue.id, {issue, territory:node.territory_id, parent:pos, x:qx, y:qy,
          w:qw, h:qh, phase:m});
        columnMax = Math.max(columnMax, qx + qw);
      }
      columnMax = Math.max(columnMax, x + m.width);
      y += Math.max(m.height, (m.height - qh) / 2 + rows * (qh + ROW_GAP) - ROW_GAP) + 46;
    }
    return columnMax;
  }

  function arrange(positions, nodes) {
    boxes.clear();
    const m = nodeMetrics();
    const stage = document.getElementById("map-stage");
    stage.classList.add("phase-scene");
    stage.classList.toggle("phase-narrow", m.compact);
    stage.style.setProperty("--phase-card-w", m.width + "px");
    stage.style.setProperty("--phase-card-h", m.height + "px");
    const issuesByNode = new Map();
    for (const issue of (visible && window.ATLAS_ISSUES?.issues) || []) {
      if (!positions.has(issue.node)) continue;
      if (!issuesByNode.has(issue.node)) issuesByNode.set(issue.node, []);
      issuesByNode.get(issue.node).push(issue);
    }
    const ordered = nodes.map(node => ({node, pos: positions.get(node.id)}))
      .filter(entry => entry.pos).sort((a, b) => a.pos.x - b.pos.x || a.pos.y - b.pos.y);
    // Every visible phase occupies a neighbouring strip of the same canvas.
    // Zoom and phase navigation only move the camera over this graph.
    const territories = [...AtlasApp.getState().data.territories].sort((a,b) => a.order - b.order);
    const groups = new Map(territories.map(t => [t.id, []]));
    for (const entry of ordered) {
      const id = entry.node.territory_id;
      if (!groups.has(id)) groups.set(id, []);
      groups.get(id).push(entry);
    }
    let x = 96;
    for (const group of groups.values()) {
      if (!group.length) continue;
      const right = arrangePhase(group, issuesByNode, m, x);
      // Atlas draws territory hulls at least 460px wide, even for a lone card.
      x = Math.max(right, x + 460 - 52) + 140;
    }
  }

  function bounds(territory) {
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const box of boxes.values()) {
      if (territory && box.territory !== territory) continue;
      minX = Math.min(minX, box.x);
      minY = Math.min(minY, box.y);
      maxX = Math.max(maxX, box.x + box.w);
      maxY = Math.max(maxY, box.y + box.h);
    }
    return Number.isFinite(minX) ? {minX, minY, maxX, maxY} : null;
  }

  function intersects(left, top, right, bottom) {
    for (const {x, y, w, h} of boxes.values()) {
      if (x < right && x + w > left && y < bottom && y + h > top) return true;
    }
    return false;
  }

  function span(className, text) {
    const el = document.createElement("span");
    el.className = className;
    el.textContent = text;
    return el;
  }

  function render() {
    const stage = document.getElementById("map-stage");
    const svg = document.getElementById("edges-svg");
    if (!stage || !svg) return;
    if (stage.classList.contains("phase-scene")) {
      const nodes = new Map(AtlasApp.getState().data.nodes.map(node => [node.id, node]));
      for (const card of stage.querySelectorAll(".node-card[data-node-id]")) {
        const n = nodes.get(card.dataset.nodeId);
        if (!n) continue;
        card.title = n.title;
        card.setAttribute("aria-label", n.title);
        // Keep the work-package code above the title, using the same space
        // as the node ID. The full authored title remains in its drawer.
        const split = n.title.match(/^((?:BP-|P\d|WP\d)[^·]{0,31})\s*·\s*(.+)$/u);
        if (split) {
          card.querySelector(".nc-id").textContent = split[1].trim();
          card.querySelector(".nc-el2-title").textContent = split[2];
        }
        card.tabIndex = 0;
        card.addEventListener("keydown", event => {
          if (event.target !== card || !["Enter", " "].includes(event.key)) return;
          event.preventDefault();
          event.stopPropagation();
          AtlasApp.openFocus(n.id);
        });
      }
    }
    let cards = document.getElementById("issue-cards-layer");
    let edges = document.getElementById("issue-edges-layer");
    if (!cards) { cards = document.createElement("div"); cards.id = "issue-cards-layer"; stage.append(cards); }
    if (!edges) {
      edges = document.createElementNS(svg.namespaceURI, "g"); edges.id = "issue-edges-layer";
      edges.setAttribute("aria-hidden", "true");
      svg.insertBefore(edges, document.getElementById("edges-layer"));
    }
    cards.replaceChildren();
    edges.replaceChildren();
    if (!document.querySelector("#nodes-layer [data-node-id]")) boxes.clear();
    for (const box of boxes.values()) {
      const {issue, x, y, parent} = box;
      const status = issue.history.at(-1).status;
      const tone = palette[status] || "exploring";
      const card = document.createElement("button");
      card.type = "button";
      card.className = "atlas-issue-card issue-tone-" + tone;
      card.dataset.issueId = issue.id;
      card.dataset.parentId = issue.node;
      card.setAttribute("aria-pressed", String(issue.id === selected));
      card.title = issue.title + " · " + status;
      Object.assign(card.style, {left: x + "px", top: y + "px", width: box.w + "px", height: box.h + "px"});
      const head = span("nc-el1-head", "");
      const id = span("nc-id-group", "");
      id.append(span("nc-id", issue.id), span("nc-kind", "问题"));
      head.append(id, span("status-pill " + tone, status));
      card.append(head, span("nc-el2-title", issue.title));
      card.addEventListener("mousedown", event => event.stopPropagation());
      card.addEventListener("click", () => window.ResearchIssues.openIssue(issue.id));
      cards.append(card);

      const trunk = x - 12;
      const path = document.createElementNS(svg.namespaceURI, "path");
      path.dataset.issueId = issue.id;
      path.dataset.parentId = issue.node;
      path.setAttribute("class", "issue-connector issue-tone-" + tone);
      if (box.below) {
        const cx = parent.x + box.phase.width/2, bottom = parent.y + box.phase.height;
        path.setAttribute("d", box.multiple
          ? `M ${cx} ${bottom} v 17 H ${x-12} V ${y+box.h/2} H ${x}`
          : `M ${cx} ${bottom} V ${y}`);
      } else {
        const px = parent.x + box.phase.width, py = parent.y + box.phase.height / 2;
        const branchY = y + box.h / 2;
        // Fan out from the parent on a shared trunk; extra columns route
        // above the first row so their lines never traverse another card.
        const firstX = px + (box.phase.compact ? 22 : 64);
        const d = x === firstX
          ? `M ${px} ${py} H ${trunk} V ${branchY} H ${x}`
          : `M ${px} ${py} h 8 V ${parent.y - 9} H ${trunk} V ${branchY} H ${x}`;
        path.setAttribute("d", d);
      }
      edges.append(path);
    }
    routeObscuredEdges(stage);
  }

  // Keep Atlas's original curves wherever possible. When a question column
  // or an intervening stage covers a curve, use the gutters between cards.
  function routeObscuredEdges(stage) {
    const cards = [...stage.querySelectorAll(".node-card,.atlas-issue-card")].map(el => ({
      id:el.dataset.nodeId || el.dataset.issueId,
      l:el.offsetLeft, r:el.offsetLeft + el.offsetWidth, t:el.offsetTop, b:el.offsetTop + el.offsetHeight,
    }));
    const byId = new Map(cards.map(c => [c.id,c]));
    const usedLanes = new Map();
    for (const edge of stage.querySelectorAll("#edges-layer .edge-group")) {
      const source = byId.get(edge.dataset.from), dest = byId.get(edge.dataset.to);
      if (!source || !dest) continue;
      const path = edge.querySelector(".edge-path"), box = path.getBBox();
      const near = cards.filter(c => c !== source && c !== dest && c.l < box.x + box.width + 2 &&
        c.r > box.x - 2 && c.t < box.y + box.height + 2 && c.b > box.y - 2);
      if (!near.length) continue;
      let blocked = false;
      const length = path.getTotalLength();
      for (let d = 4; !blocked && d < length; d += 8) {
        const p = path.getPointAtLength(d);
        blocked = near.some(c => p.x > c.l - 2 && p.x < c.r + 2 && p.y > c.t - 2 && p.y < c.b + 2);
      }
      if (!blocked) continue;

      const startY = (source.t + source.b)/2, endY = (dest.t + dest.b)/2;
      const lanes = new Set([(startY + endY)/2]);
      for (const c of cards) { lanes.add(c.t - 12); lanes.add(c.b + 12); }
      const clearColumn = (x, y, lane) => !cards.some(c =>
        x > c.l-5 && x < c.r+5 && Math.max(y,lane) > c.t-5 && Math.min(y,lane) < c.b+5);
      let best, bestCost = Infinity;
      for (const dir of [1,-1]) for (const arrival of [-1,1]) {
        const start = dir > 0 ? source.r : source.l, end = arrival < 0 ? dest.l : dest.r;
        const x1 = start + dir*12, x2 = end + arrival*12;
        for (const y of lanes) {
          const width = Math.abs(x1-x2);
          const cost = width + Math.abs(startY-y) + Math.abs(endY-y) + (usedLanes.get(y)||0)*20;
          if (cost >= bestCost || !clearColumn(x1,startY,y) || !clearColumn(x2,endY,y)) continue;
          if (cards.some(c => y > c.t-5 && y < c.b+5 && Math.max(x1,x2) > c.l-5 && Math.min(x1,x2) < c.r+5)) continue;
          bestCost = cost;
          best = {start,end,x1,x2,y};
        }
      }
      if (!best) continue;
      const {start,end,x1,x2,y} = best;
      usedLanes.set(y,(usedLanes.get(y)||0)+1);
      path.setAttribute("d",`M ${start} ${startY} H ${x1} V ${y} H ${x2} V ${endY} H ${end}`);
      path.style.strokeLinejoin = "round";
      const label = edge.querySelector("g[transform]");
      if (label && Math.abs(x2-x1) > label.getBBox().width + 12) {
        label.setAttribute("transform",`translate(${(x1+x2)/2},${y})`);
      }
    }
  }

  function select(id) {
    selected = id;
    document.querySelectorAll(".atlas-issue-card").forEach(card =>
      card.setAttribute("aria-pressed", String(card.dataset.issueId === id)));
  }

  function refresh() {
    AtlasApp.renderTerritory();
  }

  function setVisible(value) {
    visible = Boolean(value);
    refresh();
    window.ResearchMapReading.reflow();
    window.dispatchEvent(new CustomEvent("issue-canvas-visibility", {detail: visible}));
  }

  function reveal(id) {
    const issue = window.ATLAS_ISSUES?.issues.find(row => row.id === id);
    const state = AtlasApp.getState();
    if (!issue || !state.data.nodes.some(n => n.id === issue.node)) return false;
    if (state.view !== "territory") AtlasApp.switchView("territory");
    if (!visible) setVisible(true);
    if (!boxes.has(id)) {
      if (state.statusFilter !== "all") AtlasApp.setStatusFilter("all");
      if (state.territoryFilter !== "all") AtlasApp.setTerritoryFilter("all");
      if (!boxes.has(id) && (!state.showFolded || state.collapsedParentIds.size)) AtlasApp.toggleFolded(true, true);
      if (!boxes.has(id)) refresh();
    }
    select(id);
    if (boxes.has(id)) window.ResearchMapReading.frameIssue(id);
    return boxes.has(id);
  }

  // Both map layers use the same touch stream. Reset the midpoint each time
  // a finger joins or leaves so a pinch can flow directly into a one-finger pan.
  function bindTouch() {
    const vp = document.getElementById("map-viewport");
    const reading = window.ResearchMapReading;
    let previous = null, dragging = false;
    const midpoint = points => {
      const a = points[0], b = points[1] || a;
      return {x:(a.clientX+b.clientX)/2, y:(a.clientY+b.clientY)/2,
        length:Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)};
    };
    vp.addEventListener("mousedown", e => {
      if (e.button === 0 && !e.target.closest(".map-floating-bar,.map-zoom-bar")) reading.stopZoom();
    },true);
    vp.addEventListener("touchstart", e => {
      if (e.target.closest(".map-floating-bar,.map-zoom-bar,#focus-drawer")) {
        previous = null; return;
      }
      if (!previous) { reading.stopZoom(); dragging = false; }
      previous = midpoint(e.touches);
    }, {passive:true});
    vp.addEventListener("touchmove", e => {
      if (!previous || !e.touches.length) return;
      const current = midpoint(e.touches);
      const dx = current.x-previous.x, dy = current.y-previous.y;
      if (!dragging && e.touches.length === 1 && Math.hypot(dx,dy) < 4) return;
      e.preventDefault();
      dragging = true;
      if (dx || dy) reading.panBy(dx,dy);
      if (current.length && previous.length) reading.scaleBy(current.length/previous.length,current.x,current.y,true);
      previous = current;
    }, {passive:false});
    vp.addEventListener("touchend", e => {
      if (previous) previous = e.touches.length ? midpoint(e.touches) : null;
    }, {passive:true});
    vp.addEventListener("touchcancel", () => { previous = null; }, {passive:true});
  }
  window.ResearchIssueCanvas = {nodeMetrics, arrange, render, bounds, intersects, reveal, select, setVisible, isVisible: () => visible};
  window.addEventListener("issue-ledger-changed", refresh);
  window.addEventListener("DOMContentLoaded", bindTouch);
})();
