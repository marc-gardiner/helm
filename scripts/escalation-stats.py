#!/usr/bin/env python3
"""Escalation, review-action, alert-routing and on-call-cover figures for incident-review.

    python scripts/escalation-stats.py [--config PATH]            # human tables
    python scripts/escalation-stats.py --json                     # every result
    python scripts/escalation-stats.py --fact escalations.pickup-breaches   # one value
    python scripts/escalation-stats.py --facts                    # every fact id and value

Reads, through the config (--config, else HELM_CONFIG, local, example) and
scripts/load-source.py:

  incidents.escalations  top-priority escalations (treated as incidents)
  policies.incident      pickup SLA, update interval, channel rule, severity triggers
  incidents.reviews      PIR / RCA / retro pages and their actions
  work.tickets           to match each review action to its ticket
  alerts.rules           alert owner, route, fires and actions
  org.ownership-claims   who owns each alert's service (and, when one is in
                         output_dir, the newest world-model snapshot `world-model-<date>.json`
                         that check-snapshot.py passes; units match with or
                         without world-model's `system:` / `repo:` prefix)
  incidents.oncall-rota  who is on call each week, and the pools
  people.leave           booked leave, against the rota
  people.names           to turn the rota's display names into person ids
                         (a rota name it doesn't know is shown as "unmatched", never
                         as the name; with it `none`, the leave-clash and short-pool
                         figures are left out)
  calendar.business-events  the release freeze (the event with `freeze: true`), so
                         holiday and freeze cover are read together; with no data,
                         no freeze event, or a bad one, the window is "unknown"
                         (oncall.freeze-* left out), never guessed

A key that is `none` or missing, or one the script can't read as JSON (a `docs`
source, a Markdown file, an `mcp` source), is reported as "no data for <key>" and the
figures that need it are left out (their --fact exits 1). Person ids only,
never display names. Never reads the private-only `customer` / `customer_impact`
fields. A timestamp with no UTC offset is read as UTC; a `today` may be a
quoted string or an unquoted TOML date. Read-only. Standard library only.

Rules (the same ones mock-data/README.md "Planted for tests" states):
  pickup breach   first_response - created > pickup_sla_hours[priority]; with no
                  first_response, resolved (or today 00:00Z for an open one) - created
  update gap      longest gap between first response, updates and resolved (or
                  today 00:00Z for an open one) > update_interval_hours[priority];
                  an update after the end (posted once resolved) doesn't count
  as-of           an escalation created after today 00:00Z is listed but not
                  measured (no pickup, gap or breach; a note names it)
  no channel      priority in channel_required and no `channel`
  trigger miss    pickup later than the severity trigger's within_minutes
  action status   ticket done -> done; not done and not updated for 30+ days ->
                  stale; other not-done -> open; no ticket -> never tracked;
                  a ticket key that isn't in work.tickets -> ticket not found
  unrouted alert  no owner_team and no route
  noisy alert     fires_30d >= 50 and actioned_30d <= 2
  leave clash     a rota week's primary or secondary has leave on any day of
                  that week (week_of to week_of + 6 days)
  freeze week     a rota week with any day (week_of to week_of + 6) inside the freeze
"""

import argparse
import datetime as dt
import importlib.util
import json
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)
_spec = importlib.util.spec_from_file_location("team_data", REPO / "scripts" / "team_data.py")
td = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(td)  # the snapshot readers, shared with bus-factor and paydown-check

STALE_DAYS = 30
NOISY_FIRES = 50
NOISY_ACTIONED = 2
HEALTHY_POOL = 4
KEYS = ("incidents.escalations", "policies.incident", "incidents.reviews", "work.tickets",
        "alerts.rules", "org.ownership-claims", "incidents.oncall-rota", "people.leave", "people.names",
        "calendar.business-events")
sys.path.insert(0, str(REPO / "scripts"))
import fact_tool as ft  # noqa: E402  (the freeze event rule, shared with release-readiness and capacity-hours)


# -- helpers ---------------------------------------------------------------

def utc(s):
    """An ISO 8601 timestamp as an aware datetime; one with no offset is read as UTC (HB-206)."""
    d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def hours(a, b):
    return (b - a).total_seconds() / 3600


def r2(x):
    return None if x is None else round(x, 2)


def median(xs):
    xs = [x for x in xs if x is not None]
    return r2(statistics.median(xs)) if xs else None


def today_of(cfg):
    t = cfg.get("today")
    if isinstance(t, dt.datetime):  # a TOML datetime (unquoted) is a date too; keep the day
        return t.date()
    if isinstance(t, dt.date):  # an unquoted TOML date is already a date (HB-200)
        return t
    return dt.date.fromisoformat(str(t)) if t else dt.date.today()


def is_placeholder(data):
    """True when load-source.py gave a stand-in instead of data: a `docs` source or a non-JSON
    file (`files` is a list of paths), a non-JSON command (`stdout`) or an `mcp` source. The
    script can't compute from these, so the key counts as "no data", never as empty (HB-203;
    the same test as fact_tool.is_placeholder)."""
    if not isinstance(data, dict) or "drop_fields" not in data:
        return False
    return isinstance(data.get("files"), list) or "stdout" in data or "mcp" in data


def load_all(cfg):
    """{key: data or None}; None means no data (none, missing, or unreadable)."""
    out, notes = {}, []
    for key in KEYS:
        try:
            data = ls.load(key, cfg)
        except ls.SourceError as e:
            out[key] = None
            notes.append(f"no data for {key} ({e})")
            continue
        if not isinstance(data, dict) or data.get("none") or is_placeholder(data):
            out[key] = None  # a docs / non-JSON / mcp source is no data too, never an empty list (HB-203)
            notes.append(f"no data for {key}")
        else:
            out[key] = data
    return out, notes


# -- escalations against the policy ---------------------------------------

def escalation_rows(escs, policy, now):
    pickup_sla = policy.get("pickup_sla_hours") or {}
    update_int = policy.get("update_interval_hours") or {}
    channel_req = set(policy.get("channel_required") or [])
    triggers = {t["severity"]: t for t in policy.get("severity_triggers") or []}
    rows = []
    for e in escs:
        created = utc(e["created"])
        end = utc(e["resolved"]) if e.get("resolved") else now
        first = utc(e["first_response"]) if e.get("first_response") else None
        # No first response logged: the resolution was the first human response (policies.incident:
        # "pickup = first human response"), so a closed escalation's pickup stops there; an open one
        # still counts to today (HB-205).
        pickup = hours(created, first if first else end)
        # Only updates while the escalation was open count: a note added after it was resolved (an
        # RCA link) is not an open gap (policies.incident: "while the escalation is open"; HB-217).
        updates = sorted(u for u in (utc(x) for x in e.get("updates") or []) if u <= end)
        points = ([first] if first else [created]) + updates + [end]
        gap = max((hours(a, b) for a, b in zip(points, points[1:])), default=0.0)
        # Created after the as-of moment (today 00:00Z): it did not exist yet as of the report's date,
        # so its pickup and update gap are unknown, not negative. Listed, never measured (HB-216).
        after = created > now
        if after:
            pickup = gap = None
        prio, sev = e.get("priority"), e.get("severity")
        trig = triggers.get(sev)
        row = {
            "key": e["key"], "team": e.get("team"), "type": e.get("type"), "priority": prio,
            "severity": sev, "product": e.get("product"), "status": e.get("status"),
            "open": not e.get("resolved"),
            "created_after_as_of": after,
            "pickup_hours": r2(pickup), "pickup_sla_hours": pickup_sla.get(prio),
            "pickup_breach": not after and prio in pickup_sla and pickup > pickup_sla[prio],
            "longest_update_gap_hours": r2(gap), "update_interval_hours": update_int.get(prio),
            "update_gap_breach": not after and prio in update_int and gap > update_int[prio],
            "channel": e.get("channel"),
            "no_channel": prio in channel_req and not e.get("channel"),
            "resolve_hours": r2(hours(created, utc(e["resolved"]))) if e.get("resolved") else None,
            "trigger_within_minutes": trig.get("within_minutes") if trig else None,
            "trigger_miss": not after and bool(trig) and pickup * 60 > trig["within_minutes"],
            "source": e.get("source", e["key"]),
            "_pickup": pickup,
            "_resolve": hours(created, utc(e["resolved"])) if e.get("resolved") else None,
        }
        rows.append(row)
    return rows


def cut(rows, field):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(field) or "none", []).append(r)
    out = []
    for name in sorted(groups):
        g = groups[name]
        out.append({
            field: name, "count": len(g),
            "median_pickup_hours": median(r["_pickup"] for r in g),
            "median_resolve_hours": median(r["_resolve"] for r in g),
            "breaches": sum(1 for r in g if r["pickup_breach"] or r["update_gap_breach"] or r["no_channel"]),
        })
    return out


def severity_paths(policy, rows, rota):
    out = []
    for t in policy.get("severity_triggers") or []:
        sev_rows = [r for r in rows if r["severity"] == t["severity"]]
        out.append({
            "severity": t["severity"], "escalate_to": t.get("escalate_to", []),
            "within_minutes": t.get("within_minutes"), "escalations": len(sev_rows),
            "trigger_misses": sorted(r["key"] for r in sev_rows if r["trigger_miss"]),
            "source": t.get("source"),
        })
    rota_path = (rota or {}).get("escalation_policy")
    return {"policy": out, "rota_escalation_policy": rota_path}


# -- review actions --------------------------------------------------------

def action_rows(reviews, tickets, today):
    by_key = {t["key"]: t for t in tickets}
    rows = []
    for rev in reviews:
        for i, a in enumerate(rev.get("actions") or [], 1):
            tk = a.get("ticket")
            t = by_key.get(tk) if tk else None
            if not tk:
                status, days = "never tracked", None
            elif t is None:
                status, days = "ticket not found", None
            else:
                days = (today - dt.date.fromisoformat(t["updated"][:10])).days
                if t.get("status_category") == "done":
                    status = "done"
                elif days >= STALE_DAYS:
                    status = "stale"
                else:
                    status = "open"
            rows.append({
                "review": rev["id"], "kind": rev.get("kind"), "action": i, "text": a.get("text"),
                "owner_id": a.get("owner_id"), "ticket": tk, "ticket_status": t.get("status") if t else None,
                "days_since_update": days, "status": status,
                "escalation_keys": rev.get("escalation_keys", []), "source": rev.get("source"),
            })
    return rows


# -- alerts and who owns them ---------------------------------------------

def find_snapshot(cfg, skipped=None):
    """(path, snapshot) or (None, None): team_data's reader, so every script picks the same file
    (the newest valid `world-model-<date>.json` in <output_dir> itself)."""
    if not cfg.get("output_dir"):
        return None, None
    found = td.find_snapshot(cfg, skipped)
    return found if found else (None, None)


def claimed_owner(claims, unit):
    """(owner or None, state, sources): state is agreed / conflict / no owner / no claim."""
    mine = [c for c in claims if c.get("unit_id") == unit and c.get("unit_kind") in ("system", "repo")]
    if not mine:
        return None, "no claim", []
    owners = {c.get("owner_team") for c in mine if c.get("owner_team")}
    sources = [f"{c.get('source')}={c.get('owner_team')}" for c in mine]
    if not owners:
        return None, "no owner", sources
    if len(owners) > 1:
        return None, "conflict", sources
    return owners.pop(), "agreed", sources


def snapshot_owner(snap, unit):
    if not snap:
        return None
    # world-model.py writes `system:x` / `repo:x`; an alert names the service `x` (HB-218).
    u = td.snapshot_unit(snap, unit)
    if u is None:
        u = next((u for u in snap.get("units") or [] if isinstance(u, dict)
                  and u.get("kind") in ("system", "repo") and unit and unit in (u.get("repo"), u.get("path"))), None)
    if u is not None:
        return {"owner_team": u.get("owner_team"),
                "conflict": any(c.get("unit") == u.get("id") for c in snap.get("conflicts") or [])}
    return {"owner_team": None, "conflict": False, "missing": True}


def alert_rows(alerts, claims, snap):
    rows = []
    for a in alerts:
        owner, state, sources = claimed_owner(claims or [], a.get("service"))
        has_owner, has_route = bool(a.get("owner_team")), bool(a.get("route"))
        row = {
            "id": a["id"], "name": a.get("name"), "service": a.get("service"),
            "owner_team": a.get("owner_team"), "route": a.get("route"),
            "fires_30d": a.get("fires_30d", 0), "actioned_30d": a.get("actioned_30d", 0),
            "action_rate_pct": round(100 * a.get("actioned_30d", 0) / a["fires_30d"]) if a.get("fires_30d") else None,
            "unrouted": not has_owner and not has_route,
            "half_routed": has_owner != has_route,
            "noisy": a.get("fires_30d", 0) >= NOISY_FIRES and a.get("actioned_30d", 0) <= NOISY_ACTIONED,
            "claims_owner": owner, "claims_state": state if claims is not None else "no data",
            "claims_sources": sources,
            "owner_differs_from_claims": bool(owner and has_owner and owner != a.get("owner_team")),
            "source": a.get("source"),
        }
        if snap is not None:
            row["snapshot"] = snapshot_owner(snap, a.get("service"))
        rows.append(row)
    return rows


# -- on-call cover vs leave -----------------------------------------------

def name_to_id(names):
    people = (names or {}).get("people") or {}
    if isinstance(people, list):
        people = {p.get("id"): p.get("name") for p in people if isinstance(p, dict)}
    back = {}
    for pid, name in people.items():
        if name:
            back[name.casefold()] = pid
        back[pid.casefold()] = pid
    return back


UNMATCHED = "unmatched (not in people.names)"


def as_id(who, back):
    """The person id for a rota name. A name people.names doesn't know becomes UNMATCHED, never the
    name itself: the rota holds display names, and they must not reach the output (HB-207)."""
    if not who:
        return None
    return back.get(str(who).casefold(), UNMATCHED)


def cover_rows(rota, leave, names):
    back = name_to_id(names)
    # Leave is whole days: a datetime ("2026-09-09T00:00:00") is cut to its date (HB-226).
    leaves = [(l["person_id"], dt.date.fromisoformat(str(l["start"])[:10]),
               dt.date.fromisoformat(str(l["end"])[:10]), l)
              for l in (leave or {}).get("leave") or []]
    pools = (rota or {}).get("pools") or {}
    weeks, clashes = [], []
    for w in (rota or {}).get("rota") or []:
        start = dt.date.fromisoformat(w["week_of"])
        end = start + dt.timedelta(days=6)

        def away(pid):
            if pid == UNMATCHED:
                return []
            return [l for p, s, e, l in leaves if p == pid and s <= end and e >= start]

        squad = w.get("squad")
        entry = {"week_of": w["week_of"], "squad": squad, "unassigned": not squad and not w.get("primary"),
                 "primary": as_id(w.get("primary"), back), "secondary": as_id(w.get("secondary"), back)}
        for role in ("primary", "secondary"):
            pid = entry[role]
            for l in away(pid) if pid else []:
                clashes.append({"week_of": w["week_of"], "squad": squad, "role": role, "person_id": pid,
                                "leave": f"{l['start']} to {l['end']}", "source": l.get("source")})
        pool_status = []
        for sq, pool in pools.items():
            members = [as_id(m, back) for m in pool.get("responders") or []]
            out = sorted(m for m in members if away(m))
            pool_status.append({"squad": sq, "size": len(members), "on_leave": len(out),
                                "available": len(members) - len(out)})
        entry["pools"] = pool_status
        weeks.append(entry)
    short = [f"{w['week_of']} {p['squad']}" for w in weeks for p in w["pools"] if p["available"] < HEALTHY_POOL]
    return weeks, clashes, short


def freeze_of(cal, today):
    """(window, note): the release freeze from calendar.business-events, or None and why it is
    unknown. A bad freeze record is a note too (this script's other figures still print), never a
    guessed window."""
    if cal is None:
        return None, "no data for calendar.business-events: freeze window unknown"
    try:
        fz = ft.freeze_from_events(cal.get("events"), today)
    except ValueError as e:
        return None, f"freeze window unknown: {e}"
    if fz is None:
        return None, f"no release freeze in calendar.business-events from {today.isoformat()}"
    return {"start": fz["start"].isoformat(), "end": fz["end"].isoformat(),
            "source": f"calendar.business-events:{fz['id']}"}, None


# -- everything ------------------------------------------------------------

def compute(cfg):
    data, notes = load_all(cfg)
    today = today_of(cfg)
    now = dt.datetime.combine(today, dt.time(0, 0), tzinfo=dt.timezone.utc)
    res = {"as_of": today.isoformat(), "no_data": notes, "facts": {}}
    facts = res["facts"]

    escs, policy = data["incidents.escalations"], data["policies.incident"]
    if escs is not None and policy is not None:
        rows = escalation_rows(escs.get("escalations") or [], policy, now)
        res["escalations"] = rows
        res["cuts"] = {f: cut(rows, f) for f in ("type", "team", "priority", "product")}
        res["severity_paths"] = severity_paths(policy, rows, data["incidents.oncall-rota"])
        keys = lambda pred: ", ".join(sorted(r["key"] for r in rows if pred(r))) or "none"  # noqa: E731
        facts.update({
            "escalations.count": len(rows),
            "escalations.open": sum(r["open"] for r in rows),
            "escalations.pickup-breaches": sum(r["pickup_breach"] for r in rows),
            "escalations.pickup-breach-keys": keys(lambda r: r["pickup_breach"]),
            "escalations.p1-pickup-breaches": sum(r["pickup_breach"] for r in rows if r["priority"] == "P1"),
            "escalations.update-gap-breaches": sum(r["update_gap_breach"] for r in rows),
            "escalations.update-gap-keys": keys(lambda r: r["update_gap_breach"]),
            "escalations.no-channel": sum(r["no_channel"] for r in rows),
            "escalations.no-channel-keys": keys(lambda r: r["no_channel"]),
            "escalations.trigger-misses": sum(r["trigger_miss"] for r in rows),
            "escalations.trigger-miss-keys": keys(lambda r: r["trigger_miss"]),
            "escalations.median-pickup-hours": median(r["_pickup"] for r in rows),
            "escalations.median-resolve-hours": median(r["_resolve"] for r in rows),
        })
        for r in rows:  # unrounded hours were only for the medians
            r.pop("_pickup"), r.pop("_resolve")
        for f in ("priority", "type", "team"):
            for g in res["cuts"][f]:
                base = f"escalations.by-{f}.{g[f]}"
                facts[base] = g["count"]
                facts[f"{base}.median-pickup-hours"] = g["median_pickup_hours"]
                facts[f"{base}.median-resolve-hours"] = g["median_resolve_hours"]
                facts[f"{base}.breaches"] = g["breaches"]
        for r in rows:
            if r["created_after_as_of"]:
                res["no_data"].append(f"{r['key']} was created after the as-of time ({now:%Y-%m-%dT%H:%MZ}): "
                                      "listed, pickup and update gap not measured")
                continue
            facts[f"escalations.{r['key']}.pickup-hours"] = r["pickup_hours"]
            facts[f"escalations.{r['key']}.longest-update-gap-hours"] = r["longest_update_gap_hours"]
        for b in res["severity_paths"]["policy"]:
            facts[f"escalations.severity.{b['severity']}"] = b["escalations"]

    reviews, tickets = data["incidents.reviews"], data["work.tickets"]
    if reviews is not None and tickets is not None:
        rows = action_rows(reviews.get("reviews") or [], tickets.get("tickets") or [], today)
        res["actions"] = rows
        facts["reviews.count"] = len(reviews.get("reviews") or [])
        facts["reviews.actions"] = len(rows)
        for status in ("done", "open", "stale", "never tracked", "ticket not found"):
            slug = status.replace(" ", "-")
            facts[f"reviews.actions-{slug}"] = sum(1 for r in rows if r["status"] == status)
            facts[f"reviews.actions-{slug}-list"] = ", ".join(
                (r["ticket"] or f"{r['review']}#{r['action']}") for r in rows if r["status"] == status) or "none"

    alerts = data["alerts.rules"]
    if alerts is not None:
        claims = data["org.ownership-claims"]
        skipped = []
        snap_path, snap = find_snapshot(cfg, skipped)
        res["no_data"].extend(skipped)
        res["snapshot"] = ls.cc.shown(snap_path) if snap_path else "no snapshot"
        rows = alert_rows(alerts.get("alerts") or [], (claims or {}).get("claims") if claims else None, snap)
        res["alerts"] = rows
        ids = lambda pred: ", ".join(r["id"] for r in rows if pred(r)) or "none"  # noqa: E731
        facts.update({
            "alerts.snapshot": res["snapshot"],
            "alerts.count": len(rows),
            "alerts.unrouted": sum(r["unrouted"] for r in rows),
            "alerts.unrouted-ids": ids(lambda r: r["unrouted"]),
            "alerts.half-routed": sum(r["half_routed"] for r in rows),
            "alerts.noisy": sum(r["noisy"] for r in rows),
            "alerts.noisy-ids": ids(lambda r: r["noisy"]),
            "alerts.fires-30d": sum(r["fires_30d"] for r in rows),
            "alerts.actioned-30d": sum(r["actioned_30d"] for r in rows),
        })
        if claims is not None:
            facts["alerts.owner-conflict-ids"] = ids(lambda r: r["claims_state"] == "conflict")
            facts["alerts.owner-differs-ids"] = ids(lambda r: r["owner_differs_from_claims"])

    rota = data["incidents.oncall-rota"]
    if rota is not None and data["people.leave"] is not None:
        weeks, clashes, short = cover_rows(rota, data["people.leave"], data["people.names"])
        freeze, freeze_note = freeze_of(data["calendar.business-events"], today)
        res["oncall"] = {"weeks": weeks, "leave_clashes": clashes, "short_pools": short, "freeze_window": freeze}
        if freeze:
            for w in weeks:  # a rota week (week_of to week_of + 6) with any day inside the freeze
                ws = dt.date.fromisoformat(w["week_of"])
                w["in_freeze"] = (ws <= dt.date.fromisoformat(freeze["end"])
                                  and ws + dt.timedelta(days=6) >= dt.date.fromisoformat(freeze["start"]))
            facts["oncall.freeze-window"] = f"{freeze['start']} to {freeze['end']}"
            facts["oncall.freeze-weeks"] = ", ".join(w["week_of"] for w in weeks if w["in_freeze"]) or "none"
        else:
            res["oncall"]["freeze_note"] = freeze_note
        facts["oncall.weeks"] = len(weeks)
        facts["oncall.unassigned-weeks"] = ", ".join(w["week_of"] for w in weeks if w["unassigned"]) or "none"
        unmatched = sum(1 for w in weeks for r in ("primary", "secondary") if w[r] == UNMATCHED)
        if data["people.names"] is None:
            # Without names no rota name can be matched to a leave id, so a clash can't be seen and
            # pool availability can't be counted: leave the figures out, not 0 (HB-208).
            res["oncall"]["note"] = "no data for people.names: rota names could not be matched to leave ids"
            res["oncall"]["leave_checked"] = False
            if not any(n.startswith("no data for people.names") for n in notes):
                notes.append("no data for people.names")
        else:
            facts["oncall.leave-clashes"] = len(clashes)
            facts["oncall.leave-clash-weeks"] = ", ".join(
                f"{c['week_of']} {c['squad']} {c['role']}" for c in clashes) or "none"
            facts["oncall.short-pool-weeks"] = len(short)
            if unmatched:
                res["oncall"]["note"] = (f"{unmatched} rota slot(s) name someone not in people.names: "
                                         "shown as unmatched, and their leave can't be checked")
    return res


# -- output ----------------------------------------------------------------

def table(headers, rows):
    cells = [[("" if c is None else str(c)) for c in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in cells)) if cells else len(h) for i, h in enumerate(headers)]
    line = lambda r: "  ".join(c.ljust(w) for c, w in zip(r, widths))  # noqa: E731
    return "\n".join([line(headers), line(["-" * w for w in widths]), *(line(r) for r in cells)])


def snap_cell(r):
    snap = r.get("snapshot")
    if snap is None:
        return "no snapshot"
    if snap.get("missing"):
        return "not in snapshot"
    if snap.get("conflict"):
        return "conflict"
    return snap.get("owner_team") or "no owner"


def human(res):
    out = [f"escalation-stats - as of {res['as_of']}"]
    for n in res["no_data"]:
        out.append(f"  {n}")
    if "escalations" in res:
        flag = lambda r: ", ".join(x for x, on in (("PICKUP", r["pickup_breach"]), ("UPDATE-GAP", r["update_gap_breach"]),  # noqa: E731
                                                       ("NO-CHANNEL", r["no_channel"]), ("trigger", r["trigger_miss"])) if on)
        out += ["", "Escalations vs policies.incident", table(
            ["key", "team", "type", "prio", "sev", "pickup h", "SLA h", "max gap h", "limit h", "channel", "resolve h", "flags"],
            [[r["key"], r["team"], r["type"], r["priority"], r["severity"], r["pickup_hours"], r["pickup_sla_hours"],
              r["longest_update_gap_hours"], r["update_interval_hours"], r["channel"] or "-",
              r["resolve_hours"] if r["resolve_hours"] is not None else "open", flag(r)] for r in res["escalations"]])]
        for f, rows in res["cuts"].items():
            out += ["", f"Cut by {f}", table([f, "count", "median pickup h", "median resolve h", "policy breaches"],
                                             [[g[f], g["count"], g["median_pickup_hours"], g["median_resolve_hours"],
                                               g["breaches"]] for g in rows])]
        sp = res["severity_paths"]
        out += ["", "Escalation path (policy severity triggers)", table(
            ["severity", "escalate to", "within min", "escalations", "pickup later than trigger"],
            [[b["severity"], " -> ".join(b["escalate_to"]), b["within_minutes"], b["escalations"],
              ", ".join(b["trigger_misses"]) or "none"] for b in sp["policy"]]),
            f"On-call rota escalation path: {sp['rota_escalation_policy'] or 'no data'}"]
    if "actions" in res:
        out += ["", "Review actions (follow-through)", table(
            ["review", "#", "ticket", "ticket status", "days since update", "status", "action"],
            [[r["review"], r["action"], r["ticket"] or "-", r["ticket_status"] or "-",
              r["days_since_update"] if r["days_since_update"] is not None else "-", r["status"], r["text"]]
             for r in res["actions"]])]
    if "alerts" in res:
        out += ["", f"Alerts (owner claims: org.ownership-claims; snapshot: {res['snapshot']})", table(
            ["id", "service", "owner", "route", "fires", "actioned", "flags", "claims say", "snapshot says"],
            [[r["id"], r["service"], r["owner_team"] or "-", r["route"] or "-", r["fires_30d"], r["actioned_30d"],
              ", ".join(x for x, on in (("UNROUTED", r["unrouted"]), ("half-routed", r["half_routed"]),
                                         ("NOISY", r["noisy"]), ("owner differs", r["owner_differs_from_claims"])) if on),
              f"{r['claims_state']}" + (f" ({r['claims_owner']})" if r["claims_owner"] else ""),
              snap_cell(r)] for r in res["alerts"]])]
    if "oncall" in res:
        oc = res["oncall"]
        out += ["", "On-call cover vs people.leave", table(
            ["week of", "squad", "primary", "secondary", "leave clash"],
            [[w["week_of"], w["squad"] or "UNASSIGNED", w["primary"] or "-", w["secondary"] or "-",
              ", ".join(f"{c['role']} {c['person_id']} ({c['leave']})" for c in oc["leave_clashes"]
                        if c["week_of"] == w["week_of"])
              or ("none" if oc.get("leave_checked", True) else "can't check")] for w in oc["weeks"]])]
        out += ["", "Pools available per rota week (healthy >= 4)", table(
            ["week of", *[p["squad"] for p in oc["weeks"][0]["pools"]]] if oc["weeks"] else ["week of"],
            [[w["week_of"], *[f"{p['available']}/{p['size']}" for p in w["pools"]]] for w in oc["weeks"]])]
        if oc.get("note"):
            out.append(oc["note"])
        fz = oc["freeze_window"]
        out.append(f"Release freeze {fz['start']} to {fz['end']} ({fz['source']}); rota weeks inside it: "
                   + (", ".join(w["week_of"] for w in oc["weeks"] if w.get("in_freeze")) or "none")
                   if fz else oc.get("freeze_note", ""))
    out += ["", "Facts (use with --fact)"]
    out += [f"  {k} = {v}" for k, v in res["facts"].items()]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="print every result as JSON")
    g.add_argument("--fact", metavar="ID", help="print one fact's value only")
    g.add_argument("--facts", action="store_true", help="print every fact id and value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        cfg = ls.load_config(args.config)
    except ls.SourceError as e:
        print(f"escalation-stats: {e}", file=sys.stderr)
        return 1
    res = compute(cfg)
    if args.fact:
        if args.fact not in res["facts"]:
            why = "; ".join(res["no_data"]) or "unknown fact id"
            print(f"escalation-stats: no fact {args.fact} ({why})", file=sys.stderr)
            return 1
        print(ls.bare(res["facts"][args.fact]))
    elif args.facts:
        for k, v in res["facts"].items():
            print(f"{k}\t{ls.bare(v)}")
    elif args.json:
        print(json.dumps(ls.read_log.stamp(res), indent=2, ensure_ascii=False))
    else:
        print(human(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
