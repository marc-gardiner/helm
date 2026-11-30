// Run history (Phase 2): every UI-started run, newest first.
import { api, clear, el, href, statusBadge, table, tierBadge, when } from "../lib.js";

export const nav = { title: "Runs", order: 60 };

export async function render(main) {
  const [{ runs }, status] = await Promise.all([api("/api/runs"), api("/api/runs/status")]);
  const c = status.claude;
  clear(main,
    el("h1", "Runs"),
    el("p.muted", c.available
      ? `Claude Code ${c.version}${c.fake ? " (fake, for tests)" : ""}. Start a run from a skill's card on the Skills screen. ` +
        `Default model ${status.settings.model}, cap $${status.settings.budget_usd}, limit ${status.settings.timeout_minutes} minutes.`
      : `Runs are off: ${c.reason}`),
    runs.length ? table(["Started", "Skill", "Status", "Cost", "Tier", "Reports", "Checks"], runs.map(r => {
      if (r.broken) {
        return [el("a", { href: href("run", r.id) }, r.id), el("span.muted", "record can't be read"),
          statusBadge(r.status), "—", "—", "—", "—"];
      }
      const checks = Object.values(r.checks || {});
      const bad = checks.filter(x => !x.claims?.ok || !x.drift?.ok || (x.share && !x.share.ok)).length;
      return [
        el("a", { href: href("run", r.id) }, when(r.started)),
        el("code", `/${r.skill} ${r.args || ""}`.trim()),
        el("span", statusBadge(r.status), (r.warnings || []).length ? el("span.muted", { title: r.warnings.join("\n") }, " (warnings)") : null),
        r.cost_usd == null ? "—" : `$${Number(r.cost_usd).toFixed(2)}`,
        r.tier ? tierBadge(r.tier) : "—",
        (r.files || []).length ? el("span", r.files.map(f => el("div", el("a", { href: href("report", ...f.split("/")) }, f)))) : "none",
        checks.length ? statusBadge(bad ? "fail" : "ok") : "—",
      ];
    })) : el("p", "No runs yet."),
  );
}
