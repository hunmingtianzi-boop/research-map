/* Dense screen-space drawing of the same visible Atlas graph as the node canvas.
   The territories own the layout. Routes derive only from actual node relationships. */
(() => {
  "use strict";
  const svgNS = "http://www.w3.org/2000/svg";
  const relationStyle = {
    depends_on: ["依赖", "#35597E", "5 3"], derives: ["推导", "#786D5D", ""],
    supports: ["实证支持", "#23634C", ""], tests: ["检验", "#686154", ""],
    refutes: ["反证", "#9E3535", "5 3"], supersedes: ["取代", "#B55422", "3 3"],
    folded: ["折叠", "#958E82", "3 3"]
  };
  const statusName = {locked:"已锁定",active:"推进中",exploring:"探索中",blocked:"受阻",folded:"已折叠"};
  let region, board, sheet, space, lastWidth, pendingResize;
  const minZoom = .75, detailZoom = 1.6;
  const camera = {scale:1, target:1, x:0, y:0, frame:0, time:0, pivot:null};
  let savedCamera, resetPosition;
  const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const clamp = (n, low, high) => Math.max(low, Math.min(n, high));
  function element(tag, cls, text) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text != null) el.textContent = text;
    return el;
  }
  function vector(tag, attributes) {
    const el = document.createElementNS(svgNS, tag);
    for (const [key,value] of Object.entries(attributes)) el.setAttribute(key,value);
    return el;
  }
  function button(cls, key, id, title) {
    const el = element("button",cls);
    el.type = "button";
    el.dataset[key] = id;
    el.title = title;
    el.setAttribute("aria-label",title);
    return el;
  }
  function project() {
    const state = AtlasApp.getState();
    const {visibleNodes,renderEdges} = AtlasApp.getVisibleGraph(state.data);
    const groups = new Map(state.data.territories.map(t => [t.id,{territory:t, nodes:[], active:false}]));
    const entries = new Map();
    for (const node of visibleNodes) {
      const group = groups.get(node.territory_id);
      if (!group) continue;
      const entry = {node,issues:[]};
      entries.set(node.id,entry);
      group.nodes.push(entry);
      if (node.status === "active") group.active = true;
    }
    if (window.ResearchIssueCanvas.isVisible()) for (const issue of window.ATLAS_ISSUES.issues) {
      entries.get(issue.node)?.issues.push(issue);
    }
    const stages = [...groups.values()].filter(g=>g.nodes.length).sort((a,b)=>
      Number(b.active)-Number(a.active) || b.territory.order-a.territory.order);
    return {stages,renderEdges};
  }
  function buildTerritory(group) {
    const labels = window.ResearchOverviewLabels;
    const {territory,nodes,active} = group;
    const section = element("section","overview-territory");
    section.dataset.territoryId = territory.id;
    section.dataset.tone = territory.color_token || "";
    if (active) section.classList.add("is-current");
    const heading = element("h3","overview-territory-head");
    const enter = button("overview-territory-link","overviewTerritory",territory.id,territory.title+" · 查看节点图");
    const phaseName = labels.territory(territory);
    const phaseCode = territory.title.match(/^\s*(?:\d+[.、]\s*)?(P\d+)\s/u)?.[1];
    enter.append(element("span","overview-territory-title",
      phaseCode && !phaseName.startsWith(phaseCode) ? phaseCode+" "+phaseName : phaseName));
    const note = element("span","overview-territory-state",active ? "推进中" : "↗");
    note.setAttribute("aria-hidden","true");
    enter.append(note);heading.append(enter);section.append(heading);
    for (const {node,issues} of nodes) {
      const research = button("overview-research-node","overviewNode",node.id,
        node.id+" · "+(statusName[node.status]||node.status)+" · "+node.title);
      research.dataset.status = node.status;
      const mark = element("span","overview-node-mark");
      mark.setAttribute("aria-hidden","true");
      research.append(mark);
      const short = labels.node(node);
      const code = node.title.match(/\b(?:P\d+-S\d+|S\d+(?:\.\d+)?(?:-fix)?|P\d+(?=\s*\/)|WP\d+(?:\.\d+)?)(?!\w)/u)?.[0];
      if (code && !short.startsWith(code)) research.append(element("span","overview-step-code",code));
      research.append(element("span","overview-node-name",short));
      if (node.status === "active" || node.status === "blocked") {
        research.append(element("span","overview-status-text",statusName[node.status]));
      }
      section.append(research);
      for (const issue of issues) {
        const status = issue.history.at(-1).status;
        const leaf = button("overview-issue-node","overviewIssue",issue.id,issue.id+" · "+status+" · "+issue.title);
        leaf.dataset.parentNode = node.id;
        leaf.dataset.status = status;
        const dot = element("span","overview-issue-mark");
        leaf.append(dot,element("span","overview-issue-id",issue.id),element("span","overview-issue-name",labels.issue(issue)));
        section.append(leaf);
      }
    }
    return section;
  }
  function pack(stages) {
    const width = board.clientWidth;
    const columns = width < 580 ? 1 : width < 792 ? 2 : width < 1160 ? 3 : 4;
    const gap = columns === 1 ? 0 : 26;
    const margin = 10;
    const span = (width-margin*2-gap*(columns-1))/columns;
    const heights = Array(columns).fill(18);
    const boxes = new Map();
    for (const group of stages) {
      const col = heights.indexOf(Math.min(...heights));
      const x = Math.round(margin+col*(span+gap)), y = heights[col];
      const section = buildTerritory(group);
      section.style.width = Math.floor(span)+"px";
      section.style.left = x+"px";section.style.top = y+"px";
      board.append(section);
      const h=section.offsetHeight;
      heights[col]=y+h+24;
      boxes.set(group.territory.id,{x,y,w:Math.floor(span),h,col});
    }
    board.style.height=Math.max(...heights)+"px";
    return boxes;
  }
  function center(mark, origin) {
    const b=mark.getBoundingClientRect();
    const zoom = origin.width / board.offsetWidth || 1;
    return {x:(b.left-origin.x+b.width/2)/zoom,y:(b.top-origin.y+b.height/2)/zoom};
  }
  // Small-radius corners avoid sharp turns while keeping long routes confined to gutters.
  function curve(points) {
    const path=points.filter((p,i)=>i===0||p.x!==points[i-1].x||p.y!==points[i-1].y);
    let result="M "+path[0].x+" "+path[0].y;
    for (let i=1;i<path.length-1;i++) {
      const a=path[i-1], p=path[i], b=path[i+1];
      const prev=Math.hypot(p.x-a.x,p.y-a.y),next=Math.hypot(b.x-p.x,b.y-p.y);
      const r=Math.min(5,prev/2,next/2);
      const bx=p.x-(p.x-a.x)*r/prev,by=p.y-(p.y-a.y)*r/prev;
      const cx=p.x+(b.x-p.x)*r/next,cy=p.y+(b.y-p.y)*r/next;
      result+=" L "+bx+" "+by+" Q "+p.x+" "+p.y+" "+cx+" "+cy;
    }
    const end=path.at(-1);
    return result+" L "+end.x+" "+end.y;
  }
  function freeTrack(ranges, lo, hi) {
    let lane=0;
    while(ranges.some(range=>range.lane===lane && range.lo<hi && range.hi>lo)) lane++;
    ranges.push({lane,lo,hi});
    return lane;
  }
  function route(edge,marks,boxes,lanes,rails) {
    const a=marks.get(edge.from), b=marks.get(edge.to);
    if(!a||!b) return "";
    const start={x:a.x-4,y:a.y}, end={x:b.x-6,y:b.y};
    // Structural edges use the clear strip along the left of the research marks.
    if(a.group===b.group) {
      const reserved=lanes.get(a.group) || [];
      const track=freeTrack(reserved,Math.min(a.y,b.y),Math.max(a.y,b.y));
      lanes.set(a.group,reserved);
      const x=a.x-11-Math.min(4,track)*3;
      return curve([start,{x,y:a.y},{x,y:b.y},end]);
    }
    const from=boxes.get(a.group), to=boxes.get(b.group);
    const sx=from.x-5, tx=to.x-5;
    if(from.col===to.col) return curve([start,{x:sx,y:a.y},{x:sx,y:b.y},end]);
    const left=Math.min(sx,tx), right=Math.max(sx,tx);
    const candidates=[4, board.offsetHeight-4];
    for(const box of boxes.values()) candidates.push(box.y-9,box.y+box.h+9);
    let rail=candidates[0], best=Infinity;
    for(const y of candidates) {
      const clash=[...boxes.values()].some(box=>box.x+box.w>left && box.x<right && y>box.y-3 && y<box.y+box.h+3);
      if(clash) continue;
      const cost=Math.abs(y-a.y)+Math.abs(y-b.y)+(rails.get(y)||0)*80;
      if(cost<best){best=cost;rail=y;}
    }
    const n=rails.get(rail)||0;
    rails.set(rail,n+1);
    const y=rail+Math.min(n,3)*1.4;
    return curve([start,{x:sx,y:a.y},{x:sx,y},{x:tx,y},{x:tx,y:b.y},end]);
  }
  function renderRoutes(graph, boxes) {
    const origin=board.getBoundingClientRect(), marks=new Map();
    for(const node of board.querySelectorAll("[data-overview-node]")) {
      const p=center(node.querySelector(".overview-node-mark"),origin);
      p.group=node.closest("[data-territory-id]").dataset.territoryId;
      marks.set(node.dataset.overviewNode,p);
    }
    const image=vector("svg",{id:"overview-routes",role:"img","aria-label":"研究节点之间的有向关系与问题旁支"});
    const defs=vector("defs",{});
    for(const [key,[,color]] of Object.entries(relationStyle)) {
      const marker=vector("marker",{id:"overview-arrow-"+key,viewBox:"0 0 8 8",refX:"7.5",refY:4,markerWidth:5,markerHeight:5,orient:"auto"});
      marker.append(vector("path",{d:"M0 0L8 4L0 8Z",fill:color}));defs.append(marker);
    }
    image.append(defs);
    const lanes=new Map(),rails=new Map();
    for(const edge of graph.renderEdges) {
      const relation=edge.relation||"derives";
      const kind=edge.isFoldLink?"folded":Object.hasOwn(relationStyle,relation)?relation:"derives";
      const [name,stroke,dash]=relationStyle[kind];
      const d=route(edge,marks,boxes,lanes,rails);
      if(!d) continue;
      const path=vector("path",{class:"overview-main-edge",d,fill:"none",stroke,"stroke-dasharray":dash||"none",
        "marker-end":"url(#overview-arrow-"+kind+")","data-from-node":edge.from,"data-to-node":edge.to,"data-relation":relation});
      const title=vector("title",{});title.textContent=edge.from+" → "+edge.to+" · "+(edge.label||name);
      path.append(title);image.append(path);
    }
    for(const leaf of board.querySelectorAll("[data-overview-issue]")) {
      const b=center(leaf.querySelector(".overview-issue-mark"),origin), a=marks.get(leaf.dataset.parentNode);
      const x=a.x+3;
      const d=curve([{x:a.x,y:a.y+4},{x,y:a.y+7},{x,y:b.y},{x:b.x-3,y:b.y}]);
      image.append(vector("path",{class:"overview-question-edge",d,"data-question-id":leaf.dataset.overviewIssue,"data-parent-node":leaf.dataset.parentNode}));
    }
    board.prepend(image);
  }
  function highlight(target) {
    if (!board) return;
    const node=target?.closest?.("[data-overview-node],[data-overview-issue]");
    const issue=node?.dataset.overviewIssue;
    const id=node?.dataset.overviewNode || node?.dataset.parentNode;
    board.classList.toggle("has-lineage",!!id);
    for(const p of board.querySelectorAll(".overview-main-edge,.overview-question-edge")) {
      const touchesParent = p.dataset.fromNode === id || p.dataset.toNode === id;
      const followsBranch = issue ? p.dataset.questionId === issue : p.dataset.parentNode === id;
      p.classList.toggle("highlight",!!id && (touchesParent || followsBranch));
    }
  }
  function localPoint(clientX, clientY) {
    const rect = region.getBoundingClientRect();
    return {x:clientX ?? rect.left + rect.width / 2, y:clientY ?? rect.top + rect.height / 2};
  }
  function currentCamera() {
    return {scale:camera.scale, x:camera.x - region.scrollLeft, y:camera.y - region.scrollTop};
  }
  // The scroll space owns the browser's actual scrollbars and keyboard/focus
  // scrolling. The sheet owns fractional movement and magnification only.
  function drawCamera(scale, x, y) {
    const width = sheet.offsetWidth * scale, height = sheet.offsetHeight * scale;
    const vw = region.clientWidth, vh = region.clientHeight;
    x = clamp(x, Math.min(0,vw-width), Math.max(0,vw-width));
    y = clamp(y, Math.min(0,vh-height), Math.max(0,vh-height));
    space.style.width = Math.max(vw,Math.ceil(width))+"px";
    space.style.height = Math.max(vh,Math.ceil(height))+"px";
    region.scrollLeft = Math.max(0,-x);
    region.scrollTop = Math.max(0,-y);
    camera.x = x + region.scrollLeft;
    camera.y = y + region.scrollTop;
    camera.scale = scale;
    sheet.style.transform = "translate("+camera.x+"px,"+camera.y+"px) scale("+scale+")";
    const readout = document.getElementById("zoom-readout");
    const value = Math.round(scale * 100)+"%";
    if (readout.textContent !== value) readout.textContent = value;
  }
  function stopCamera() {
    cancelAnimationFrame(camera.frame);
    camera.frame = 0; camera.target = camera.scale; camera.time = 0;
    resetPosition = null;
  }
  function anchorAt(clientX,clientY) {
    if (!board) return null;
    const {x,y} = localPoint(clientX,clientY);
    let best, distance = Infinity;
    for (const el of board.querySelectorAll("[data-overview-node],[data-overview-issue]")) {
      const r = el.getBoundingClientRect();
      const dx = Math.max(r.left-x, 0, x-r.right), dy = Math.max(r.top-y, 0, y-r.bottom);
      const d = dx*dx + dy*dy;
      if (d < distance) {best=el; distance=d;}
      if (d === 0) break;
    }
    if (!best) return null;
    return {node:best.dataset.overviewNode || best.dataset.parentNode, issue:best.dataset.overviewIssue,
      territory:best.closest("[data-territory-id]").dataset.territoryId};
  }
  function advance(now,direct=false) {
    camera.frame = 0;
    if (region.hidden) return;
    const elapsed = camera.time ? now-camera.time : 16;
    camera.time = now;
    const f = direct || reducedMotion() ? 1 : 1 - Math.exp(-Math.min(elapsed,64)/52);
    const previous = currentCamera();
    let next = previous.scale + (camera.target-previous.scale)*f;
    if (Math.abs(camera.target-next) < .002) next = camera.target;
    next = Math.min(next,detailZoom);
    const rect = region.getBoundingClientRect();
    const pivot = camera.pivot || localPoint();
    const px = pivot.x-rect.left, py = pivot.y-rect.top;
    let x = px-(px-previous.x)*next/previous.scale, y = py-(py-previous.y)*next/previous.scale;
    if (resetPosition) {
      x = previous.x*(1-f); y = previous.y*(1-f);
      if (Math.abs(x) < .5) x = 0;
      if (Math.abs(y) < .5) y = 0;
    }
    drawCamera(next,x,y);
    if (next === detailZoom && !resetPosition) {
      const a = anchorAt(pivot.x,pivot.y);
      const remaining = camera.target / detailZoom;
      stopCamera();
      if (a) window.ResearchMapReading.enterFromOverview(a.issue?"issue":"node",a.issue||a.node,pivot.x,pivot.y,remaining);
      return;
    }
    if (next !== camera.target || (resetPosition && (x || y))) {
      camera.frame = requestAnimationFrame(advance);
    } else stopCamera();
  }
  function zoomTo(scale,clientX,clientY,reset = false,direct = false) {
    if (!region || region.hidden || !Number.isFinite(scale)) return;
    resetPosition = reset;
    camera.target = clamp(scale,minZoom,detailZoom*2);
    camera.pivot = localPoint(clientX,clientY);
    if (direct) {
      cancelAnimationFrame(camera.frame);
      advance(performance.now(),true);
    } else if (!camera.frame) {
      camera.time = 0;
      if (reducedMotion()) advance(performance.now());
      else camera.frame = requestAnimationFrame(advance);
    }
  }
  function zoomBy(factor,clientX,clientY,direct=false) {
    if (!Number.isFinite(factor) || factor <= 0) return;
    const reversing = (factor-1)*(camera.target-camera.scale) < 0;
    zoomTo((direct || reversing ? camera.scale : camera.target)*factor,clientX,clientY,false,direct);
  }
  function wheel(event) {
    event.preventDefault();
    const unit = event.deltaMode===1 ? 16 : event.deltaMode===2 ? region.clientHeight : 1;
    zoomBy(Math.exp(-clamp(event.deltaY*unit*(event.ctrlKey ? .009 : .0025),-.66,.66)),event.clientX,event.clientY);
  }
  function panBy(dx,dy) {
    if (!region || region.hidden) return;
    stopCamera();
    const c = currentCamera();
    drawCamera(c.scale,c.x+dx,c.y+dy);
  }
  let snapshotStyles, liveMotion;
  const ghostMotions = new Map();
  const viewport = () => document.getElementById("map-viewport");
  const nativeStage = () => document.getElementById("map-stage");
  function sharedElement(id,kind,overview) {
    if (!id) return null;
    if (overview) return board?.querySelector('[data-overview-'+kind+'="'+CSS.escape(id)+'"]');
    if (kind === "territory") {
      const nodes = AtlasApp.getState().data.nodes.filter(n=>n.territory_id===id);
      const lead = nodes.find(n=>n.status==="active") || nodes[0];
      return lead && sharedElement(lead.id,"node",false);
    }
    const selector = kind === "issue" ? ".atlas-issue-card[data-issue-id" : ".node-card[data-node-id";
    return nativeStage().querySelector(selector+'="'+CSS.escape(id)+'"]');
  }
  function captureScene(overview,opts) {
    const surface = overview ? sheet : nativeStage();
    const marker = sharedElement(opts.anchorId,opts.kind,overview);
    if (!surface || !marker) return null;
    const box = marker.getBoundingClientRect(), rect = surface.getBoundingClientRect();
    const vp = viewport().getBoundingClientRect();
    if (!box.width || !box.height) return null;
    const fx = clamp(((opts.clientX ?? box.left+box.width/2)-box.left)/box.width,0,1);
    const fy = clamp(((opts.clientY ?? box.top+box.height/2)-box.top)/box.height,0,1);
    const anchor = {fx,fy,box,id:opts.anchorId,kind:opts.kind,x:box.left+fx*box.width,y:box.top+fy*box.height};
    if (reducedMotion() || !window.Element.prototype.animate) return anchor;
    const ghost = element("div","atlas-morph-ghost");
    ghost.dataset.atlasGhost = overview ? "overview" : "detail";
    ghost.setAttribute("aria-hidden","true"); ghost.inert=true;
    // Isolate cloned SVG marker IDs and node data attributes from the real
    // graph, its query selectors, focus handling, and mutation observers.
    const shadow = ghost.attachShadow({mode:"open"});
    if (!snapshotStyles) {
      snapshotStyles = new CSSStyleSheet();
      snapshotStyles.replaceSync([...document.querySelectorAll("style")].map(s=>s.textContent).join("\n"));
    }
    shadow.adoptedStyleSheets = [snapshotStyles];
    const copy = surface.cloneNode(true), css = getComputedStyle(surface);
    const magnification = (css.transform==="none"?1:new DOMMatrixReadOnly(css.transform).a) *
      (parseFloat(css.scale)||1);
    Object.assign(copy.style,{position:"absolute",margin:"0",left:(rect.left-vp.left)+"px",top:(rect.top-vp.top)+"px",
      width:surface.offsetWidth+"px",height:surface.offsetHeight+"px",transformOrigin:"0 0",
      transform:"scale("+magnification+")",scale:"none",translate:"none",opacity:"1"});
    shadow.append(copy);
    // Keep the ghost invisible until the outgoing live scene has been hidden.
    ghost.style.opacity = "0";
    viewport().append(ghost);
    return {...anchor,ghost,opacity:Number(css.opacity)};
  }
  function freezePrevious() {
    if (liveMotion) {liveMotion.cancel();liveMotion=null;}
    for (const [ghost,animation] of ghostMotions) {
      // A direction change can land in the middle of the previous blend.
      // Continue fading its currently painted pixels at their current position.
      const css = getComputedStyle(ghost), opacity = css.opacity, transform = css.transform;
      animation.cancel();
      ghost.style.transform = transform;
      const fade = ghost.animate([{opacity},{opacity:0}],{duration:145,fill:"both"});
      ghostMotions.set(ghost,fade);
      fade.onfinish = () => {ghost.remove();ghostMotions.delete(ghost);};
    }
  }
  function morph(snapshot,overview) {
    if (!snapshot?.ghost) return;
    freezePrevious();
    const {ghost,fx,fy,box} = snapshot;
    const el = sharedElement(snapshot.id,snapshot.kind,overview);
    if (!el) {ghost.remove(); viewport().classList.remove("atlas-morphing"); return;}
    const target = el.getBoundingClientRect(), vp = viewport().getBoundingClientRect();
    const tx = target.left+target.width*fx, ty=target.top+target.height*fy;
    const k = overview ? clamp(target.height/box.height,.56,.86) : clamp(target.height/box.height,1.16,1.82);
    const dx=tx-vp.left-(snapshot.x-vp.left)*k, dy=ty-vp.top-(snapshot.y-vp.top)*k;
    const timing={duration:340,easing:"cubic-bezier(.25,.7,.27,1)",fill:"both"};
    viewport().classList.add("atlas-morphing");
    const outgoing = ghost.animate([
      {transform:"none",opacity:snapshot.opacity},
      {transform:"translate("+dx+"px,"+dy+"px) scale("+k+")",opacity:0}],timing);
    ghostMotions.set(ghost,outgoing);
    outgoing.onfinish = () => {ghost.remove();ghostMotions.delete(ghost);};
    const surface = overview ? sheet : nativeStage();
    // Independent translate/scale animate outside the live camera transform.
    // Its own current transform can still receive wheel and drag updates.
    const origin = overview ? space.getBoundingClientRect() : vp;
    const ix = snapshot.x-origin.left-(tx-origin.left)/k, iy=snapshot.y-origin.top-(ty-origin.top)/k;
    // A territory heading opens a whole collection, so its incoming labels
    // and endpoints are readable together from the first visible frame.
    const phaseJump = !overview && snapshot.kind==="territory";
    liveMotion = surface.animate([
      {translate:phaseJump?"0px 0px":ix+"px "+iy+"px",scale:phaseJump?"1":String(1/k),opacity:0},
      {translate:"0px 0px",scale:"1",opacity:1}],timing);
    liveMotion.onfinish = () => {
      liveMotion.cancel(); liveMotion=null;
      viewport().classList.remove("atlas-morphing");
    };
  }
  function transitionToDetail(id,kind,enter,clientX,clientY) {
    const snapshot = captureScene(true,{anchorId:id,kind,clientX,clientY});
    savedCamera = currentCamera();
    stopCamera();
    try { enter(); } finally {
      if (region.hidden) morph(snapshot,false);
      else snapshot?.ghost?.remove();
    }
  }
  function mount() {
    if(region)return;
    region=element("section","map-overview");region.id="map-overview";region.tabIndex=-1;region.hidden=true;
    region.setAttribute("aria-label","科研全图 · 节点与问题关系");
    document.getElementById("map-viewport").append(region);
    region.addEventListener("click",e=>{
      const key=e.target.closest("button")?.dataset;
      const point=e.detail?[e.clientX,e.clientY]:[];
      if(key?.overviewIssue) window.ResearchMapReading.issue(key.overviewIssue,...point);
      else if(key?.overviewNode) window.ResearchMapReading.node(key.overviewNode,...point);
      else if(key?.overviewTerritory) window.ResearchMapReading.territory(key.overviewTerritory,...point);
    });
    region.addEventListener("pointerover",e=>highlight(e.target));
    region.addEventListener("pointerleave",()=>highlight(document.activeElement));
    region.addEventListener("focusin",e=>highlight(e.target));
    region.addEventListener("focusout",e=>highlight(e.relatedTarget));
    const resizeObserver=new ResizeObserver(()=>{
      if(!region.hidden && region.clientWidth!==lastWidth) {
        cancelAnimationFrame(pendingResize);
        pendingResize=requestAnimationFrame(refresh);
      }
    });
    resizeObserver.observe(region);
  }
  function refresh() {
    if(!region||region.hidden) return;
    const c=currentCamera();
    const focus=region.contains(document.activeElement)?document.activeElement?.closest("button")?.dataset:null;
    const graph=project();
    if (!sheet) {
      sheet=element("div","overview-sheet");
      space=element("div","overview-scroll-space");
      space.append(sheet);region.append(space);
    }
    sheet.style.width=region.clientWidth+"px";
    board=element("div","overview-chart");
    sheet.replaceChildren(board);
    if(graph.stages.length) {
      const boxes=pack(graph.stages);
      renderRoutes(graph,boxes);
    } else board.append(element("p","overview-empty","当前筛选下没有研究节点。"));
    lastWidth=region.clientWidth;
    if(focus) {
      const [key,value]=Object.entries(focus).find(([k])=>k.startsWith("overview"))||[];
      const next=[...board.querySelectorAll("button")].find(b=>b.dataset[key]===value);
      (next||region).focus({preventScroll:true});
    }
    drawCamera(c.scale,c.x,c.y);
  }
  function show(opts={},snapshot=null) {
    mount();const wasHidden=region.hidden;
    if (!wasHidden) {
      if (opts.fit || !Object.keys(opts).length) zoomTo(1,undefined,undefined,true);
      return;
    }
    stopCamera();
    region.hidden=false;region.parentElement.classList.add("overview-open");
    refresh();
    if (opts.restoreCamera && savedCamera) {
      drawCamera(savedCamera.scale,savedCamera.x,savedCamera.y);
    } else if (opts.anchorId && !opts.fit) {
      drawCamera(1.4,0,0);
      const el=sharedElement(opts.anchorId,opts.kind,true);
      if (el) {
        const rect=el.getBoundingClientRect(), fx=snapshot?.fx??.5, fy=snapshot?.fy??.5;
        const point=localPoint(opts.clientX ?? snapshot?.x, opts.clientY ?? snapshot?.y);
        panBy(point.x-rect.left-fx*rect.width,point.y-rect.top-fy*rect.height);
      }
    } else drawCamera(1,0,0);
    camera.target=camera.scale;
    region.focus({preventScroll:true});
    morph(snapshot,true);
  }
  function hide() {
    if(!region||region.hidden)return;
    const restore=region.contains(document.activeElement);
    stopCamera();
    region.hidden=true;region.parentElement.classList.remove("overview-open");
    if(restore){region.parentElement.tabIndex=-1;region.parentElement.focus({preventScroll:true});}
  }
  window.ResearchOverview={show,hide,refresh,zoomBy,zoomTo,wheel,panBy,anchorAt,transitionToDetail,
    captureDetail:opts=>captureScene(false,opts),getScale:()=>camera.scale,zoomPercent:()=>Math.round(camera.scale*100),
    isOpen:()=>!!region&&!region.hidden};
})();
