// Fact history: one fact id across every report's Figures table (plans/helm-ui.md, "Fact history").
// #/fact/<fact id>. CONTRADICTION / CHANGED are drift-check.py's words, worked out by the server
// with drift-check.compare()'s rules; nothing is computed here.
import { api, clear, codeText, el, href, statusBadge, table, tierBadge, when } from "../lib.js";
import { joinArgs } from "./figures.js";

export const nav = null;
export const navUnder = "reports";

function reportLink(id, text) {
  return el("a", { href: "#/report/" + String(id).split("/").map(encodeURIComponent).join("/") }, text || id);
}

function against(list, word) {
  return list.map(o => el("div.small", `${word} `, reportLink(o.report), ` (as of ${o.as_of || "unknown"}): ${o.value}`));
}

export async function render(main, args) {
  const id = args.join("/");
  if (!id) { clear(main, el("h1", "Fact history"), el("p.muted", "Open a fact from a report or the Figure explorer.")); return; }
  const data = await api(`/api/facts/${encodeURIComponent(id)}`);
  const rows = data.history.map(h => el("tr", { class: h.status === "CONTRADICTION" ? "row-bad" : null },
    el("td", h.as_of || el("span.muted", "unknown")),
    el("td", el("strong", h.value)),
    el("td", reportLink(h.report, h.title || h.report), h.figure ? el("div.muted.small", codeText(h.figure)) : null),
    el("td", tierBadge(h.tier)),
    el("td", h.status ? statusBadge(h.status) : el("span.muted", "—"),
      against(h.contradictions, "differs from"), against(h.changes, "was")),
    el("td", h.check ? el("code.small", h.check) : el("span.muted", "no Check"),
      h.explore ? el("div", el("a", { href: href("figures", h.explore.script, ...(h.explore.args.length ? [joinArgs(h.explore.args)] : [])) },
        "open in Figure explorer")) : null)));
  clear(main,
    el("h1", "Fact history"),
    el("p", el("code", data.fact_id)),
    data.history.length
      ? [el("p.muted", "Every report in the output folder whose Figures table has this fact, newest first. "
          + "CONTRADICTION: another report with the same As of gives a different value. "
          + "CHANGED: an earlier report gives a different value (drift-check.py's rules)."),
         table(["As of", "Value", "Report", "Tier", "Drift", "Check"], rows),
         el("h2", "Reports that cite this fact"),
         el("ul", data.citing.map(c => el("li", reportLink(c.report, c.title || c.report),
           el("span.muted", ` · as of ${c.as_of || "unknown"} · `), tierBadge(c.tier))))]
      : el("p.muted", "No report in the output folder cites this fact in its Figures table."),
    live(data.live || []));
}

// The fact's value from the Figure explorer's cache (the same runs Home's pinned figures make):
// so a fact no report cites yet still shows where it comes from and what it was. Nothing runs here.
function live(list) {
  if (!list.length) return null;
  return [el("h2", "From the figure scripts"),
    el("p.muted", "The last run of each script that gives this fact, as the Figure explorer cached it."),
    table(["Value", "Script", "Checked", "Tier"], list.map(v => [
      el("strong", fmtValue(v.value)),
      el("a", { href: href("figures", v.script, ...(v.args.length ? [joinArgs(v.args)] : [])), title: "Open in the Figure explorer" },
        el("code", `${v.script} ${v.args.join(" ")}`.trim())),
      `${when(v.ran_at)}${v.stale ? " (stale)" : ""}`,
      tierBadge(v.tier || "unknown"),
    ]))];
}

function fmtValue(v) {
  if (v === null || v === undefined) return "none";
  if (Array.isArray(v)) return v.length ? v.join(", ") : "none";
  if (typeof v === "object") return JSON.stringify(v);
  return String(v);
}
