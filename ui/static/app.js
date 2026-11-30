// The shell: top bar, nav and a hash router. Each screen is static/views/<name>.js, listed by
// /api/meta, and exports:
//   export const nav = { title: "Reports", order: 20 }   // or null: reachable by link only
//   export async function render(main, args, app)        // args: the hash path after #/<name>/
// so a new screen is one new file, with no change here.
import { api, clear, el, errorBox } from "./lib.js";

const app = { meta: null, views: {} };

async function start() {
  scrollTables(document.getElementById("view"));
  try {
    app.meta = await api("/api/meta");
  } catch (e) {
    // 403 here means no token, or one from another server: say how to get the right one.
    clear(document.getElementById("view"), e.status === 403
      ? el("div.error.auth", "Open the link ", el("code", "python ui/server.py"), " printed (it has a one-time token).")
      : errorBox(e));
    return;
  }
  topbar(app.meta.config);
  const mods = await Promise.all(app.meta.views.map(async name => {
    try { return [name, await import(`./views/${name}.js`)]; }
    catch (e) { console.error(`view ${name}:`, e); return [name, null]; }
  }));
  for (const [name, mod] of mods) if (mod) app.views[name] = mod;
  const nav = document.getElementById("nav");
  Object.entries(app.views)
    .filter(([, m]) => m.nav)
    .sort((a, b) => (a[1].nav.order ?? 99) - (b[1].nav.order ?? 99))
    .forEach(([name, m]) => nav.append(el("a", { href: `#/${name}`, dataset: { view: name } }, m.nav.title)));
  window.addEventListener("hashchange", route);
  route();
}

function topbar(cfg) {
  const box = document.getElementById("config");
  clear(box,
    el("span.badge.config", { title: `Config file: ${cfg.path}` }, `Config: ${cfg.label}`),
    el("span.muted", ` As of ${cfg.today}`),
    cfg.error ? el("span.badge.status-error", cfg.error) : null,
  );
  const real = document.getElementById("realdata");
  if (cfg.real_data && cfg.real_data.length) {
    real.hidden = false;
    clear(real, el("strong", "REAL DATA"), " — nothing re-runs on page load; use the Re-check buttons. ",
      el("span.muted", `(${cfg.real_data.join("; ")})`));
    box.append(el("span.badge.realdata-badge", "real data"));
  }
}

// A wide table scrolls inside its own box instead of stretching the page: every table a
// screen draws (or a report's HTML holds) is wrapped in div.table-scroll as it is added.
function scrollTables(root) {
  const wrap = t => {
    const parent = t.parentElement;
    if (!parent || parent.classList.contains("table-scroll")) return;
    const box = el("div.table-scroll");
    parent.insertBefore(box, t);
    box.append(t);
  };
  new MutationObserver(records => {
    for (const r of records) for (const n of r.addedNodes) {
      if (n.nodeType !== 1) continue;
      if (n.tagName === "TABLE") wrap(n);
      else n.querySelectorAll("table").forEach(wrap);
    }
  }).observe(root, { childList: true, subtree: true });
}

async function route() {
  const hash = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
  const [name, ...rest] = hash.split("/");
  const fallback = app.views.home ? "home" : Object.keys(app.views)[0];
  const unknown = name !== "" && !app.views[name];
  const view = app.views[name] ? name : fallback;
  // A screen that isn't in the nav names the nav item it belongs under (`export const navUnder`):
  // a report and a fact sit under Reports, a run under Runs.
  const mod = app.views[view];
  const active = unknown ? null : (mod && !mod.nav && mod.navUnder) || view;
  for (const a of document.querySelectorAll("#nav a")) a.classList.toggle("active", a.dataset.view === active);
  // Each navigation draws into its own box. A slower screen that finishes after the user
  // has moved on draws into a box that is no longer on the page, so it can't cover the new one.
  const box = el("div.screen", el("p.muted", "Loading…"));
  clear(document.getElementById("view"), box);
  if (!view) { clear(box, el("p", "No screens installed.")); return; }
  if (unknown) {
    clear(box, el("h1", "No such screen"),
      el("p", "Nothing here is called ", el("code", `#/${hash}`), ". ",
        el("a", { href: `#/${fallback}` }, "Go to Home"), " or pick a screen above."));
    return;
  }
  try {
    await app.views[view].render(box, view === name ? rest : [], app);
  } catch (e) {
    if (box.isConnected) clear(box, e && e.status === 404 ? notFound(mod, rest, e) : errorBox(e));
  }
}

// A 404 on a screen that names what it shows (`export const notFound = { noun, back: [view, text] }`):
// say what was asked for and link back, instead of a bare "no such report".
function notFound(mod, rest, e) {
  const nf = mod && mod.notFound;
  if (!nf) return errorBox(e);
  const asked = rest.join("/");
  return el("div.not-found",
    el("h1", `No such ${nf.noun}`),
    el("p", asked ? ["There is no ", nf.noun, " named ", el("code", asked), nf.where ? ` ${nf.where}` : "", "."] : e.message),
    el("p", el("a", { href: `#/${nf.back[0]}` }, nf.back[1])));
}

start();
