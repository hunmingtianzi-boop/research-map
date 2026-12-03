/* Issue drawer and shared ledger editor for the research atlas. */
(() => {
  "use strict";
  const statuses = ["待讨论", "待验证", "处理中", "待复核", "已解决", "已搁置"];
  const initialAtlas = window.ATLAS_DATA;
  const initialLedger = window.ATLAS_ISSUES;
  let activeAtlas = initialAtlas;
  const $ = id => document.getElementById("issue-" + id);
  const view = { mode: "", node: "", status: "", search: "", selected: "" };
  const drawer = document.getElementById("focus-drawer");
  const inner = document.getElementById("focus-drawer-inner");
  let launchControl = null;
  let data = window.ATLAS_ISSUES;
  let ledgerHandle = null;
  let editId = null;
  let saving = false;

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function button(label, onClick, className) {
    const node = el("button", label, className);
    node.type = "button";
    node.addEventListener("click", onClick);
    return node;
  }

  function link(label, href) {
    const node = el("a", label);
    node.href = href;
    return node;
  }

  function reference(value) {
    const text = value.trim();
    if (/^https:\/\//i.test(text) && !/\s/.test(text)) {
      try {
        const url = new URL(text);
        if (url.protocol === "https:" && !url.username && !url.password) {
          const anchor = link(text, url.href);
          anchor.target = "_blank";
          anchor.rel = "noopener noreferrer";
          return anchor;
        }
      } catch { /* An incomplete reference remains readable as plain text. */ }
    }
    const [path, ...fragment] = text.split("#");
    const parts = path.split("/");
    const safePart = part => part !== "." && part !== ".." && /^[\p{L}\p{N}_. ()+-]+$/u.test(part);
    if (parts.length && parts.every(safePart) && /\.[a-z0-9]{1,10}$/i.test(path)) {
      const href = (window.ATLAS_PROJECT_BASE || "./") + parts.map(encodeURIComponent).join("/");
      return link(text, href + (fragment.length ? "#" + encodeURIComponent(fragment.join("#")) : ""));
    }
    return document.createTextNode(text);
  }

  function checkLedger(value) {
    const isObject = obj => obj && typeof obj === "object" && !Array.isArray(obj);
    const nonblank = str => typeof str === "string" && str.trim().length > 0;
    if (!isObject(value) || value.version !== 1 || !isObject(value.nodes) || !Array.isArray(value.issues)) {
      throw new Error("台账缺少有效的版本、节点或问题列表。");
    }
    for (const [id, title] of Object.entries(value.nodes)) {
      if (!nonblank(id) || !nonblank(title)) throw new Error("台账含有无效的节点。");
    }
    const seen = new Set();
    for (const item of value.issues) {
      if (!isObject(item) || !["id", "title", "question", "source", "node"].every(key => nonblank(item[key])) ||
          !/^Q-(?:00[1-9]|0[1-9]\d|[1-9]\d{2,})$/.test(item.id) || seen.has(item.id) ||
          typeof item.next !== "string" ||
          typeof item.source_ref !== "string" || !Array.isArray(item.history) || !item.history.length) {
        throw new Error("台账含有格式无效或编号重复的问题。");
      }
      seen.add(item.id);
      for (const event of item.history) {
        const d = typeof event?.date === "string" ? new Date(event.date + "T12:00:00Z") : null;
        if (!isObject(event) || !d || !Number.isFinite(d.getTime()) || d.toISOString().slice(0, 10) !== event.date ||
            !statuses.includes(event.status) || !nonblank(event.note) || typeof event.evidence !== "string" ||
            (event.status === "已解决" && !nonblank(event.evidence))) throw new Error(item.id + " 的进展记录无效。");
      }
    }
  }


  function loadDataset(raw) {
    const value = raw.issues_ledger ?? (raw === initialAtlas ? initialLedger : undefined) ??
      {version:1, nodes:{}, issues:[]};
    checkLedger(value);
    const nodeIds = new Set((raw.nodes || []).map(node => node.id));
    if (value.issues.some(issue => !nodeIds.has(issue.node))) {
      throw new Error("台账中的关联节点未出现在本图中。");
    }
    ledgerHandle = null;
    activeAtlas = raw;
    raw.issues_ledger = value;
    data = window.ATLAS_ISSUES = value;
    window.dispatchEvent(new Event("issue-ledger-loaded"));
  }

  function last(item) { return item.history[item.history.length - 1]; }

  function statusLabel(value) {
    const colors = {"待讨论": "exploring", "待验证": "exploring", "处理中": "active",
      "待复核": "active", "已解决": "locked", "已搁置": "folded"};
    return el("span", value, "status-pill " + colors[value]);
  }

  function replaceHash(value) {
    history.replaceState(null, "", "#" + value);
  }

  function ownsDrawer() { return Boolean(view.mode); }

  function leave() {
    if (!ownsDrawer()) return;
    if (view.mode === "issue") window.ResearchIssueCanvas?.select(null);
    view.mode = "";
    view.selected = "";
    drawer.classList.remove("issue-focus");
    if (/^#issues?(?:=|$)/.test(location.hash)) replaceHash("");
  }

  function atlasNodeTitle(id) {
    return AtlasApp.getState().data.nodes.find(n => n.id === id)?.title || data?.nodes[id] || id;
  }

  function useNativeDrawer(parent, mode) {
    const state = AtlasApp.getState();
    if (!ownsDrawer()) launchControl = document.activeElement;
    if (state.view !== "territory") AtlasApp.switchView("territory");
    const nativeParent = state.data.nodes.find(n => n.id === parent);
    AtlasApp.openFocus(nativeParent?.id || state.selectedNodeId || state.data.nodes[0]?.id);
    view.mode = mode;
    drawer.classList.add("issue-focus");
  }

  function shell(kicker, title, status) {
    const bar = el("div", undefined, "fd-topbar");
    const meta = el("div", undefined, "fd-meta-left");
    meta.append(el("strong", kicker, "mono"));
    if (status) meta.append(statusLabel(status));
    const close = button("✕", () => {
      AtlasApp.closeFocus();
      if (launchControl?.isConnected) launchControl.focus({preventScroll: true});
    }, "fd-close");
    close.setAttribute("aria-label", "关闭问题抽屉");
    bar.append(meta, close);
    const body = el("div", undefined, "fd-body");
    const heading = el("h2", title, "fd-title");
    heading.tabIndex = -1;
    body.append(heading);
    inner.replaceChildren(bar, body);
    heading.focus({preventScroll: true});
    return body;
  }

  function section(name) {
    const block = el("section", undefined, "fd-section");
    const head = el("div", undefined, "fd-sec-head");
    head.append(el("h3", name, "fd-sec-title"));
    block.append(head);
    return block;
  }

  function parentButton(id) {
    return button(atlasNodeTitle(id), () => {
      if (AtlasApp.getState().data.nodes.some(n => n.id === id)) {
        AtlasApp.openFocus(id);
        replaceHash("node=" + encodeURIComponent(id));
      } else {
        openList(id);
      }
    }, "issue-parent-link node-link-pill");
  }

  function showDetail(item) {
    const body = shell(item.id, item.title, last(item).status);
    body.append(parentButton(item.node), el("p", item.question, "fd-summary"));
    const next = el("div", undefined, "callout-box next-box");
    next.append(el("div", "下一步验证", "callout-label"), el("p", item.next || "待补充", "fd-summary"));
    const source = section("讨论来源");
    source.append(el("p", item.source, "issue-source"));
    if (item.source_ref) source.append(reference(item.source_ref));
    const actions = el("div", undefined, "issue-actions");
    actions.append(button("记进展", () => openEditor(item), "btn-dispatch"),
      button("复制讨论摘要", event => copySummary(item, event.currentTarget), "btn-dispatch"),
      button("返回清单", () => openList(view.node, true), "btn-quiet"));
    const progress = section("进展记录");
    const list = el("ol", undefined, "issue-history");
    [...item.history].reverse().forEach(event => {
      const entry = el("li", undefined, "detail-card");
      const top = el("div", undefined, "dc-top");
      const date = el("time", event.date, "mono");
      date.dateTime = event.date;
      top.append(date, statusLabel(event.status));
      entry.append(top, el("p", event.note, "quote-well"));
      if (event.evidence) {
        const proof = el("p", "证据　", "issue-evidence");
        proof.append(reference(event.evidence)); entry.append(proof);
      }
      list.append(entry);
    });
    progress.append(list);
    body.append(next, actions, source, progress);
    const notice = el("p", "", "issue-help");
    notice.id = "issue-notice";
    notice.setAttribute("role","status");
    body.append(notice);
  }

  function openIssue(id) {
    const item = data?.issues.find(issue => issue.id === id);
    if (!item) {
      openList();
      if (data) $("list-count").textContent = "找不到问题 " + id;
      return;
    }
    useNativeDrawer(item.node, "issue");
    view.selected = id;
    replaceHash("issue=" + encodeURIComponent(id));
    showDetail(item);
    window.ResearchIssueCanvas?.reveal(id);
    // An initial deep link or view switch schedules a native viewport fit in the next frame.
    requestAnimationFrame(() => {
      if (view.selected === id && ownsDrawer()) window.ResearchIssueCanvas?.reveal(id);
    });
  }

  function addForNode(id) {
    openEditor(null, id || "");
  }

  function matchesQuery(item) {
    const all = [item.id, item.title, item.question, item.source, item.source_ref, item.next,
      item.node, atlasNodeTitle(item.node), ...item.history.flatMap(h => [h.date, h.status, h.note, h.evidence])];
    return !view.search || all.join(" ").toLocaleLowerCase().includes(view.search.toLocaleLowerCase());
  }

  function updateResults() {
    const scoped = data.issues.filter(item => (!view.node || item.node === view.node) && matchesQuery(item));
    for (const opt of $("status-filter").options) {
      const count = opt.value ? scoped.filter(item => last(item).status === opt.value).length : scoped.length;
      opt.text = (opt.value || "全部状态") + " · " + count;
    }
    const shown = scoped.filter(item => !view.status || last(item).status === view.status);
    $("list-count").textContent = shown.length ? "共 " + shown.length + " 个问题" : "当前范围内没有匹配的问题。";
    const groups = new Map();
    for (const item of shown) {
      if (!groups.has(item.node)) groups.set(item.node, []);
      groups.get(item.node).push(item);
    }
    const results = $("list-results");
    results.replaceChildren();
    for (const [id, items] of groups) {
      const group = el("section", undefined, "issue-list-group");
      if (!view.node) group.append(el("h3", atlasNodeTitle(id), "fd-sec-title"));
      const list = el("div", undefined, "stack-list");
      for (const item of items) {
        const row = button("", () => openIssue(item.id), "issue-list-row detail-card");
        row.dataset.issue = item.id;
        const top = el("div", undefined, "dc-top");
        top.append(el("span", item.id, "mono"), statusLabel(last(item).status));
        row.append(top, el("strong", item.title));
        list.append(row);
      }
      group.append(list); results.append(group);
    }
  }

  function openList(parent = "", keepFilters = false) {
    useNativeDrawer(parent, "list");
    view.node = parent || "";
    if (!keepFilters) { view.status = ""; view.search = ""; }
    replaceHash("issues" + (view.node ? "=" + encodeURIComponent(view.node) : ""));
    const body = shell("科研问题", "问题清单");
    if (!data) {
      body.append(el("p", "无法加载问题台账。请检查 issues.json 的版本与格式。", "fd-summary"));
      return;
    }
    if (view.node) body.append(parentButton(view.node));
    const actions = el("div", undefined, "issue-actions");
    actions.append(button("＋ 记录问题", () => addForNode(view.node), "btn-dispatch"));
    if (view.node) actions.append(button("查看全部节点", () => openList(), "btn-quiet"));
    const filters = el("div", undefined, "issue-search-row");
    const query = el("input"); query.type = "search"; query.id = "issue-search";
    query.placeholder = "搜索问题、节点或进展"; query.value = view.search;
    query.setAttribute("aria-label", query.placeholder);
    query.addEventListener("input", () => { view.search = query.value.trim(); updateResults(); });
    const filter = el("select"); filter.id = "issue-status-filter"; filter.setAttribute("aria-label", "筛选问题状态");
    for (const val of ["", ...statuses]) filter.add(new Option(val, val));
    filter.value = view.status;
    filter.addEventListener("change", () => { view.status = filter.value; updateResults(); });
    const count = el("p", "", "issue-help"); count.id = "issue-list-count"; count.setAttribute("role","status");
    const results = el("div"); results.id = "issue-list-results";
    filters.append(query, filter);
    body.append(actions, filters, count, results);
    updateResults();
  }

  async function copySummary(item, trigger) {
    const history = item.history.slice(-3).map(h =>
      h.date + " · " + h.status + "　" + h.note + (h.evidence ? "\n证据　" + h.evidence : ""));
    const lines = [item.id + "　" + item.title, "关联步骤　" + item.node + " · " + atlasNodeTitle(item.node),
      "讨论疑问　" + item.question, "来源　" + item.source + (item.source_ref ? " · " + item.source_ref : ""),
      "最近进展", ...history, "下一步　" + (item.next || "待补充")];
    const text = lines.join("\n");
    try {
      await navigator.clipboard.writeText(text);
      $("notice").textContent = "已复制 " + item.id + " 的讨论摘要。";
      trigger.textContent = "已复制摘要";
      setTimeout(() => { trigger.textContent = "复制讨论摘要"; }, 1800);
    } catch {
      $("summary-copy").value = text;
      $("copy-dialog").showModal();
      $("summary-copy").focus();
      $("summary-copy").select();
    }
  }

  function formField(name, label, kind, options = {}) {
    const wrap = el("div", undefined, "field");
    const caption = el("label", label);
    caption.htmlFor = "issue-field-" + name;
    const input = el(kind);
    input.name = name;
    input.id = caption.htmlFor;
    input.required = Boolean(options.required);
    if (options.placeholder) input.placeholder = options.placeholder;
    if (options.choices) {
      for (const [value, text] of options.choices) input.add(new Option(text, value));
    }
    if (options.value !== undefined) input.value = options.value;
    wrap.append(caption, input);
    $("edit-fields").append(wrap);
    return input;
  }

  function openEditor(item, parent = "") {
    if (!data) { openList(); return; }
    const field = formField;
    editId = item?.id || "";
    $("editor-title").textContent = item ? "记录进展 · " + item.id : "记录讨论问题";
    $("edit-fields").replaceChildren();
    $("save-message").textContent = "";
    if (!item) {
      const nodes = AtlasApp.getState().data.nodes.map(n => [n.id, n.title + " · " + n.id]);
      field("node", "关联研究步骤", "select",
        {required:true, choices:[["", "选择研究步骤"], ...nodes], value:parent});
      field("title", "问题标题", "input", {required: true, placeholder: "哪一步或哪项结论需要复查？"});
      field("question", "具体疑问", "textarea", {required: true, placeholder: "记录被质疑的结果、讨论原话或待区分的解释"});
      field("source", "讨论来源", "input", {required: true, placeholder: "如方法复盘会议记录"});
      field("source_ref", "来源位置（可选）", "input", {placeholder: "项目内相对路径、链接或记录位置"});
    }
    const status = field("status", "当前状态", "select", {choices: statuses.map(s => [s, s]), value: item ? last(item).status : "待讨论"});
    field("note", item ? "本次进展及判断依据" : "首次记录（可选）", "textarea", {required: Boolean(item)});
    const proof = field("evidence", "验证证据", "input", {placeholder: "可复查的实验记录、文件位置、数据或链接"});
    function setEvidence() {
      proof.required = status.value === "已解决";
      proof.labels[0].textContent = proof.required ? "关闭证据（必填）" : "验证证据（可选）";
    }
    setEvidence(); status.addEventListener("change", setEvidence);
    field("next", "下一步验证或处理", "textarea", {value: item?.next || ""});
    const direct = typeof window.showSaveFilePicker === "function";
    $("save").hidden = !direct;
    $("download").classList.toggle("primary", !direct);
    $("save-help").textContent = direct
      ? "首次保存时请选择本图的 issues.json。下载也可取得完整台账。"
      : "下载完整台账并保存为项目中的 issues.json。重新生成地图后，修改会随 HTML 离线携带。";
    $("editor").showModal();
  }

  function draft() {
    if (!$("edit-form").reportValidity()) return null;
    const fields = Object.fromEntries(new FormData($("edit-form")).entries());
    Object.keys(fields).forEach(k => { fields[k] = fields[k].trim(); });
    if (!editId && !Object.hasOwn(data.nodes, fields.node) && !fields.node_title) {
      fields.node_title = atlasNodeTitle(fields.node);
    }
    if (!editId && !fields.note) delete fields.note;
    const required = editId ? ["note"] : ["node", "title", "question", "source"];
    if (Object.hasOwn(fields, "node_title")) required.push("node_title");
    if (fields.status === "已解决") required.push("evidence");
    if (required.some(key => !fields[key])) throw new Error("请补齐必填字段，空白内容无法保存。");
    return fields;
  }

  function nextRevision(fields) {
    const value = JSON.parse(JSON.stringify(data));
    let issue = value.issues.find(candidate => candidate.id === editId);
    if (!editId) {
      const max = value.issues.reduce((n, q) => Math.max(n, Number(q.id.slice(2))), 0);
      if (!Number.isSafeInteger(max + 1)) throw new Error("问题编号超出浏览器可安全处理的范围。");
      const id = "Q-" + String(max + 1).padStart(3, "0");
      if (fields.node_title) value.nodes = {...value.nodes, [fields.node]:fields.node_title};
      issue = {id, node: fields.node, title: fields.title, question: fields.question, source: fields.source,
        source_ref: fields.source_ref || "", next: fields.next, history: []};
      value.issues.push(issue);
    }
    if (!issue) throw new Error("未找到待更新的问题。请刷新查看台账。");
    issue.next = fields.next;
    const today = new Date();
    const day = [today.getFullYear(), String(today.getMonth() + 1).padStart(2, "0"), String(today.getDate()).padStart(2, "0")].join("-");
    issue.history.push({date: day, status: fields.status, note: fields.note || fields.question, evidence: fields.evidence || ""});
    checkLedger(value);
    return {value, issue};
  }


  function serialize(value) {
    return JSON.stringify(value, null, 2) + "\n";
  }

  // Object key order does not change a ledger revision. Array order records history.
  function comparable(value) {
    return JSON.stringify(value, (_key, item) => item && typeof item === "object" && !Array.isArray(item)
      ? Object.fromEntries(Object.keys(item).sort().map(key => [key,item[key]])) : item);
  }

  async function writeLedger(handle, revision, allowNewFile) {
    const conflict = "磁盘台账和当前页面不同。请保留草稿，核对文件并用最新台账重新生成地图。";
    const before = await (await handle.getFile()).text();
    if (before ? comparable(JSON.parse(before.replace(/^\uFEFF/, ""))) !== comparable(data) : !allowNewFile) {
      throw new Error(conflict);
    }
    const stream = await handle.createWritable({mode:"exclusive"});
    try {
      await stream.write(serialize(revision));
      if (await (await handle.getFile()).text() !== before) throw new Error(conflict);
      await stream.close();
    } catch (error) {
      try { await stream.abort(); } catch { /* A failed close may already release the writer. */ }
      throw error;
    }
  }

  function acceptRevision(value, issue, message) {
    data = window.ATLAS_ISSUES = value;
    activeAtlas.issues_ledger = value;
    AtlasApp.getState().data.issues_ledger = value;
    $("editor").close();
    window.dispatchEvent(new Event("issue-ledger-changed"));
    openIssue(issue.id);
    $("notice").textContent = message;
  }

  async function save(event) {
    event.preventDefault();
    if (saving) return;
    if (typeof window.showSaveFilePicker !== "function") return download();
    $("save-message").textContent = "";
    try {
      const fields = draft();
      if (!fields) return;
      const {value, issue} = nextRevision(fields);
      saving = true;
      for (const id of ["save","cancel-editor","download"]) $(id).disabled = true;
      const newSelection = !ledgerHandle;
      if (newSelection) {
        ledgerHandle = await window.showSaveFilePicker({suggestedName:"issues.json", id:"research-map-issues",
          types:[{description:"研究问题台账",accept:{"application/json":[".json"]}}]});
      }
      const write = () => writeLedger(ledgerHandle,value,newSelection);
      if (navigator.locks) await navigator.locks.request("research-map-issues",write);
      else await write();
      acceptRevision(value,issue,issue.id + " 已写入 " + ledgerHandle.name + "。重新生成地图可更新离线快照。");
    } catch (error) {
      ledgerHandle = null;
      $("save-message").textContent = error.name === "AbortError" ? "已取消保存，草稿仍在。"
        : "未确认保存。" + (error.message || String(error));
    } finally {
      saving = false;
      for (const id of ["save","cancel-editor","download"]) $(id).disabled = false;
    }
  }

  function download() {
    try {
      const fields = draft();
      if (!fields) return;
      const {value,issue} = nextRevision(fields);
      const url = URL.createObjectURL(new Blob([serialize(value)],{type:"application/json;charset=utf-8"}));
      const anchor = link("下载",url);
      anchor.download = "issues.json";
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      setTimeout(() => URL.revokeObjectURL(url),2000);
      acceptRevision(value,issue,"已生成 " + issue.id + " 的新版台账。请将下载文件保存为项目中的 issues.json，再刷新离线快照。");
    } catch (error) {
      $("save-message").textContent = error.message || String(error);
    }
  }

  try { checkLedger(data); } catch { data = null; }
  $("edit-form").addEventListener("submit", save);
  $("editor").addEventListener("cancel", event => { if (saving) event.preventDefault(); });
  $("cancel-editor").addEventListener("click", () => $("editor").close());
  $("close-copy").addEventListener("click", () => $("copy-dialog").close());
  $("download").addEventListener("click", download);
  for (const modal of [$("editor"), $("copy-dialog")]) {
    modal.addEventListener("keydown", event => event.stopPropagation());
  }
  window.addEventListener("issue-ledger-changed", () => {
    const next = window.ATLAS_ISSUES;
    checkLedger(next);
    data = next;
    if (view.mode === "list") updateResults();
    else if (view.mode === "issue") {
      const item = data.issues.find(record => record.id === view.selected);
      if (item) showDetail(item); else openList(view.node, true);
    }
  });
  window.ResearchIssues = {openIssue, openList, addForNode, leave, ownsDrawer, loadDataset};
})();
