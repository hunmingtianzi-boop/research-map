/* Optional authored short titles affect the overview only. */
(() => {
  "use strict";
  function label(record, prefix) {
    const short = typeof record.short_title === "string" && record.short_title.trim();
    if (short) return short;
    const title = String(record.title || record.id || "").trim();
    const tail = record.id && title.startsWith(record.id) ? title.slice(record.id.length) : "";
    const clean = /^[\s·：:、]/u.test(tail) ? tail.replace(/^[\s·：:、]+/u, "") : title;
    return clean.replace(prefix, "").trim() || title;
  }
  window.ResearchOverviewLabels = {
    node: node => label(node, /^(?:(?:BP-|WP|P\d|S\d)[\w.′–/-]*\s*(?:\/\s*)?)+\s*·\s*/u),
    issue: issue => label(issue, /^Q-\d+\s*(?:[·：:、]\s*|\s+)/u),
    territory: territory => label(territory, /^\d+(?:\.\s+|[、．]\s*)/u),
  };
})();
