// Reports browser: every Markdown file in output_dir. Reports (a header with Config: or Tier:)
// in a table with their claims and drift status; other Markdown under "Other files", collapsed.
// Filters by skill, tier and pillar. Nothing here computes a number: the counts are the server's.
import { api, clear, el, href, statusBadge, tierBadge, when } from "../lib.js";
import { configMoved } from "./home.js";

export const nav = { title: "Reports", order: 20 };

const filters = { skill: "", tier: "", pillar: "", q: "" };
let timer = null;

export async function render(main, _args, app) {
  if (timer) { clearTimeout(timer); timer = null; }
  const data = await api("/api/reports");
  if (configMoved(app, data.real_data)) return;
  const root = el("div.reports-view");
  const list = el("div");
  const options = (label, key, values) => el("label.filter", label + " ",
    el("select", { onchange: e => { filters[key] = e.target.value; draw(); } },
      el("option", { value: "" }, "all"),
      values.map(v => el("option", { value: v, selected: filters[key] === v }, v))));
  let current = data;
  const draw = () => clear(list, ...tables(current));
  clear(main, root);
  root.append(
    el("h1", "Reports"),
    el("p.muted", `Every .md under ${data.output_dir}. `,
      data.auto_checks ? "Test data: figures are re-checked in the background."
        : "Real data: nothing re-runs on page load; open a report and press Re-check."),
    el("div.toolbar",
      options("Skill", "skill", data.skills),
      options("Tier", "tier", data.tiers),
      data.pillars.length ? options("Pillar", "pillar", data.pillars) : null,
      el("input", { type: "search", placeholder: "Filter by title or file", value: filters.q,
        oninput: e => { filters.q = e.target.value.toLowerCase(); draw(); } })),
    list);
  draw();

  const poll = async () => {
    timer = null;
    if (!root.isConnected) return;
    try { current = await api("/api/reports"); draw(); } catch (e) { /* keep the last list */ }
    schedule();
  };
  const schedule = () => {
    const busy = current.files.some(f => f.claims && ["queued", "checking"].includes(f.claims.state));
    if (busy && root.isConnected) timer = setTimeout(poll, 3000);
  };
  schedule();
}

function keep(f) {
  if (filters.skill && f.skill !== filters.skill) return false;
  if (filters.tier && f.tier !== filters.tier) return false;
  if (filters.pillar && f.pillar !== filters.pillar) return false;
  if (filters.q && !(`${f.title} ${f.id}`.toLowerCase().includes(filters.q))) return false;
  return true;
}

function tables(data) {
  const files = data.files.filter(keep).sort((a, b) => (b.modified || "").localeCompare(a.modified || ""));
  const reports = files.filter(f => f.is_report);
  const others = files.filter(f => !f.is_report);
  const out = [];
  const filtered = filters.skill || filters.tier || filters.pillar || filters.q;
  if (reports.length) out.push(reportTable(reports));
  else if (!data.files.some(f => f.is_report)) {
    out.push(el("p.first-run", "No reports yet — run a skill from Skills (Run…) to get your first one. ",
      el("a", { href: href("skills") }, "Open Skills")));
  } else out.push(el("p.muted", filtered ? "No reports match the filter." : "No reports match."));
  out.push(el("details.other-files",
    el("summary", `Other files (${others.length}) — Markdown without a report header`),
    others.length ? otherTable(others) : el("p.muted", "None.")));
  return out;
}

function reportTable(rows) {
  const t = el("table.reports");
  t.append(el("thead", el("tr", ["Title", "Skill", "As of", "Tier", "Config", "Claims", "Drift", "Modified"]
    .map(h => el("th", h)))));
  const body = el("tbody");
  for (const f of rows) {
    const tr = el(`tr${f.tier === "private" ? ".row-private" : ""}`,
      el("td", el("a", { href: href("report", ...f.id.split("/")) }, f.title),
        f.folder ? el("div.muted.small", f.folder + "/") : null,
        f.error ? el("div.error.small", f.error) : null),
      el("td", skillCell(f)),
      el("td", f.as_of || el("span.muted", "—")),
      el("td", tierBadge(f.tier)),
      el("td", configCell(f)),
      el("td", claimsCell(f.claims)),
      el("td", driftCell(f.drift)),
      el("td.muted.small", when(f.modified)));
    body.append(tr);
  }
  t.append(body);
  return t;
}

function otherTable(rows) {
  const t = el("table.reports");
  t.append(el("thead", el("tr", ["File", "Skill", "Header", "Modified"].map(h => el("th", h)))));
  const body = el("tbody");
  for (const f of rows) {
    body.append(el("tr",
      el("td", el("a", { href: href("report", ...f.id.split("/")) }, f.title), el("div.muted.small", f.id)),
      el("td", skillCell(f)),
      el("td", el("span.badge.no-header", "no header")),
      el("td.muted.small", when(f.modified))));
  }
  t.append(body);
  return t;
}

function skillCell(f) {
  if (f.skill === "unmatched") return el("span.muted", "unmatched");
  return el("span", { title: f.skill_match === "template" ? "matched by template name" : "matched by file name" },
    f.skill);
}

// A short label (example, local or the file name); the full Config: value is in the tooltip.
function configCell(f) {
  if (!f.config) return el("span.muted", "—");
  const label = f.config_short || f.config;
  return f.config_matches ? el("span.badge.config.config-short", { title: `Config: ${f.config} (the config in force)` }, label)
    : el("span.badge.other-config-badge.config-short",
      { title: `Config: ${f.config}. Built with another config: its Checks are not re-run` }, `${label} (other)`);
}

export function claimsCell(c) {
  if (!c) return el("span.muted", "—");
  const title = c.checked_at ? `Last checked ${when(c.checked_at)}` : "Never checked";
  switch (c.state) {
    case "queued": case "checking": return el("span.badge.status-checking", { title }, "checking…");
    case "other config": return el("span.badge.other-config-badge", { title: "Built with another config" }, "other config");
    case "no figures": return el("span.muted", "no figures");
    case "not checked": return el("span.badge", { title }, "not checked");
    case "unreadable": return statusBadge("error");
    default: {
      const badge = statusBadge(c.result === "ok" ? "ok" : c.result === "failing" ? "failing" : "unchecked");
      badge.title = title;
      return c.stale ? el("span", badge, " ", el("span.badge.status-stale", { title: "The report or config changed since" }, "stale")) : badge;
    }
  }
}

export function driftCell(d) {
  if (!d || !d.result) return el("span.muted", "—");
  if (d.contradictions) return el("span.badge.status-CONTRADICTION", `${d.contradictions} contradiction${d.contradictions > 1 ? "s" : ""}`);
  if (d.result === "failing") return statusBadge("failing");
  if (d.changes) return el("span.badge.status-CHANGED", `${d.changes} changed`);
  return statusBadge("ok");
}
