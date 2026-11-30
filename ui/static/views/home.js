// Home: what needs attention. Lists, not scores: every line links to the report or script it came from.
import { api, clear, el, href, post, statusBadge, tierBadge, when } from "../lib.js";

export const nav = { title: "Home", order: 0 };

export async function render(main, _args, app) {
  const h = await api("/api/home");
  const real = !h.config.auto_checks;
  clear(main,
    el("h1", "What needs attention"),
    real ? el("p.muted", "Real data: script panels show the last cached run. Use Re-check to run them now.") : null,
    el("div.grid",
      panel("Decisions asked for", decisions(h.decisions)),
      panel(`Coming up (next ${h.settings.horizon_days} days)`, comingUp(h.coming_up, real, main, app)),
      panel("Risks", risks(h.risks)),
      panel("Checks failing", failing(h.failing)),
      panel(`Stale reports (over ${h.settings.stale_days} days, or a source changed)`, stale(h.stale)),
      panel("Config health", health(h.config_health)),
    ),
    el("h2", "Pinned figures"),
    el("p.muted", "From ui/home.toml (yours: .helm-ui/settings.json). Each value is a script's fact; click a fact for its history."),
    el("div.grid", h.pinned.map(p => panel(p.title, pinned(p, real, main, app)))),
  );
}

function panel(title, body) { return el("section.panel", el("h2", title), body); }

function none(text) { return el("p.muted", text); }

function reportLink(id, text) { return el("a", { href: href("report", ...id.split("/")) }, text || id); }

function decisions(list) {
  if (!list.length) return none("No report asks for a decision.");
  return el("ul", list.map(d => el("li",
    el("strong", d.skill), " ", el("span.muted", d.as_of ? `(as of ${d.as_of}) ` : ""),
    d.text, " — ", reportLink(d.id, "report"))));
}

function runAgain(script, args, main, app) {
  return el("button", {
    onclick: async ev => {
      ev.target.disabled = true;
      try { await post("/api/figures/run", { script, args, refresh: true }); await render(main, [], app); }
      catch (e) { ev.target.replaceWith(el("span.error", e.message)); }
    },
  }, "Re-check now");
}

function provenance(r, main, app, real) {
  return el("div.muted.small",
    el("a", { href: href("figures", r.script) }, `${r.script} ${(r.args || []).join(" ")}`.trim()), " · ",
    r.tier ? tierBadge(r.tier) : tierBadge("unknown"), " · ",
    r.not_run ? "not run yet" : `checked ${when(r.ran_at)}${r.stale ? " (stale)" : ""}`, " ",
    real || r.not_run || r.stale ? runAgain(r.script, r.args, main, app) : null);
}

function comingUp(c, real, main, app) {
  const box = el("div");
  if (c.error) box.append(el("p.error", c.error));
  if (c.not_run) box.append(none("Not run yet."));
  else if (!c.items.length) box.append(none("Nothing dated in the window."));
  else box.append(el("ul", c.items.map(i => el("li",
    el("code", i.date), " ", el("span.badge", i.type), " ", i.title))));
  if (c.no_data && c.no_data.length) box.append(el("p.muted.small", `no data for ${c.no_data.join(", ")}`));
  box.append(provenance(c, main, app, real));
  return box;
}

function risks(r) {
  if (!r) return none("No risk-scan report yet.");
  return el("div",
    el("p", reportLink(r.id, r.title), r.as_of ? el("span.muted", ` · as of ${r.as_of}`) : null),
    r.summary && r.summary.length ? el("ul", r.summary.map(s => el("li", el("strong", s.label), " ", s.text))) : null);
}

function failing(f) {
  const rows = f.failing || [];
  const box = el("div");
  if (!rows.length) box.append(none(f.checking ? "Checking…" : "No failing checks in the cache."));
  else box.append(el("ul", rows.map(r => el("li", reportLink(r.id, r.title), " ",
    r.claims && r.claims.result === "failing" ? el("span", " claims ", statusBadge("wrong")) : null,
    r.drift && r.drift.contradictions ? el("span", " drift ", statusBadge("CONTRADICTION")) : null,
    r.drift && !r.drift.contradictions && r.drift.changes ? el("span", " drift ", statusBadge("CHANGED")) : null))));
  if (!f.auto_checks) box.append(el("p.muted.small", "Real data: only reports you re-checked are known."));
  return box;
}

function stale(list) {
  if (!list.length) return none("Every skill's latest report is current.");
  return el("ul", list.map(s => el("li", el("strong", s.skill), " ", reportLink(s.id, s.as_of || s.id), ": ",
    s.reasons.join("; "), s.cant_tell.length ? el("span.muted", ` (can't tell for ${s.cant_tell.join(", ")})`) : null)));
}

function health(c) {
  return el("p",
    statusBadge(c.errors ? "error" : "ok"), ` ${c.errors} error(s), `,
    c.warnings ? statusBadge("warn") : null, ` ${c.warnings} warning(s) `,
    el("a", { href: href("sources") }, "see Sources"));
}

function pinned(p, real, main, app) {
  const box = el("div");
  if (p.refused || p.error) box.append(el("p.error", p.error || "refused"));
  box.append(el("table", el("tbody", p.facts.map(f => el("tr",
    el("td", el("a", { href: href("fact", f.id) }, el("code", f.id))),
    el("td", p.not_run ? el("span.muted", "not run") : f.known ? fmt(f.value) : el("span.muted", "unknown")))))));
  box.append(provenance(p, main, app, real));
  return box;
}

function fmt(v) {
  if (v === null || v === undefined) return "none";
  if (Array.isArray(v)) return v.length ? v.join(", ") : "none";
  if (typeof v === "object") return JSON.stringify(v);
  return String(v);
}
