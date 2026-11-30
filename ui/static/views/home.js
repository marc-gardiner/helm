// Home: what needs attention. Lists, not scores: every line links to the report or script it came from.
import { api, clear, codeText, el, href, post, statusBadge, tierBadge, when } from "../lib.js";

export const nav = { title: "Home", order: 0 };

const FIRST_RUN = "No reports yet — run a skill from Skills (Run…) to get your first one.";
let timer = null;

// The top bar is drawn once per page load. When the server says the config now reads real data
// (or no longer does), load the page again so the REAL DATA banner is right.
export function configMoved(app, realData) {
  const was = (app && app.meta && app.meta.config && app.meta.config.real_data) || [];
  if (JSON.stringify(was) === JSON.stringify(realData || [])) return false;
  location.reload();
  return true;
}

export async function render(main, _args, app) {
  if (timer) { clearTimeout(timer); timer = null; }
  const h = await api("/api/home");
  if (configMoved(app, h.config.real_data)) return;
  const real = !h.config.auto_checks;
  const empty = !h.reports;
  const failingBox = el("div");
  clear(main,
    el("h1", "What needs attention"),
    empty ? el("p.first-run", FIRST_RUN, " ", el("a", { href: href("skills") }, "Open Skills")) : null,
    real ? el("p.muted", "Real data: script panels show the last cached run. Use Re-check to run them now.") : null,
    el("div.grid",
      panel("Decisions asked for", empty ? none("No reports yet.") : decisions(h.decisions)),
      panel(`Coming up (next ${h.settings.horizon_days} days)`, comingUp(h.coming_up, real, main, app)),
      panel("Risks", risks(h.risks)),
      panel("Checks failing", failingBox),
      panel(`Stale reports (over ${h.settings.stale_days} days, or a source changed)`, empty ? none(FIRST_RUN) : stale(h.stale)),
      panel("Config health", health(h.config_health)),
    ),
    el("h2", "Pinned figures"),
    el("p.muted", "From ui/home.toml (yours: .helm-ui/settings.json). Each value is a script's fact; click a fact for its history."),
    el("div.grid", h.pinned.map(p => panel(p.title, pinned(p, real, main, app)))),
  );
  watchFailing(failingBox, h.failing);
}

// Draw the Checks failing panel, then ask again every few seconds while the checks worker is
// busy, and draw it once more when it is idle (GET /api/checks-summary never starts a check).
function watchFailing(box, f) {
  if (timer) { clearTimeout(timer); timer = null; }
  const draw = data => clear(box, failing(data, () => watchFailingSoon(box)));
  draw(f);
  if (f.checking) watchFailingSoon(box, 2000);
}

function watchFailingSoon(box, wait = 500) {
  if (timer) clearTimeout(timer);
  timer = setTimeout(async () => {
    timer = null;
    if (!box.isConnected) return;
    let f;
    try { f = await api("/api/checks-summary"); } catch (e) { watchFailingSoon(box, 5000); return; }
    if (!box.isConnected) return;
    clear(box, failing(f, () => watchFailingSoon(box)));
    if (f.checking) watchFailingSoon(box, 2000);
  }, wait);
}

function panel(title, body) { return el("section.panel", el("h2", title), body); }

function none(text) { return el("p.muted", text); }

function reportLink(id, text) { return el("a", { href: href("report", ...id.split("/")) }, text || id); }

const DECISIONS_SHOWN = 5;

// The first few decisions, the rest behind "Show N more", so the short status panels next to it
// stay above the fold (U16).
function decisions(list) {
  if (!list.length) return none("No report asks for a decision.");
  const item = d => el("li",
    el("strong", d.skill), " ", el("span.muted", d.as_of ? `(as of ${d.as_of}) ` : ""),
    codeText(d.text), " — ", reportLink(d.id, "report"));
  const first = el("ul", list.slice(0, DECISIONS_SHOWN).map(item));
  if (list.length <= DECISIONS_SHOWN) return first;
  const rest = list.slice(DECISIONS_SHOWN);
  return el("div", first, el("details.more-decisions",
    el("summary", `Show ${rest.length} more`), el("ul", rest.map(item))));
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
    r.summary && r.summary.length ? el("ul", r.summary.map(s => el("li", el("strong", s.label), " ", codeText(s.text)))) : null);
}

const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

function failing(f, onRecheck) {
  const rows = f.failing || [];
  const notChecked = f.not_checked || [], staleOnes = f.stale || [];
  const box = el("div.failing-panel");
  if (f.checking) {
    box.append(el("p.checking-line", el("span.badge.status-checking", "checking…"),
      ` Checking ${plural(f.checking, "report")}…`));
  }
  if (rows.length) {
    box.append(el("ul", rows.map(r => el("li", reportLink(r.id, r.title), " ",
      r.error ? el("span", " ", statusBadge("error"), " ", el("span.muted.small", r.error))
        : r.claims && r.claims.result === "failing" ? el("span", " claims ", statusBadge("wrong")) : null,
      r.claims && r.claims.stale && !r.error
        ? el("span.badge.status-stale", { title: "From a check of an earlier version of the file or config" }, "stale") : null,
      r.drift && r.drift.contradictions ? el("span", " drift ", statusBadge("CONTRADICTION")) : null,
      r.drift && !r.drift.contradictions && r.drift.result === "failing" && !r.error ? el("span", " drift ", statusBadge("failing")) : null))));
  }
  if (staleOnes.length) box.append(briefList(`${plural(staleOnes.length, "report")} changed since the last check (stale)`, staleOnes));
  if (notChecked.length) box.append(briefList(`${plural(notChecked.length, "report")} not checked`, notChecked));
  if ((staleOnes.length || notChecked.length) && !f.checking) {
    const btn = el("button", { type: "button" }, "Re-check all now");
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      try { await post("/api/recheck"); onRecheck(); } catch (e) { btn.after(el("span.error", e.message)); }
    });
    box.append(btn);
  }
  if (!rows.length && !f.checking && !staleOnes.length && !notChecked.length) {
    box.append(none(f.reports ? "No failing checks." : "No reports yet."));
  }
  if (!f.auto_checks) box.append(el("p.muted.small", "Real data: only reports you re-checked are known."));
  return box;
}

function briefList(title, list) {
  return el("details.brief-list", el("summary", title),
    el("ul", list.map(r => el("li", reportLink(r.id, r.title)))));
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
    el("td.num", p.not_run ? el("span.muted", "not run") : f.known ? el("span", { title: String(f.value) }, fmt(f.value)) : el("span.muted", "unknown")))))));
  box.append(provenance(p, main, app, real));
  return box;
}

// A fact's value as the script gave it. A whole number of 10,000 or more gets thousands
// separators for reading (248000 -> 248,000): display only, the value is unchanged (U17).
export function fmt(v) {
  if (v === null || v === undefined) return "none";
  if (Array.isArray(v)) return v.length ? v.join(", ") : "none";
  if (typeof v === "object") return JSON.stringify(v);
  if (typeof v === "number" && Number.isInteger(v) && Math.abs(v) >= 10000) return v.toLocaleString("en-US");
  return String(v);
}
