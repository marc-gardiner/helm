// Figure explorer: run a figure script's --json and show its facts (plans/helm-ui.md, "Figure explorer").
// #/figures/<script>/<args text>. Nothing here computes a number: facts come from the script.
// With a config that reads real data nothing runs on load; the page shows the cache and a Run button.
import { api, clear, el, errorBox, href, post, table, tierBadge, when } from "../lib.js";

export const nav = { title: "Figures", order: 50 };

// "a 'b c' d" -> ["a", "b c", "d"]: split on spaces, quotes keep spaces in one argument.
export function splitArgs(text) {
  const out = [];
  let cur = null, quote = null;
  for (const ch of String(text || "")) {
    if (quote) { if (ch === quote) quote = null; else cur += ch; continue; }
    if (ch === '"' || ch === "'") { quote = ch; cur = cur ?? ""; continue; }
    if (/\s/.test(ch)) { if (cur !== null) { out.push(cur); cur = null; } continue; }
    cur = (cur ?? "") + ch;
  }
  if (cur !== null) out.push(cur);
  return out;
}

export function joinArgs(args) {
  return (args || []).map(a => (a === "" || /[\s"']/.test(a)) ? (a.includes('"') ? `'${a}'` : `"${a}"`) : a).join(" ");
}

export async function render(main, args, app) {
  const real = !app.meta.config.auto_checks;
  const [name, ...rest] = args;
  const argText = rest.join("/");
  const list = await api("/api/figures");
  const side = el("div.panel.fig-list",
    el("h2", "Figure scripts"),
    el("p.muted", "Scripts whose --help offers --json."),
    el("ul", list.scripts.map(s => el("li", { class: s.name === name ? "active" : null },
      el("a", { href: href("figures", s.name) }, s.name),
      s.description ? el("div.muted.small", s.description) : null))));
  const detail = el("div.fig-detail");
  clear(main, el("h1", "Figure explorer"),
    real ? el("p.muted", "Real data: nothing runs on page load. Press Run to run a script now.") : null,
    el("div.fig-layout", side, detail));
  const script = list.scripts.find(s => s.name === name);
  if (!name) { clear(detail, el("p.muted", "Pick a script to see its figures.")); return; }
  if (!script) { clear(detail, errorBox(`'${name}' is not a figure script in scripts/.`)); return; }
  showScript(detail, script, argText, real, list.ttl);
}

function showScript(box, s, argText, real, ttl) {
  const input = el("input.fig-args", { type: "text", value: argText, placeholder: "arguments (no --json, --fact or --config)",
    "aria-label": "Arguments", spellcheck: "false" });
  const out = el("div.fig-result");
  const go = async refresh => {
    const argv = splitArgs(input.value);
    history.replaceState(null, "", href("figures", s.name, ...(input.value.trim() ? [input.value.trim()] : [])));
    clear(out, el("p.muted", "Running…"));
    try { showResult(out, await post("/api/figures/run", { script: s.name, args: argv, refresh }), real); }
    catch (e) { clear(out, errorBox(e)); }
  };
  input.addEventListener("keydown", e => { if (e.key === "Enter") go(real); });
  const buttons = real
    ? [el("button.primary", { onclick: () => go(true) }, "Run")]
    : [el("button.primary", { onclick: () => go(false) }, "Run"),
       el("button", { onclick: () => go(true), title: `Results are cached for ${Math.round(ttl / 60)} min` }, "Refresh")];
  const flags = s.flags.filter(f => !f.added_by_ui);
  clear(box,
    el("h2", s.name),
    s.description ? el("p", s.description) : null,
    el("p", el("code", `usage: ${s.usage}`)),
    flags.length ? el("details", el("summary", "Flags"),
      table(["Flag", "What it does", ""], flags.map(f => [
        el("code", f.name), f.help,
        f.refused ? el("span.badge.status-refused", { title: f.refused }, "refused") : "",
      ]))) : null,
    el("div.toolbar", el("code", `python scripts/${s.name}.py`), input, el("code", "--json"), ...buttons),
    out);
  load(out, s, argText, real);  // with real data the server gives the cache only: nothing runs on load
}

async function load(out, s, argText, real) {
  clear(out, el("p.muted", real ? "Reading the cache…" : "Running…"));
  try {
    const q = `/api/figures/run?script=${encodeURIComponent(s.name)}&args=${encodeURIComponent(JSON.stringify(splitArgs(argText)))}`;
    showResult(out, await api(q), real);
  } catch (e) { clear(out, errorBox(e)); }
}

function tierLine(r) {
  if (r.tier === "unknown") return [tierBadge("unknown"), el("span.muted", " tier unknown, treated as private")];
  if (r.tier === null || r.tier === undefined) return [el("span.badge", "no tier"), el("span.muted", ` ${r.tier_note || ""}`)];
  return [tierBadge(r.tier)];
}

function showResult(out, r, real) {
  if (r.refused) { clear(out, el("div.error", el("strong", "Refused. "), r.error)); return; }
  if (r.needs_args) {
    // the script needs an argument: say which, instead of argparse's raw usage error
    clear(out, el("div.fig-needs", r.needs_args),
      r.error ? el("details", el("summary", "What the script printed"), el("pre", r.error)) : null);
    return;
  }
  if (r.not_run) {
    clear(out, el("p.muted", real ? "Not run yet. Press Run to run it now (it reads real data)." : "Not run yet."));
    return;
  }
  const facts = Object.entries(r.facts || {});
  const rest = Object.fromEntries(Object.entries(r.json || {}).filter(([k]) => k !== "facts"));
  const filter = el("input", { type: "search", placeholder: "filter fact ids", "aria-label": "Filter facts" });
  const factTable = table(["Fact id", "Value"], facts.map(([id, v]) => el("tr", { dataset: { id } },
    el("td", el("a", { href: href("fact", id) }, id)),
    el("td", typeof v === "object" && v !== null ? JSON.stringify(v) : String(v)))));
  filter.addEventListener("input", () => {
    const q = filter.value.trim().toLowerCase();
    for (const tr of factTable.tBodies[0].rows) tr.hidden = q && !tr.dataset.id.toLowerCase().includes(q);
  });
  clear(out,
    el("div.fig-meta",
      ...tierLine(r),
      el("span.muted", ` Last run ${when(r.ran_at)}`),
      r.cached ? el("span.badge", { title: "From .helm-ui/cache/" }, r.stale ? "cached, stale" : "cached") : null),
    r.sources_read && r.sources_read.length
      ? el("div.chips", el("span.muted", "Sources read:"), r.sources_read.map(k => el("span.chip", k))) : null,
    el("p", el("code", r.command)),
    r.error ? el("div.error", r.error) : null,
    facts.length ? [el("h3", "Facts"), filter, factTable] : (r.error ? null : el("p.muted", "No facts in the output.")),
    Object.keys(rest).length ? [el("h3", "The rest of the JSON"), jsonTree(rest, null, true)] : null);
}

// A collapsible tree; children are built when a node is first opened, so a large output stays quick.
function jsonTree(value, key, open) {
  const label = key === null ? null : el("span.jkey", String(key));
  if (value === null || typeof value !== "object") {
    return el("div.jleaf", label, label ? ": " : null, el("span.jval", JSON.stringify(value)));
  }
  const entries = Array.isArray(value) ? value.map((v, i) => [i, v]) : Object.entries(value);
  const node = el("details.jtree", el("summary", label, " ", el("span.muted", Array.isArray(value) ? `[${entries.length}]` : `{${entries.length}}`)));
  let built = false;
  const build = () => { if (!built) { built = true; for (const [k, v] of entries) node.append(jsonTree(v, k, false)); } };
  node.addEventListener("toggle", () => { if (node.open) build(); });
  if (open) { build(); node.open = true; }
  return node;
}
