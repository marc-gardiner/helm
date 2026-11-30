// One run: #/run/new/<skill> is the run form and approval card; #/run/<id> is its progress and result.
import { api, clear, configLabel, el, errorBox, href, openStream, post, skillDescription, statusBadge, tierBadge, when }
  from "../lib.js";

export const nav = null;
export const navUnder = "runs";
export const notFound = { noun: "run", back: ["runs", "See all runs"] };

export async function render(main, args, app) {
  if (args[0] === "new") return form(main, args[1] || "", app);
  return progress(main, args[0]);
}

async function form(main, skill, app) {
  const [status, skills] = await Promise.all([api("/api/runs/status"), api("/api/skills").catch(() => null)]);
  const list = skills && (skills.skills || skills);
  const info = Array.isArray(list) ? list.find(s => s.name === skill) : null;
  if (Array.isArray(list) && !info) {  // a bad deep link: say so up front, no form to fill in
    clear(main, el("h1", "No such skill"),
      el("p", skill ? ["There is no skill named ", el("code", skill), " to run."] : "No skill named in the link."),
      el("p", el("a", { href: href("skills") }, "Pick one on Skills")));
    return;
  }
  const modes = (info && info.modes) || [];
  const argsBox = el("input", { type: "text", size: 60, placeholder: "arguments, e.g. all --share leads", "aria-label": "Arguments" });
  const model = el("input", { type: "text", size: 10, value: status.settings.model, "aria-label": "Model" });
  const budget = el("input", { type: "text", size: 6, value: String(status.settings.budget_usd), "aria-label": "Budget (USD)" });
  const card = el("div");
  const planBtn = el("button.primary", { onclick: doPlan }, "Check and show approval");
  const claude = status.claude;
  if (!claude.available) planBtn.disabled = true;
  if (status.running) planBtn.disabled = true;

  clear(main,
    el("h1", `Run /${skill}`),
    el("p.muted", info ? skillDescription(info.description)[0] : ""),
    !claude.available ? el("div.error", claude.reason || "Claude Code is not available") : null,
    status.running ? el("div.error", "Another run is going: ", el("a", { href: href("run", status.running.id) }, "see it")) : null,
    modes.length ? el("div.toolbar", el("span.muted", "Modes:"),
      modes.map(m => el("button", { onclick: () => useMode(m) }, m))) : null,
    settingsNotes(status.settings),
    el("div.toolbar", el("label", "Arguments ", argsBox)),
    el("div.toolbar", el("label", "Model ", model), el("label", "Budget $ ", budget), planBtn),
    card,
  );

  // The approval card is for the inputs it was made from: any edit takes it away (U9), and Enter
  // in any box asks for a new one (U10).
  for (const box of [argsBox, model, budget]) {
    box.addEventListener("input", () => {
      if (card.firstChild) clear(card, el("p.muted.card-gone", "The inputs changed: press Check and show approval again."));
    });
    box.addEventListener("keydown", e => {
      if (e.key === "Enter" && !e.isComposing && !planBtn.disabled) { e.preventDefault(); doPlan(); }
    });
  }

  // A mode is an argument hint ("draft <slug|id>", "hours [start end]", "[team|all]"): fill in only its
  // literal leading words and show the whole hint as the box's placeholder, so no syntax gets approved.
  function useMode(m) {
    argsBox.value = modeLiteral(m);
    argsBox.placeholder = m;
    argsBox.focus();
    argsBox.dispatchEvent(new Event("input"));
  }

  async function doPlan() {
    planBtn.disabled = true;
    clear(card, el("p.muted", "Checking the config and the skill’s sources…"));
    try {
      const p = await post("/api/runs/plan", { skill, args: argsBox.value, model: model.value, budget_usd: budget.value });
      clear(card, approval(p));
    } catch (e) { clear(card, errorBox(e)); }
    planBtn.disabled = false;
  }
}

// The literal words a mode starts with, up to its first placeholder: "draft <slug|id>" -> "draft ",
// "hours [start end] [...]" -> "hours ", "[team|all]" -> "", "review" -> "review".
export function modeLiteral(m) {
  const words = [];
  for (const w of String(m).trim().split(/\s+/)) {
    if (!w || /^[<[({]/.test(w) || /[|<>[\]]/.test(w)) break;
    words.push(w);
  }
  const all = String(m).trim().split(/\s+/).length;
  return words.length ? words.join(" ") + (words.length < all ? " " : "") : "";
}

const PLACEHOLDER = /<[^<>]*>|\[[^[\]]*\]/;

function settingsNotes(settings) {
  const notes = (settings && settings.notes) || [];
  return notes.length ? el("div.run-notes", el("strong", "Settings ignored: "), el("ul", notes.map(n => el("li", n)))) : null;
}

function approval(p) {
  const kv = el("div.kv",
    el("span.muted", "Skill"), el("code", `/${p.skill} ${p.args}`.trim()),
    el("span.muted", "Config"), el("span", configLabel(p.config, p.config_path)),
    el("span.muted", "May read"), el("span", p.tier ? tierBadge(p.tier) : "no source data", " ", el("span.muted", p.keys.join(", "))),
    el("span.muted", "Model"), el("span", p.model),
    el("span.muted", "Budget cap"), el("span", `$${p.budget_usd}`),
    el("span.muted", "Time limit"), el("span", `${p.timeout_minutes} minutes`),
    el("span.muted", "Session"), el("code", p.session_id),
  );
  const box = el("div.panel", el("h2", p.refused ? "Refused" : "Approve this run"), kv,
    PLACEHOLDER.test(p.args || "") ? el("div.error", "The arguments still hold placeholder syntax (<…> or […]) from the skill's hint: put real values in their place.") : null,
    settingsNotes({ notes: p.settings_notes }),
    el("p", p.note),
    el("details", el("summary", "Command"), el("pre", p.command.join(" "))));
  if (p.refused) {
    box.append(el("ul", p.reasons.map(r => el("li.error", r))));
    return box;
  }
  const go = el("button.primary", {
    onclick: async () => {
      go.disabled = true;
      try {
        const rec = await post("/api/runs", { plan_id: p.plan_id });
        location.hash = href("run", rec.id);
      } catch (e) { box.append(errorBox(e)); go.disabled = false; }
    },
  }, "Approve and run");
  box.append(el("div.toolbar", go));
  return box;
}

const DONE = new Set(["done"]);

async function progress(main, id) {
  const data = await api(`/api/runs/${encodeURIComponent(id)}`);
  const head = el("div");
  const log = el("ol.runlog");
  const result = el("div");
  clear(main, head, el("h2", "Progress"), log, result);
  const show = rec => {
    if (rec.broken) {
      clear(head, el("h1", `Run ${rec.id} `, statusBadge(rec.status)),
        el("div.error", `This run's record can't be read: ${rec.broken}`));
      return;
    }
    const warnings = rec.warnings || [];
    clear(head,
      el("h1", `/${rec.skill} ${rec.args || ""}`.trim(), " ", statusBadge(rec.status)),
      warnings.length ? el("div.run-warnings", el("strong", "Warnings"), el("ul", warnings.map(w => el("li", w)))) : null,
      el("div.kv",
        el("span.muted", "Started"), el("span", when(rec.started)),
        el("span.muted", "Ended"), el("span", rec.ended ? when(rec.ended) : "running…"),
        el("span.muted", "Model / cap"), el("span", `${rec.model} · $${rec.budget_usd}`),
        el("span.muted", "Cost"), el("span", rec.cost_usd == null ? "not reported" : `$${Number(rec.cost_usd).toFixed(4)}`),
        el("span.muted", "Config"), el("span", rec.config),
        el("span.muted", "Resume"), el("code", rec.resume),
      ),
      rec.status === "running" ? el("div.toolbar", el("button", {
        onclick: async () => { try { await post(`/api/runs/${encodeURIComponent(rec.id)}/cancel`); } catch (e) { head.append(errorBox(e)); } },
      }, "Cancel")) : null,
      rec.orphaned ? el("div.error", "This run's server stopped while it was going; its process is still alive. Cancel kills it.") : null,
    );
    if (rec.status !== "running") clear(result, outcome(rec));
  };
  const line = item => {
    if (!item || typeof item !== "object") return;
    log.append(el(`li.ev-${String(item.kind || "raw").replace(/[^a-z-]/gi, "")}`,
      el("span.badge", String(item.tool || item.kind || "raw")), " ", String(item.text ?? "")));
  };
  show(data.record);
  data.events.forEach(line);
  if (!data.live) return;
  const es = openStream(`/api/runs/${encodeURIComponent(id)}/events?from=${data.events.length}`);
  es.addEventListener("line", e => line(JSON.parse(e.data)));
  es.addEventListener("done", e => { es.close(); show(JSON.parse(e.data)); });
  es.onerror = () => {
    es.close();
    if (!head.isConnected) return;
    head.append(el("div.error.connection-lost", "Lost the connection to the server, so this page stopped updating. ",
      "The run may still be going. ", el("button", { type: "button", onclick: () => location.reload() }, "Reload")));
  };
}

function outcome(rec) {
  const box = el("div");
  box.append(el("h2", "Result"));
  if (!DONE.has(rec.status)) {
    const why = {
      "finished with denials": "A tool was denied (see the list). The report may be incomplete.",
      "budget reached": "The budget cap was reached. Partial files are listed, never deleted.",
      "timed out": "The time limit was reached and the run was stopped. Partial files are listed.",
      "cancelled": "Cancelled. Partial files are listed, never deleted.",
      "no report": "The run wrote no report. Its last text is below.",
      "report has check failures": "A written report fails claims-check or drift-check.",
      "not shareable": "The --share version failed share-check; it must not be shared.",
      "interrupted": "The server stopped while this run was going (a run's processes stop with the server), or its process can no longer be shown to be the one the run started.",
      "failed": "The run failed. Its last text and error output are below.",
    }[rec.status];
    if (why) box.append(el("p", why));
    if (rec.status !== "done") box.append(el("p.muted", "Resume it in a terminal: ", el("code", rec.resume)));
  }
  if (rec.deleted && rec.deleted.length) {
    box.append(el("h3", "Reports deleted by the run"), el("ul", rec.deleted.map(f => el("li", el("code", f)))));
  }
  if (rec.denials && rec.denials.length) {
    box.append(el("h3", "Denied"), el("ul", rec.denials.map(d => el("li", el("code", d.tool), " ", d.input))));
  }
  if (rec.files && rec.files.length) {
    box.append(el("h3", "Reports written"));
    box.append(el("ul", rec.files.map(f => {
      const c = (rec.checks || {})[f] || {};
      return el("li", el("a", { href: href("report", ...f.split("/")) }, f), " ",
        c.claims && c.claims.other_config
          ? el("span", " claims ", el("span.badge.other-config-badge", { title: c.claims.output }, "other config, not re-checked"))
          : c.claims ? el("span", " claims ", statusBadge(c.claims.ok ? "ok" : "fail")) : null,
        c.drift ? el("span", " drift ", statusBadge(c.drift.ok ? "ok" : "fail")) : null,
        c.share ? el("span", ` share (${c.share.audience}) `, statusBadge(c.share.ok ? "pass" : "fail")) : null,
        el("details", el("summary", "check output"),
          ...["claims", "drift", "share"].filter(k => c[k]).map(k => el("pre", `${k}:\n${c[k].output}`))));
    })));
  }
  if (rec.last_text) box.append(el("h3", "Last text from the run"), el("pre", rec.last_text));
  if (rec.stderr_tail) box.append(el("details", el("summary", "error output"), el("pre", rec.stderr_tail)));
  return box;
}
