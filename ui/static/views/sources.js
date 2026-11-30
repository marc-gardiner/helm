// Sources: every key in docs/SOURCES.md, how the config resolves it, its tier, the files it matches,
// the skills that read it, and what check-config says about it. Metadata only, never a source's content.
// #/sources/<text> opens with the filter box set to <text>.
import { api, clear, configLabel, el, href, statusBadge, table, tierBadge, when } from "../lib.js";

export const nav = { title: "Sources", order: 40 };

export async function render(main, args) {
  await draw(main, args[0] || "", false);
}

async function draw(main, filterText, refresh) {
  const data = await api("/api/sources" + (refresh ? "?refresh=1" : ""));
  const health = await api("/api/config-health");
  const rows = data.sources;
  const filter = el("input", { type: "search", placeholder: "Filter by key, kind, tier, path or skill", size: 40,
    value: filterText, "aria-label": "Filter sources" });
  const count = el("span.muted");
  const body = el("div");
  const recheck = el("button", { onclick: async () => {
    recheck.disabled = true;
    try { await draw(main, filter.value, true); } finally { recheck.disabled = false; }
  } }, "Re-check config");

  const show = () => {
    const q = filter.value.trim().toLowerCase();
    const hits = rows.filter(r => !q || searchText(r).includes(q));
    count.textContent = `${hits.length} of ${rows.length} keys`;
    clear(body, table(
      ["Key", "Kind", "Path / run / server", "Tier", "Dropped fields", "Renames", "Files", "Read by", "check-config"],
      hits.map(sourceRow),
    ));
  };
  filter.addEventListener("input", show);

  clear(main,
    el("h1", "Sources"),
    el("p.muted", `Keys from ${data.sources_doc}, resolved through config ${configLabel(data.config.label, data.config.path)}. `
      + "Only where each source lives and how it is shared, never what is in it."),
    healthBlock(health, recheck),
    el("div.toolbar", filter, count),
    body,
    listsBlock(data),
  );
  show();
}

function searchText(r) {
  return [r.key, r.group, r.kind, r.tier || "unknown", r.path, r.run, r.server, ...(r.skills || []),
    ...(r.findings || []).map(f => f.code)].filter(Boolean).join(" ").toLowerCase();
}

function healthBlock(h, recheck) {
  const nErr = h.errors.length, nWarn = h.warnings.length;
  const all = [...h.errors.map(f => ["error", f]), ...h.warnings.map(f => ["warning", f])];
  return el("div.panel.health",
    el("div.toolbar",
      el("strong", "check-config"),
      el(`span.badge.status-${nErr ? "error" : "ok"}`, `${nErr} error${nErr === 1 ? "" : "s"}`),
      el(`span.badge.status-${nWarn ? "warn" : "ok"}`, `${nWarn} warning${nWarn === 1 ? "" : "s"}`),
      el("span.muted", `checked ${when(h.checked_at)}`),
      recheck,
    ),
    all.length ? el("details", { open: nErr > 0 },
      el("summary", "Findings"),
      el("ul.findings", all.map(([lvl, f]) => el("li",
        el(`span.badge.status-${lvl === "error" ? "error" : "warn"}`, f.code), " ",
        f.key ? el("a", { href: href("sources", f.key) }, f.key) : null, f.key ? ": " : "",
        f.message)))) : null,
  );
}

function sourceRow(r) {
  const privateTier = !r.tier || r.tier === "private";
  const where = r.path || r.run || r.server || "";
  const tr = el(`tr${privateTier ? ".row-private" : ""}`,
    el("td",
      el("code", r.key),
      r.group ? el("div.muted", `group ${r.group}`) : null,
      r.defined ? null : el("div", el("span.badge.status-error", "not in SOURCES.md (E3)")),
      r.summary ? el("div.muted.small", r.summary) : null,
    ),
    el("td", r.in_config ? (r.kind || "?") : el("span.badge.status-error", "not in config")),
    el("td", where ? el("code.wrap", where) : el("span.muted", "—"),
      r.notes ? el("div.muted.small", r.notes) : null),
    el("td", r.tier ? tierBadge(r.tier) : tierBadge("unknown")),
    el("td", dropped(r.drop_fields)),
    el("td", renames(r.fields)),
    el("td", files(r)),
    el("td", r.skills.length ? el("div.chips", r.skills.map(s => el("a.chip", { href: href("skills", s) }, s)))
      : el("span.muted", "none")),
    el("td", r.findings.length
      ? r.findings.map(f => el("div", { title: f.message }, statusBadge(f.level === "error" ? "error" : "warn"), " ", f.code, " ", el("span.small", f.message)))
      : el("span.muted", "clean")),
  );
  if (r.meta_errors && r.meta_errors.length) tr.classList.add("row-bad");
  return tr;
}

function dropped(list) {
  if (list === null || list === undefined) return el("span.badge.status-error", "missing (E8)");
  if (!list.length) return el("span.muted", "none");
  return el("div.chips", list.map(f => el("span.chip", f)));
}

function renames(map) {
  if (!map || !Object.keys(map).length) return el("span.muted", "—");
  return el("div.chips", Object.entries(map).map(([helm, src]) => el("span.chip", `${src} → ${helm}`)));
}

function lastRead(r) {
  const lr = r.last_read;
  if (!lr) return null;
  return el("div.muted.small", "last read by ",
    el("a", { href: href("report", ...lr.id.split("/")) }, lr.id), lr.as_of ? ` (as of ${lr.as_of})` : "");
}

function files(r) {
  return el("div", filesCell(r), lastRead(r));
}

function filesCell(r) {
  if (r.file_count === null || r.file_count === undefined) {
    return el("span.muted", ["command", "mcp"].includes(r.kind) ? "can't tell" : "—");
  }
  const head = el("span", `${r.file_count} file${r.file_count === 1 ? "" : "s"}`,
    r.newest_file ? el("div.muted.small", `newest ${when(r.newest_file)}`) : null);
  if (!r.files.length) return el("span.badge.status-error", "0 files");
  return el("details", el("summary", head),
    el("ul.small", r.files.map(f => el("li", el("code.wrap", f)))),
    r.file_count > r.files.length ? el("div.muted.small", `and ${r.file_count - r.files.length} more`) : null);
}

function listsBlock(data) {
  const list = (items, empty) => items.length
    ? el("ul", items.map(p => el("li", el("code.wrap", p)))) : el("p.muted", empty);
  return el("div.grid.lists",
    el("div.panel", el("h2", "Context files"),
      el("p.muted.small", "Read before any skill runs."), list(data.context, "None set.")),
    el("div.panel", el("h2", "Private paths"),
      el("p.muted.small", "May be read, never sent to an external tool."), list(data.private, "None set.")),
  );
}
