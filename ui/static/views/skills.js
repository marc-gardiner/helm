// Skills: one card per .claude/skills/*/SKILL.md, grouped by pillar (docs/FEATURES.md), with its modes,
// the keys it reads and the strictest tier among them, and the scripts it names. #/skills/<name> shows one
// skill. The figure scripts (scripts whose --help offers --json) are listed at the bottom.
import { api, clear, el, href, skillDescription, table, tierBadge } from "../lib.js";

export const nav = { title: "Skills", order: 30 };
export const notFound = { noun: "skill", where: "in .claude/skills/", back: ["skills", "All skills"] };

export async function render(main, args) {
  if (args[0]) return renderOne(main, args[0]);
  const data = await api("/api/skills");
  const filter = el("input", { type: "search", placeholder: "Filter by name, mode, key or script", size: 40,
    "aria-label": "Filter skills" });
  const body = el("div");
  const count = el("span.muted");
  const show = () => {
    const q = filter.value.trim().toLowerCase();
    const hits = data.skills.filter(s => !q || searchText(s).includes(q));
    count.textContent = `${hits.length} of ${data.skills.length} skills`;
    const groups = [...data.pillars.map(p => [p, hits.filter(s => s.pillar && s.pillar.number === p.number)]),
      [null, hits.filter(s => !s.pillar)]];
    clear(body, groups.filter(([, list]) => list.length).map(([p, list]) => [
      el("h2", p ? `Pillar ${p.number} — ${p.title}` : "No pillar in docs/FEATURES.md"),
      el("div.grid", list.map(card)),
    ]));
  };
  filter.addEventListener("input", show);
  const scriptsBox = el("div", el("p.muted", "Loading the figure scripts…"));
  clear(main,
    el("h1", "Skills"),
    el("p.muted", "From each SKILL.md's front matter and its \"Data it reads\" section. "
      + "The tier is the strictest among the keys a skill may read; some modes read less."),
    el("div.toolbar", filter, count),
    body,
    scriptsBox,
  );
  show();
  scriptsList(scriptsBox).then(() => show());  // redraw the cards with their script chips linked
}

function searchText(s) {
  return [s.name, s.argument_hint, s.description, s.tier, ...s.modes, ...s.keys, ...s.scripts]
    .filter(Boolean).join(" ").toLowerCase();
}

function tierBadges(s) {
  return [
    s.tier ? tierBadge(s.tier) : el("span.badge", "reads no keys"),
    s.may_read_private ? el("span.badge.tier-private", { title: "At least one key it may read is private tier" },
      "may read private") : null,
    s.uses_mcp ? el("span.badge.status-warn", { title: `Reads an mcp source: ${s.mcp_keys.join(", ")}` }, "mcp") : null,
    s.findings && s.findings.length ? el("span.badge.status-error", `${s.findings.length} check-config finding(s)`) : null,
  ];
}

// A chip is a link (styled as one) when link(item) gives an address, else plain text.
function chips(items, cls, link) {
  if (!items.length) return el("span.muted", "none");
  return el("div.chips", items.map(i => {
    const to = link ? link(i) : null;
    return to ? el(`a.chip.chip-link${cls}`, { href: to }, i) : el(`span.chip${cls}`, i);
  }));
}

// Figure scripts (those the Figure explorer can open), filled in from /api/scripts.
const figureScripts = new Set();
const scriptLink = n => figureScripts.has(n) ? href("figures", n) : null;

function card(s) {
  return el(`div.panel.skill-card${s.may_read_private ? ".card-private" : ""}`,
    el("div.card-head", el("a.skill-name", { href: href("skills", s.name) }, s.name), ...tierBadges(s)),
    el("p.skill-desc", firstSentence(s.description)),
    el("div.kv",
      el("span.muted", "Modes"), chips(s.modes, ".mode"),
      el("span.muted", "Keys"), chips(s.refs, "", k => href("sources", k.replace(/\.\*$/, "."))),
      el("span.muted", "Scripts"), chips(s.scripts, ".script", scriptLink),
      el("span.muted", "Latest"), latest(s.reports),
    ),
    el("div.toolbar", el("a", { href: href("run", "new", s.name) }, "Run…")),
  );
}

function latest(reports) {
  if (!reports || !reports.length) return el("span.muted", "no report yet");
  const r = reports[0];
  return el("span", el("a", { href: href("report", ...r.id.split("/")) }, r.title || r.id),
    r.as_of ? el("span.muted", ` · as of ${r.as_of}`) : null);
}

function firstSentence(text) {
  const t = (text || "").trim();
  const m = t.match(/^(.{40,}?[.!?])\s/);
  return m ? m[1] : t;
}

async function renderOne(main, name) {
  const [s, sc] = await Promise.all([api(`/api/skills/${encodeURIComponent(name)}`), api("/api/scripts").catch(() => null)]);
  for (const x of (sc && sc.scripts) || []) figureScripts.add(x.name);
  clear(main,
    el("p", el("a", { href: href("skills") }, "← All skills")),
    el("h1", s.name),
    el("div.toolbar", ...tierBadges(s),
      s.pillar ? el("span.muted", `Pillar ${s.pillar.number} — ${s.pillar.title}`) : null),
    s.uses_mcp ? el("p.notice", `Reads an mcp source (${s.mcp_keys.join(", ")}). Runs from the UI will refuse it; run it in a terminal session.`) : null,
    el("p", skillDescription(s.description)[0]),
    skillDescription(s.description)[1]
      ? el("details.triggers", el("summary", "When Claude uses it"), el("p.muted", skillDescription(s.description)[1])) : null,
    el("div.kv",
      el("span.muted", "Arguments"), s.argument_hint ? el("code", s.argument_hint) : el("span.muted", "none"),
      el("span.muted", "Modes"), chips(s.modes, ".mode"),
      el("span.muted", "Scripts it names"), chips(s.scripts, ".script", scriptLink),
      el("span.muted", "File"), el("code", s.path),
      el("span.muted", "Reports"), s.reports && s.reports.length
        ? el("span", s.reports.map(r => el("div", el("a", { href: href("report", ...r.id.split("/")) }, r.title || r.id),
            r.as_of ? el("span.muted", ` · as of ${r.as_of}`) : null)))
        : el("span.muted", "none yet"),
    ),
    el("div.toolbar", el("a.button.primary", { href: href("run", "new", s.name) }, "Run this skill…"),
      s.uses_mcp ? el("span.muted", "(will be refused: it reads an MCP source)") : null),
    el("h2", "Data it reads"),
    s.unknown_refs.length ? el("p.error", `Not defined in docs/SOURCES.md: ${s.unknown_refs.join(", ")}`) : null,
    table(["Key", "Kind", "Tier", "Files", "check-config"], s.sources.map(r => {
      const tr = el("tr",
        el("td", el("a", { href: href("sources", r.key) }, r.key)),
        el("td", r.in_config ? (r.kind || "?") : el("span.badge.status-error", "not in config")),
        el("td", tierBadge(r.tier || "unknown")),
        el("td", r.file_count === null ? el("span.muted", "—") : String(r.file_count)),
        el("td", r.findings.length ? r.findings.map(f => el("div", `${f.code} ${f.message}`)) : el("span.muted", "clean")),
      );
      if (!r.tier || r.tier === "private") tr.classList.add("row-private");
      return tr;
    })),
    s.findings.length ? [el("h2", "check-config findings"),
      el("ul", s.findings.map(f => el("li", `${f.level} ${f.code}: ${f.message}`)))] : null,
  );
}

async function scriptsList(box) {
  let data;
  try { data = await api("/api/scripts"); }
  catch (e) { clear(box, el("p.error", `Figure scripts: ${e.message}`)); return; }
  for (const x of data.scripts) figureScripts.add(x.name);
  clear(box,
    el("h2", `Figure scripts (${data.scripts.length})`),
    el("p.muted", "Scripts in scripts/ whose --help offers --json."),
    table(["Script", "What it gives", "Flags", "Named by"], data.scripts.map(sc => [
      el("a", { href: href("figures", sc.name) }, el("code", sc.name)),
      sc.description || el("span.muted", "—"),
      el("div.chips", sc.flags.map(f => el("span.chip", { title: f.help }, f.arg ? `${f.flag} ${f.arg}` : f.flag))),
      chips(sc.skills, "", n => href("skills", n)),
    ])),
  );
}
