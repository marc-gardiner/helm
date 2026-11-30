// Shared helpers for the views. No framework, no network beyond this server.
// Build DOM with el(); never put text from the API into innerHTML. The one exception is
// report HTML the server renders (it escapes everything but <br/>), set via setTrustedHtml().

// The session token. The server prints a link ending /?token=<t>; on that first load
// the page keeps the token in localStorage (scoped to this origin, so to this port: no other
// local server can read it, unlike a cookie), takes it out of the address bar, and sends it as
// the X-Helm-Token header on every /api request. No cookie is used.
const TOKEN_KEY = "helm-ui-token";
let sessionToken = null;

function readToken() {
  const url = new URL(location.href);
  const fromUrl = url.searchParams.get("token");
  if (fromUrl) {
    sessionToken = fromUrl;
    try { localStorage.setItem(TOKEN_KEY, fromUrl); } catch (e) { /* storage blocked: kept for this page only */ }
    url.searchParams.delete("token");
    history.replaceState(history.state, "", url.pathname + url.search + url.hash);
    return;
  }
  try { sessionToken = localStorage.getItem(TOKEN_KEY); } catch (e) { sessionToken = null; }
}
readToken();

function authHeaders(extra) {
  return Object.assign({}, extra || {}, sessionToken ? { "X-Helm-Token": sessionToken } : {});
}

async function answer(r) {
  const data = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok) {
    const err = new Error(data.error || `HTTP ${r.status}`);
    err.status = r.status;
    throw err;
  }
  return data;
}

export async function api(path) {
  return answer(await fetch(path, { credentials: "omit", headers: authHeaders() }));
}

export async function post(path, body) {
  return answer(await fetch(path, {
    method: "POST", credentials: "omit",
    headers: authHeaders({ "Content-Type": "application/json" }), body: JSON.stringify(body || {}),
  }));
}

// Server-sent events over fetch, so the token header goes with them (EventSource can't send
// headers). Returns { addEventListener(name, fn), close(), onerror }; each listener gets
// { type, data } like a MessageEvent. onerror is called once if the stream fails or ends
// before close(). No reconnect: the caller decides.
export function openStream(url) {
  const listeners = {};
  const ctrl = new AbortController();
  const stream = {
    onerror: null,
    closed: false,
    addEventListener(name, fn) { (listeners[name] = listeners[name] || []).push(fn); },
    close() { stream.closed = true; ctrl.abort(); },
  };
  const deliver = frame => {
    let type = "message";
    const data = [];
    for (const line of frame.split("\n")) {
      if (!line || line.startsWith(":")) continue;
      const c = line.indexOf(":");
      const field = c < 0 ? line : line.slice(0, c);
      let value = c < 0 ? "" : line.slice(c + 1);
      if (value.startsWith(" ")) value = value.slice(1);
      if (field === "event") type = value;
      else if (field === "data") data.push(value);
    }
    if (!data.length) return;
    for (const fn of listeners[type] || []) {
      if (stream.closed) return;
      fn({ type, data: data.join("\n") });
    }
  };
  (async () => {
    try {
      const r = await fetch(url, { credentials: "omit", cache: "no-store", signal: ctrl.signal,
        headers: authHeaders({ Accept: "text/event-stream" }) });
      if (!r.ok || !r.body) throw new Error(`HTTP ${r.status}`);
      const reader = r.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf = (buf + decoder.decode(value, { stream: true })).replace(/\r\n/g, "\n");
        let i;
        while (!stream.closed && (i = buf.indexOf("\n\n")) >= 0) {
          deliver(buf.slice(0, i));
          buf = buf.slice(i + 2);
        }
        if (stream.closed) return;
      }
      if (!stream.closed) throw new Error("the event stream ended");
    } catch (e) {
      if (!stream.closed && typeof stream.onerror === "function") stream.onerror(e);
    }
  })();
  return stream;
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

// Text that may hold Markdown code spans (`like.this`), as nodes: each span becomes <code>, the
// rest stays plain text. Used for summary and Figures text the API gives as written in a report.
export function codeText(text) {
  const parts = String(text ?? "").split(/(`+[^`]+`+)/);
  return parts.filter(p => p !== "").map(p => /^`+[^`]+`+$/.test(p) ? el("code", p.replace(/^`+|`+$/g, "")) : p);
}

// A SKILL.md description up to its "Activate on …" / "Activate when …" trigger phrases, which are
// written for the model, not for a person choosing a skill. [short, the trigger part or ""].
export function skillDescription(text) {
  const t = String(text || "").trim();
  const m = t.match(/\s*\bActivate (?:on|when|whenever)\b/);
  return m ? [t.slice(0, m.index).trim(), t.slice(m.index).trim()] : [t, ""];
}

// A config label and its path, once when they are the same text ("example (path)" otherwise).
export function configLabel(label, path) {
  return !path || label === path ? String(label || path || "") : `${label} (${path})`;
}

export function href(view, ...parts) {
  return "#/" + [view, ...parts.map(p => encodeURIComponent(p))].join("/");
}
