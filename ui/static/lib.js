// Shared helpers for the views. No framework, no network beyond this server.
// Build DOM with el(); never put text from the API into innerHTML. The one exception is
// report HTML the server renders (it escapes everything but <br/>), set via setTrustedHtml().

export async function api(path) {
  const r = await fetch(path, { credentials: "same-origin" });
  const data = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}

export async function post(path, body) {
  const r = await fetch(path, {
    method: "POST", credentials: "same-origin",
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}),
  });
  const data = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}

// el("div.card#id", {title: "x", onclick: fn}, child, "text", [more children])
export function el(spec, attrs, ...kids) {
  const [tagAndClasses, id] = spec.split("#");
  const [tag, ...classes] = tagAndClasses.split(".");
  const node = document.createElement(tag || "div");
  if (classes.length) node.className = classes.join(" ");
  if (id) node.id = id;
  if (attrs && (typeof attrs !== "object" || attrs instanceof Node || Array.isArray(attrs))) {
    kids.unshift(attrs); attrs = null;
  }
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
    else if (k === "dataset") Object.assign(node.dataset, v);
    else if (k === "text") node.textContent = v;
    else node.setAttribute(k, v === true ? "" : v);
  }
  append(node, kids);
  return node;
}

function append(node, kids) {
  for (const k of kids.flat(Infinity)) {
    if (k === undefined || k === null || k === false) continue;
    node.append(k instanceof Node ? k : document.createTextNode(String(k)));
  }
}

export function clear(node, ...kids) { node.replaceChildren(); append(node, kids); return node; }

// Report HTML from /api/reports/<id> only: the server's renderer escapes all HTML but <br/>.
export function setTrustedHtml(node, html) { node.innerHTML = html; return node; }

export function link(href, text, cls) { return el(`a${cls ? "." + cls : ""}`, { href }, text); }

export const TIERS = ["private", "internal", "shareable"];

export function tierBadge(tier) {
  const t = TIERS.includes(tier) ? tier : "unknown";
  const label = t === "unknown" ? "tier unknown (private)" : t;
  return el(`span.badge.tier-${t}`, { title: `Sharing tier: ${label}` }, label);
}

export function statusBadge(status) {
  return el(`span.badge.status-${String(status || "unchecked").replace(/[^a-z-]/gi, "")}`, status || "unchecked");
}

export function errorBox(e) { return el("div.error", String(e && e.message ? e.message : e)); }

export function table(headers, rows, opts = {}) {
  const t = el("table" + (opts.cls ? "." + opts.cls : ""));
  t.append(el("thead", el("tr", headers.map(h => el("th", h)))));
  const body = el("tbody");
  for (const r of rows) body.append(r instanceof Node ? r : el("tr", r.map(c => el("td", c))));
  t.append(body);
  return t;
}

export function when(iso) {
  if (!iso) return "never";
  const d = new Date(iso);
  return isNaN(d) ? iso : d.toLocaleString();
}

export function href(view, ...parts) {
  return "#/" + [view, ...parts.map(p => encodeURIComponent(p))].join("/");
}
