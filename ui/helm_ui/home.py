"""Home: what needs attention (plans/helm-ui.md, "Home"). Lists, not scores: every line comes
from a report, a script's facts or check-config, and links back to where it came from.

Settings: [home] in ui/home.toml (committed defaults), then .helm-ui/settings.json "home".
With real data nothing runs on page load: script panels show the last cached value.
"""

import datetime as dt
import tomllib
from concurrent.futures import ThreadPoolExecutor

from . import checks, figures, inventory, reports
from .core import UI, route

DEFAULTS = {"horizon_days": 14, "stale_days": 14, "pinned": []}


def settings(ctx):
    out = dict(DEFAULTS)
    try:
        out.update(tomllib.loads((UI / "home.toml").read_text(encoding="utf-8")).get("home") or {})
    except (OSError, tomllib.TOMLDecodeError):
        pass
    own = ctx.read_state("settings.json", {}) or {}
    out.update(own.get("home") or {})
    return out


def _when(iso):
    """An ISO time as an aware datetime (a naive one is local time), or None."""
    try:
        d = dt.datetime.fromisoformat(str(iso))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.astimezone()


def _date(text):
    try:
        return dt.date.fromisoformat(str(text)[:10])
    except (TypeError, ValueError):
        return None


def latest_by_skill(entries):
    """skill -> its newest report (by As of, then file time). Reports only, matched skills only."""
    out = {}
    for e in entries:
        if not e.get("is_report") or not e.get("skill") or e["skill"] == "unmatched":
            continue
        key = (str(e.get("as_of") or ""), e.get("mtime_ns") or 0)
        best = out.get(e["skill"])
        if best is None or key > (str(best.get("as_of") or ""), best.get("mtime_ns") or 0):
            out[e["skill"]] = e
    return out


def reports_by_skill(entries, limit=5):
    out = {}
    for e in sorted(entries, key=lambda e: (str(e.get("as_of") or ""), e.get("mtime_ns") or 0), reverse=True):
        if e.get("is_report") and e.get("skill") and e["skill"] != "unmatched":
            lst = out.setdefault(e["skill"], [])
            if len(lst) < limit:
                lst.append({"id": e["id"], "title": e.get("title"), "as_of": e.get("as_of"), "tier": e.get("tier")})
    return out


def last_read(entries):
    """key -> {id, as_of} of the newest report whose Sources: line lists the key."""
    out = {}
    for e in entries:
        for k in e.get("sources") or []:
            cur = out.get(k)
            if cur is None or (str(e.get("as_of") or ""), e.get("modified") or "") > (str(cur["as_of"] or ""), cur["modified"] or ""):
                out[k] = {"id": e["id"], "as_of": e.get("as_of"), "modified": e.get("modified")}
    return out


def decisions(latest):
    out = []
    for skill, e in sorted(latest.items()):
        text = (e.get("decisions") or "").strip()
        if not text or text.lower().lstrip("*_ ").startswith(("none", "no decision", "n/a")):
            continue
        out.append({"skill": skill, "id": e["id"], "title": e.get("title"), "as_of": e.get("as_of"), "text": text})
    return out


def stale(ctx, latest, stale_days):
    """Per skill: its latest report's As of is older than today minus stale_days, or a file/glob/docs
    source it lists changed after the report was written. command/mcp sources: can't tell."""
    rows = {r["key"]: r for r in inventory.sources(ctx).get("sources", [])}
    cutoff = ctx.today - dt.timedelta(days=int(stale_days))
    out = []
    for skill, e in sorted(latest.items()):
        reasons, cant_tell = [], []
        as_of = _date(e.get("as_of"))
        if as_of and as_of < cutoff:
            reasons.append(f"as of {as_of.isoformat()}, older than {int(stale_days)} days")
        written = _when(e.get("modified"))
        for k in e.get("sources") or []:
            r = rows.get(k) or {}
            if r.get("kind") in ("command", "mcp"):
                cant_tell.append(k)
                continue
            newest = _when(r.get("newest_file"))
            if newest and written and newest > written:
                reasons.append(f"{k} changed after the report was written")
        if reasons:
            out.append({"skill": skill, "id": e["id"], "title": e.get("title"), "as_of": e.get("as_of"),
                        "reasons": reasons, "cant_tell": cant_tell})
    return out


def pinned(ctx, items):
    def one(p):
        script, args = p.get("script"), [str(a) for a in p.get("args") or []]
        r = figures.run(ctx, script, args, allow_run=ctx.auto_checks)
        facts = r.get("facts") or {}
        return {"title": p.get("title") or script, "script": script, "args": args,
                "facts": [{"id": f, "value": facts[f] if f in facts else None, "known": f in facts}
                          for f in p.get("facts") or []],
                "tier": r.get("tier"), "tier_note": r.get("tier_note"), "ran_at": r.get("ran_at"),
                "not_run": r.get("not_run"), "stale": r.get("stale"), "refused": r.get("refused"),
                "error": r.get("error")}
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(one, items))


def coming_up(ctx, horizon):
    r = figures.run(ctx, "ops-dates", ["--horizon", str(int(horizon))], allow_run=ctx.auto_checks)
    data = r.get("json") or {}
    items = [{k: i.get(k) for k in ("date", "title", "type", "source")} for i in data.get("items") or []]
    items.sort(key=lambda i: str(i.get("date") or ""))
    return {"items": items, "script": "ops-dates", "args": ["--horizon", str(int(horizon))],
            "tier": r.get("tier"), "ran_at": r.get("ran_at"), "not_run": r.get("not_run"),
            "stale": r.get("stale"), "error": r.get("error") if not r.get("refused") else r.get("error"),
            "no_data": data.get("no_data") or []}


@route("GET", "/api/home")
def api_home(ctx, req):
    s = settings(ctx)
    entries = reports.index(ctx)
    latest = latest_by_skill(entries)
    risk = latest.get("risk-scan")
    health = inventory.config_health(ctx)
    return {
        "config": ctx.summary(),
        "reports": sum(1 for e in entries if e.get("is_report") or e.get("error")),
        "output_dir": str(ctx.output_dir),
        "settings": {"horizon_days": s["horizon_days"], "stale_days": s["stale_days"]},
        "decisions": decisions(latest),
        "coming_up": coming_up(ctx, s["horizon_days"]),
        "risks": {"id": risk["id"], "title": risk.get("title"), "as_of": risk.get("as_of"),
                  "summary": risk.get("summary") or []} if risk else None,
        "stale": stale(ctx, latest, s["stale_days"]),
        # with test data, Home queues the checks it is missing, as the Reports screen does
        "failing": checks.panel(ctx, start=ctx.auto_checks),
        "config_health": {"errors": len(health.get("errors") or []), "warnings": len(health.get("warnings") or []),
                          "checked_at": health.get("checked_at")},
        "pinned": pinned(ctx, s.get("pinned") or []),
    }
