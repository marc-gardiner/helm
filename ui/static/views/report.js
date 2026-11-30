// One report: header strip, body (server-rendered, escaped), Figures with live check status,
// drift, and the share checks. Reached by #/report/<id>; not in the nav.
// The UI never edits a report and computes no numbers: "live" is what the row's Check printed.
import { api, clear, codeText, el, errorBox, href, post, setTrustedHtml, statusBadge, tierBadge, when } from "../lib.js";
import { configMoved } from "./home.js";

export const nav = null;
export const navUnder = "reports";
export const notFound = { noun: "report", where: "in the output folder", back: ["reports", "Browse reports"] };

const BAD = ["wrong", "refused", "error", "duplicate"];
let timer = null;

const apiPath = id => id.split("/").map(encodeURIComponent).join("/");

export async function render(main, args, app) {
  if (timer) { clearTimeout(timer); timer = null; }
  const id = args.join("/");
  if (!id) { clear(main, el("p", "No report named. ", el("a", { href: "#/reports" }, "Browse reports"))); return; }
  const [rep, chk] = await Promise.all([api(`/api/reports/${apiPath(id)}`), api(`/api/checks/${apiPath(id)}`)]);
  if (configMoved(app, chk.real_data)) return;
  const root = el("article.report-view");
  clear(main, root);

  if (rep.error) root.append(el("div.error.file-error", rep.error));
  if (rep.tier === "private") {
    root.append(el("div.private-band", "Private tier — for you only. No share action is offered for this report."));
  }
  if (rep.is_report && !rep.config_matches) {
    root.append(el("div.other-config",
      el("span.badge.other-config-badge", "built with another config"),
      ` This report says Config: ${rep.config || "(none)"}. Its Checks are not re-run with the config in force.`));
  }
  root.append(el("h1", rep.title), headerStrip(rep));

  const body = el("div.report-body");
  setTrustedHtml(body, rep.html);
  body.addEventListener("click", anchorClick(body));
  root.append(body);
  if (rep.has_mermaid) drawDiagrams(body);

  const checksBox = el("section.checks");
  root.append(checksBox);
  let shown = "";
  const draw = c => { shown = JSON.stringify(c); clear(checksBox, ...figures(rep, c), drift(c.drift), share(rep, c, draw)); };
  draw(chk);

  const poll = async () => {
    timer = null;
    if (!root.isConnected) return;
    try {
      const c = await api(`/api/checks/${apiPath(id)}`);
      if (JSON.stringify(c) !== shown) draw(c);  // unchanged: leave the section (and a Copy box) alone
      schedule(c);
    } catch (e) { /* keep */ }
  };
  // Poll fast while a check is queued or running; slowly while a share pass allows Copy, so an
  // edit to the file (or the config) turns Copy off on this open page without a reload.
  const copyable = c => c.share && ["leads", "manager"].some(a => c.share[a] && c.share[a].copy_allowed);
  const schedule = c => {
    if (!root.isConnected) return;
    if (["queued", "checking"].includes(c.claims.state)) timer = setTimeout(poll, 1500);
    else if (copyable(c)) timer = setTimeout(poll, 4000);
  };
  schedule(chk);
  checksBox.addEventListener("recheck", () => { if (!timer) timer = setTimeout(poll, 300); });
}

function headerStrip(rep) {
  const strip = el("div.header-strip");
  if (rep.is_report) {
    strip.append(
      el(`span.badge.${rep.config_matches ? "config" : "other-config-badge"}`,
        { title: rep.config_matches ? "The config in force" : "Not the config in force" }, `Config: ${rep.config || "none"}`),
      el("span", `As of ${rep.as_of || "—"}`),
      tierBadge(rep.tier));
  } else {
    strip.append(el("span.badge.no-header", { title: "No Config: or Tier: line: not a Helm report header" }, "no header"));
  }
  add(strip,
    rep.skill !== "unmatched" ? el("span.muted", "Skill: ", el("strong", rep.skill)) : el("span.muted", "Skill: unmatched"),
    rep.pillar ? el("span.muted", `Pillar ${rep.pillar}`) : null,
    el("span.muted", `Modified ${when(rep.modified)}`),
    el("span.muted.small", rep.id));
  const box = el("div.header-box", strip);
  if (rep.sources && rep.sources.length) {
    box.append(el("div.chips", el("span.muted", "Sources: "),
      rep.sources.map(k => el("a.chip", { href: href("sources", k), title: "Open in Sources" }, k))));
  }
  return box;
}

// -- Figures with live status --

function figures(rep, chk) {
  const c = chk.claims;
  const out = [el("h2", "Figures")];
  if (!rep.figures_found) {
    out.push(el("p.muted", "No Figures table - nothing to check."));
    return out;
  }
  const bar = el("div.toolbar", claimsSummary(c),
    el("span.muted", c.checked_at ? `Last checked ${when(c.checked_at)}` : "Never checked"));
  if (c.state !== "other config") {
    const btn = el("button", { type: "button" }, chk.auto_checks ? "Re-check" : "Re-check now");
    btn.disabled = ["queued", "checking"].includes(c.state);
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      try {
        await post(`/api/recheck/${apiPath(rep.id)}`);
        btn.textContent = "checking…";
        btn.closest("section").dispatchEvent(new Event("recheck"));
      } catch (e) { btn.after(errorBox(e)); }
    });
    bar.append(btn);
  }
  if (c.message) bar.append(el("span.muted", c.message));
  out.push(bar);

  const resultsFor = matchRows(c.rows || []);
  const old = !!c.stale;  // these results are from an earlier version of the file or config
  const busy = ["queued", "checking"].includes(c.state);
  const t = el("table.figures");
  t.append(el("thead", el("tr", ["Fact id", "Figure", "Value", "Source", "Check", "Live", "Status"].map(h => el("th", h)))));
  const tb = el("tbody");
  for (const f of rep.figures) {
    const results = resultsFor(f);
    const live = results.find(r => r.live !== null && r.live !== undefined);
    const bad = !old && results.some(r => BAD.includes(r.status));
    const statusCell = el("td");
    if (busy) statusCell.append(el("span.badge.status-checking", "checking…"), " ");
    if (!results.length && !busy) {
      statusCell.append(el("span.muted", c.state === "other config" ? "not re-run" : old ? "not checked" : "—"));
    }
    const shown = old ? el("span.stale-result", { title: "From a check of an earlier version of this file or config" }) : statusCell;
    for (const r of results) {
      const b = statusBadge(r.status);
      if (r.detail) b.title = r.detail;
      shown.append(b, " ");
      if (r.detail && r.status !== "unchecked") shown.append(el("div.muted.small", r.detail));
    }
    if (old && results.length) statusCell.append(shown, el("span.badge.status-stale", "stale"));
    tb.append(el(`tr${bad ? ".row-bad" : ""}${old && results.length ? ".row-stale" : ""}`,
      el("td", f.fact_id ? el("a", { href: href("fact", f.fact_id), title: "This fact across reports" }, el("code", f.fact_id)) : ""),
      el("td", f.figure || ""),
      el("td", f.value || ""),
      el("td", codeText(f.source || "")),
      el("td", f.check ? el("code.small", f.check) : el("span.muted", "none")),
      el("td", live ? el(old ? "span.stale-result" : "span",
        { title: c.checked_at ? `Checked ${when(c.checked_at)}${old ? ", an earlier version (stale)" : ""}` : "" }, live.live)
        : el("span.muted", "—")),
      statusCell));
  }
  t.append(tb);
  out.push(t);
  if (c.problems && c.problems.length) out.push(el("ul.problems", c.problems.map(p => el("li", p))));
  if (rep.figures_html) {
    const d = el("details", el("summary", "Figures section as written"));
    const box = el("div.report-body");
    setTrustedHtml(box, rep.figures_html);
    d.append(box);
    out.push(d);
  }
  return out;
}

// Results of a check, matched to the Figures rows by fact id and value (not by line number: a
// row added or moved since the check must not borrow another row's result). A row's results
// (a duplicate note and its own status) stay together; equal rows take them in order.
function matchRows(rows) {
  const groups = [];
  let last = null;
  for (const r of rows) {
    if (last && last.line === r.line) last.items.push(r);
    else { last = { line: r.line, items: [r] }; groups.push(last); }
  }
  const queue = {};
  const key = r => JSON.stringify([r.fact_id || "", String(r.value || "").trim()]);
  for (const g of groups) (queue[key(g.items[0])] = queue[key(g.items[0])] || []).push(g.items);
  return f => (queue[key(f)] || []).shift() || [];
}

function claimsSummary(c) {
  switch (c.state) {
    case "queued": case "checking": return el("span.badge.status-checking", "checking…");
    case "other config": return el("span.badge.other-config-badge", "built with another config");
    case "not checked": return el("span.badge", "not checked");
    default:
      return el("span", statusBadge(c.result === "failing" ? "failing" : "ok"), " ", el("span.muted", countsText(c.counts)),
        c.stale ? el("span.badge.status-stale", { title: "The report or config changed since this check" }, " stale") : null);
  }
}

// "All 18 figures match", "25 figures: 24 match, 1 wrong", "18 match, 2 have no Check": the
// badge says ok or failing; this says how many, in words (not "ok 18 ok").
export function countsText(counts) {
  const n = counts || {};
  const ok = n.ok || 0, unchecked = n.unchecked || 0;
  const bad = BAD.filter(k => n[k]).map(k => `${n[k]} ${k}`);
  const total = ok + unchecked + BAD.reduce((t, k) => t + (n[k] || 0), 0);
  const many = k => `${k} figure${k === 1 ? "" : "s"}`;
  const noCheck = unchecked ? `${unchecked} ${unchecked === 1 ? "has" : "have"} no Check` : "";
  if (!total) return "no figures";
  if (!bad.length && !unchecked) return `All ${many(ok)} match`;
  if (!bad.length) return ok ? `${ok} match, ${noCheck}` : `${many(unchecked)}, none with a Check`;
  return `${many(total)}: ` + [ok ? `${ok} match` : "", ...bad, noCheck].filter(Boolean).join(", ");
}

// -- drift --

function drift(d) {
  const box = el("div.drift-line");
  if (!d || !d.result) return clear(box, el("span.muted", "Drift: not worked out."));
  const n = (d.contradictions || []).length, m = (d.changes || []).length;
  box.append(el("strong", "Drift: "),
    n ? el("span.badge.status-CONTRADICTION", `${n} CONTRADICTION`) : statusBadge(d.result === "failing" ? "failing" : "ok"),
    " ", m ? el("span.badge.status-CHANGED", `${m} CHANGED`) : el("span.muted", "no changes"),
    el("span.muted", ` (compared with every report in output_dir, ${when(d.checked_at)})`));
  const items = [];
  for (const c of d.contradictions || []) items.push(driftItem("CONTRADICTION", c, "this report says"));
  for (const c of d.changes || []) items.push(driftItem("CHANGED", c, "now"));
  for (const p of d.problems || []) items.push(el("li", statusBadge("error"), " ", p));
  if (items.length) box.append(el("ul", items));
  return box;
}

function driftItem(word, c, says) {
  return el("li", el(`span.badge.status-${word}`, word), " ",
    el("a", { href: href("fact", c.fact_id) }, el("code", c.fact_id)),
    `: ${says} ${c.value}, `,
    el("a", { href: href("report", ...c.earlier_id.split("/")) }, c.earlier_id),
    ` says ${c.earlier_value} (as of ${c.earlier_as_of || "unknown"})`);
}

// -- share --

function share(rep, chk, redraw) {
  const box = el("section.share", el("h2", "Share"));
  const s = chk.share;
  if (!s.offered) { box.append(el("p.muted", s.reason)); return box; }
  box.append(el("p.muted", "Runs share-check.py for the audience. The UI never edits the report; ",
    "Copy Markdown is enabled only while the file is the version that passed."));
  for (const audience of ["leads", "manager"]) {
    const res = s[audience];
    const row = el("div.share-row");
    const check = el("button", { type: "button" }, `Check for ${audience}`);
    check.addEventListener("click", async () => {
      check.disabled = true; check.textContent = "checking…";
      try {
        s[audience] = await post(`/api/share/${apiPath(rep.id)}`, { audience });
        redraw(chk);  // draws a new share section: tell the (still attached) checks section to start watching
        const section = document.querySelector("section.checks");
        if (section) section.dispatchEvent(new Event("recheck"));
      }
      catch (e) { check.disabled = false; check.textContent = `Check for ${audience}`; row.append(errorBox(e)); }
    });
    const copy = el("button", { type: "button" }, "Copy Markdown");
    copy.disabled = !(res && res.copy_allowed);
    copy.title = copy.disabled ? "Needs a passing check on this version of the file" : `Copy the version that passed for the ${audience}`;
    copy.addEventListener("click", async () => {
      try {
        const t = await api(`/api/share-text/${apiPath(rep.id)}?audience=${audience}`);
        copy.textContent = await copyText(t.markdown, row) ? "Copied" : "Select the text below and press Ctrl+C";
      } catch (e) { row.append(errorBox(e)); }
    });
    row.append(check, " ", copy, " ");
    if (res) {
      add(row, res.passed ? el("span.badge.status-pass", `safe for the ${audience}`) : el("span.badge.status-fail", "not safe to share"),
        el("span.muted", ` checked ${when(res.checked_at)}`),
        res.current ? null : el("span.badge.status-stale", res.changed === "config" ? " config changed since" : " file changed since"));
      if (res.reasons && res.reasons.length) row.append(el("ul.reasons", res.reasons.map(r => el("li", r))));
      if (res.leak_output && res.leak_output.length) row.append(el("pre.small", res.leak_output.join("\n")));
    }
    box.append(row);
  }
  return box;
}

// Node.append() writes null as the text "null"; this skips it, as el() does.
function add(node, ...kids) {
  for (const k of kids) if (k !== null && k !== undefined && k !== false) node.append(k);
  return node;
}

// True when the text reached the clipboard; false when it fell back to a selected text box.
async function copyText(text, near) {
  try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* fall back below */ }
  const ta = el("textarea.copy-fallback", { rows: 8, readonly: true, "aria-label": "Report Markdown: select it and copy" });
  ta.value = text;
  near.append(ta);
  ta.select();
  return false;
}

// -- in-page anchors and diagrams --

function anchorClick(body) {
  return e => {
    const a = e.target.closest("a[href^='#']");
    if (!a || a.getAttribute("href").startsWith("#/")) return;
    e.preventDefault();
    const target = body.querySelector(`#h-${CSS.escape(a.getAttribute("href").slice(1))}`);
    if (target) target.scrollIntoView({ behavior: "smooth" });
  };
}

let mermaidReady = null;

function loadMermaid() {
  if (!mermaidReady) {
    mermaidReady = new Promise((resolve, reject) => {
      if (window.mermaid) return resolve(window.mermaid);
      const s = document.createElement("script"); // classic script: the IIFE build sets globalThis.mermaid
      s.src = "/static/vendor/mermaid.min.js";
      s.onload = () => (window.mermaid ? resolve(window.mermaid) : reject(new Error("mermaid did not load")));
      s.onerror = () => reject(new Error("mermaid.min.js could not be loaded"));
      document.head.append(s);
    }).then(m => {
      // htmlLabels off: labels are SVG text, so report text can't put HTML (an <img> calling this
      // server) into the page through a diagram (security #6). <br/> still breaks a label's lines.
      m.initialize({ startOnLoad: false, securityLevel: "strict", suppressErrorRendering: true,
        theme: "default", htmlLabels: false, flowchart: { htmlLabels: false } });  // reports colour nodes for a light page; the box stays light in dark mode
      return m;
    });
    mermaidReady.catch(() => { mermaidReady = null; });
  }
  return mermaidReady;
}

async function drawDiagrams(body) {
  const nodes = [...body.querySelectorAll("pre.mermaid")];
  if (!nodes.length) return;
  const sources = nodes.map(n => n.textContent);
  let m;
  try { m = await loadMermaid(); } catch (e) { nodes.forEach((n, i) => asCode(n, sources[i], e)); return; }
  for (const [i, node] of nodes.entries()) {
    try {
      await m.run({ nodes: [node] });
      if (!node.querySelector("svg")) throw new Error("no diagram was drawn");
    } catch (e) {
      asCode(node, sources[i], e);
    }
  }
}

function asCode(node, source, err) {
  node.replaceWith(el("div.mermaid-failed",
    el("p.muted", `This diagram could not be drawn (${err && err.message ? err.message : err}); shown as code.`),
    el("pre", el("code", source))));
}
