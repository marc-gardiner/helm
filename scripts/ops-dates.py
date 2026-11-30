#!/usr/bin/env python3
"""The dated items for ops-calendar's forward view, and the people-dates shout-out draft.

    python scripts/ops-dates.py [--config PATH] [--horizon 90]      # the forward view
    python scripts/ops-dates.py --max-tier internal --horizon 14     # no private sources
    python scripts/ops-dates.py --json
    python scripts/ops-dates.py --fact ops.credentials-in-window
    python scripts/ops-dates.py --shout-outs                         # the draft, on stdout

Reads, through the config (--config, else HELM_CONFIG, local, example):
  internal  calendar.business-events (a multi-day event such as the release
            freeze is one item, on its first day in the window, titled
            "<title> <date> to <end>"), vendors.vendors (notice deadlines),
            finops.commitments (decision_due), quality.adr-log (decision_needed_by
            on proposed ADRs), initiatives (launch commitment, milestone due dates),
            incidents.oncall-rota (unassigned weeks), credentials.expiry,
            calendar.events (one-off meetings with others)
  private   commitments.todo (due dates of open items), people.dates (work
            anniversaries and birthdays; opt_out respected), people.leave
            (leave periods)
`--max-tier internal` skips every private key, so the result can feed a report
that will be shared (leads-note's "Coming up"). Dates held only in free text
(security.posture) are not parsed here; the skill reads them itself.

Window: today (the config's `today`, else the real date) to today + horizon days,
both inclusive. An item from vendors.vendors or initiatives that falls on the same
date as a business event naming the same vendor or initiative is merged into that
event (listed under `also`), so nothing is counted twice.

People dates: a work anniversary is the start date's month and day in the window,
1 year or more after the start; a birthday is the MM-DD in the window. Anyone with
`opt_out: true` is left out of the items and the draft altogether; only the count
of opted-out people skipped is kept, never who. People appear as ids.

Fact ids end in the window, <w> = <horizon>d, plus "-internal" with
--max-tier internal (e.g. 90d, 14d-internal), so a 14-day count never clashes with
a 90-day one: ops.items-in-window.<w>, ops.items.<type>.<w>,
ops.credentials-in-window.<w>, ops.anniversaries-in-window.<w>,
ops.birthdays-in-window.<w>, ops.opted-out-skipped.<w>, ops.todo-due-in-window.<w>,
ops.unassigned-oncall-weeks.<w>; and ops.credential-days-left.<id>. Pass the same
--horizon/--max-tier in a Check. A key with no data (none, docs, mcp) leaves out
the figures that need it (`--fact` exits 1), and `--shout-outs` exits 1 without
people.dates.

Read-only: the draft is printed, never written or posted. Standard library only.
"""

import argparse
import datetime as dt
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

PRIVATE_KEYS = ("commitments.todo", "people.dates", "people.leave")
TIER_ORDER = ("shareable", "internal", "private")


def is_placeholder(data):
    """True when load-source.py gave a stand-in instead of data: a `docs` source or a non-JSON
    file (`files` is a list of paths), a non-JSON command (`stdout`) or an `mcp` source. The
    script can't compute from these, so the key counts as "no data", never as empty (HB-203;
    the same test as fact_tool.is_placeholder)."""
    if not isinstance(data, dict) or "drop_fields" not in data:
        return False
    return isinstance(data.get("files"), list) or "stdout" in data or "mcp" in data


def day(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def today_of(config):
    t = ls.load_config(config).get("today")
    return day(t) if t else dt.date.today()


def load(key, config, read, missing):
    data = ls.load(key, config)
    if data.get("none") or is_placeholder(data):  # not JSON is no data too, never empty (HB-203)
        missing.append(key)
        return None
    read.append(key)
    return data


def files_of(data):
    """A glob source's records as a list (a file source is one record)."""
    if isinstance(data, dict) and isinstance(data.get("files"), dict):
        return list(data["files"].values())
    return [data] if data else []


def item(date, title, kind, source, **extra):
    return {"date": date.isoformat(), "title": title, "type": kind, "source": source, **extra}


def in_year(month_day, start, end):
    """Dates with this MM-DD between start and end (inclusive)."""
    out = []
    for year in range(start.year, end.year + 1):
        try:
            d = dt.date.fromisoformat(f"{year}-{month_day}")
        except ValueError:  # 02-29 in a non-leap year
            d = dt.date(year, 3, 1)
        if start <= d <= end:
            out.append(d)
    return out


def compute(config=None, horizon=90, max_tier="private"):
    today = today_of(config)
    end = today + dt.timedelta(days=horizon)
    allow_private = TIER_ORDER.index(max_tier) >= TIER_ORDER.index("private")
    read, missing, items, people, skipped = [], [], [], [], set()

    def within(d):
        return d is not None and today <= d <= end

    ev = load("calendar.business-events", config, read, missing)
    for e in (ev or {}).get("events") or []:
        d, last = day(e.get("date")), day(e.get("end"))
        if d and last and last >= d:
            # A multi-day event (the release freeze): listed once, on its first day in the window.
            if d <= end and last >= today:
                items.append(item(max(d, today), f"{e.get('title', '')} {d.isoformat()} to {last.isoformat()}",
                                  e.get("type", "event"), e.get("id", ""), prep=e.get("prep", "")))
        elif within(d):
            items.append(item(d, e.get("title", ""), e.get("type", "event"), e.get("id", ""), prep=e.get("prep", "")))

    def merge_or_add(new, subject):
        for it in items:
            if it["date"] == new["date"] and subject and subject.lower() in it["title"].lower() and "also" not in new:
                it.setdefault("also", []).append(new["source"])
                return
        items.append(new)

    vend = load("vendors.vendors", config, read, missing)
    for v in (vend or {}).get("vendors") or []:
        d = day(v.get("notice_deadline"))
        if within(d):
            merge_or_add(item(d, f"{v.get('name')} notice deadline (auto-renew: {str(bool(v.get('auto_renew'))).lower()})",
                              "vendor", f"vendors:{v.get('id')}", decision_window=True), v.get("name"))

    fc = load("finops.commitments", config, read, missing)
    for c in (fc or {}).get("commitments") or []:
        d = day(c.get("decision_due"))
        if within(d):
            merge_or_add(item(d, f"{c.get('instrument')} decision due", "financial", f"finops:{c.get('id')}",
                              decision_window=True), c.get("instrument"))

    adr = load("quality.adr-log", config, read, missing)
    for a in (adr or {}).get("adrs") or []:
        d = day(a.get("decision_needed_by"))
        if a.get("status") == "proposed" and within(d):
            items.append(item(d, f"{a.get('id')} decision needed: {a.get('title')}", "governance",
                              a.get("id", ""), decision_window=True))

    ini = load("initiatives", config, read, missing)
    for i in files_of(ini):
        name = i.get("name") or i.get("id") or ""
        lc = i.get("launch_commitment") or {}
        d = day(lc.get("date"))
        if within(d):
            merge_or_add(item(d, f"{name} launch ({lc.get('type', 'commitment')})", "delivery",
                              f"initiative:{i.get('id')}"), name)
        for m in i.get("milestones") or []:
            d = day(m.get("current_due"))
            if within(d) and m.get("status") != "done":
                items.append(item(d, f"{name}: {m.get('id')} due ({m.get('status')})", "delivery",
                                  f"initiative:{i.get('id')}:{m.get('id')}", team=m.get("squad")))

    rota = load("incidents.oncall-rota", config, read, missing)
    for r in (rota or {}).get("rota") or []:
        d = day(r.get("week_of"))
        if within(d) and not r.get("squad"):
            items.append(item(d, f"On-call week of {d.isoformat()} has no squad", "operations",
                              f"oncall-rota:{d.isoformat()}", unassigned_oncall=True))

    cred = load("credentials.expiry", config, read, missing)
    for c in (cred or {}).get("credentials") or []:
        d = day(c.get("expires"))
        if within(d):
            items.append(item(d, f"{c.get('id')} {c.get('system')} {c.get('kind')} expires", "credential",
                              c.get("source", c.get("id", "")), id=c.get("id"), team=c.get("owner_team"),
                              days_left=(d - today).days))

    cal = load("calendar.events", config, read, missing)
    for e in (cal or {}).get("events") or []:
        d = day(e.get("start"))
        if (within(d) and not e.get("recurring") and (e.get("attendee_count") or 1) > 1
                and e.get("my_response") != "declined"):
            items.append(item(d, e.get("title", ""), "meeting", e.get("source", "")))

    if allow_private:
        todo = load("commitments.todo", config, read, missing)
        for t in (todo or {}).get("items") or []:
            d = day(t.get("due"))
            if within(d) and t.get("section") != "Done":
                items.append(item(d, f"{t.get('id')} due: {t.get('title')}", "commitment", t.get("source", ""),
                                  id=t.get("id")))
        pdates = load("people.dates", config, read, missing)
        for p in (pdates or {}).get("people") or []:
            start = day(p.get("start_date"))
            found = []
            if start:
                for d in in_year(start.strftime("%m-%d"), today, end):
                    if d.year - start.year >= 1:
                        found.append(("anniversary", d, d.year - start.year))
            if p.get("birthday"):
                for d in in_year(p["birthday"], today, end):
                    found.append(("birthday", d, None))
            if not found:
                continue
            if p.get("opt_out"):
                skipped.add(p.get("person_id"))
                continue
            for kind, d, years in found:
                rec = {"date": d.isoformat(), "person_id": p.get("person_id"), "kind": kind, "source": p.get("source", "")}
                if years:
                    rec["years"] = years
                people.append(rec)
                what = f"{years}-year work anniversary" if years else "birthday"
                items.append(item(d, f"{p.get('person_id')} {what}", "people", p.get("source", "")))
        leave = load("people.leave", config, read, missing)
        if leave:
            for lv in leave.get("leave") or []:
                s, f = day(lv.get("start")), day(lv.get("end"))
                if s and f and s <= end and f >= today:
                    items.append(item(max(s, today), f"{lv.get('person_id')} ({lv.get('team')}) on {lv.get('kind')} "
                                      f"{s.isoformat()} to {f.isoformat()}", "leave", lv.get("source", "")))

    items.sort(key=lambda x: (x["date"], x["type"], x["title"]))
    people.sort(key=lambda x: (x["date"], x["person_id"]))
    by_type = Counter(i["type"] for i in items)
    meta = ls.cc.load_source_meta()
    tiers = [(meta.get(k) or {}).get("tier") for k in read]
    w = f"{horizon}d" + ("" if allow_private else "-internal")  # window-dependent facts carry the window
    # A figure is set only when its key was read: a key with no data leaves its figures out, never
    # a 0 (HB-215). The item totals count what was read; the report lists the gaps.
    facts = {f"ops.items-in-window.{w}": len(items)}
    if "credentials.expiry" in read:
        facts[f"ops.credentials-in-window.{w}"] = by_type.get("credential", 0)
    if "incidents.oncall-rota" in read:
        facts[f"ops.unassigned-oncall-weeks.{w}"] = sum(1 for i in items if i.get("unassigned_oncall"))
    for t, n in by_type.items():
        facts[f"ops.items.{t}.{w}"] = n
    for i in items:
        if i["type"] == "credential":
            facts[f"ops.credential-days-left.{i['id']}"] = i["days_left"]
    if "people.dates" in read:
        facts[f"ops.anniversaries-in-window.{w}"] = sum(1 for p in people if p["kind"] == "anniversary")
        facts[f"ops.birthdays-in-window.{w}"] = sum(1 for p in people if p["kind"] == "birthday")
        facts[f"ops.opted-out-skipped.{w}"] = len(skipped)
    if "commitments.todo" in read:
        facts[f"ops.todo-due-in-window.{w}"] = by_type.get("commitment", 0)
    return {"today": today.isoformat(), "end": end.isoformat(), "horizon_days": horizon, "max_tier": max_tier,
            "sources_read": read, "no_data": missing, "tier": ls.cc.strictest_tier([t for t in tiers if t]),
            "items": items, "people_dates": people, "facts": facts}


def shout_outs(res):
    """The weekly shout-out draft as Markdown (ids only, never posted)."""
    lines = [f"# Shout-out draft — {res['today']} to {res['end']}", "",
             "DRAFT ONLY. Not posted, not sent. People appear as ids; Marc checks each one before using it.",
             "People who opted out are left out.", ""]
    weeks = {}
    for p in res["people_dates"]:
        d = dt.date.fromisoformat(p["date"])
        weeks.setdefault((d - dt.timedelta(days=d.weekday())).isoformat(), []).append(p)
    if not weeks:
        lines.append("Nothing to celebrate in the window.")
    for w, ps in weeks.items():
        lines.append(f"## Week of {w}")
        for p in ps:
            if p["kind"] == "anniversary":
                lines.append(f"- {p['date']}: {p['person_id']} — {p['years']} years with us. (source: {p['source']})")
            else:
                lines.append(f"- {p['date']}: {p['person_id']} — happy birthday. (source: {p['source']})")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def show(res):
    print(f"Forward view {res['today']} to {res['end']} ({res['horizon_days']} days); max tier {res['max_tier']}; "
          f"report tier {res['tier']}")
    print(f"Sources read: {', '.join(res['sources_read'])}")
    for k in res["no_data"]:
        print(f"no data for {k}")
    print()
    print(f"{'Date':<11} {'Type':<11} {'Title':<70} Source")
    for i in res["items"]:
        also = f" (+ {', '.join(i['also'])})" if i.get("also") else ""
        print(f"{i['date']:<11} {i['type']:<11} {i['title'][:70]:<70} {i['source']}{also}")
    print()
    for k, v in sorted(res["facts"].items()):
        print(f"  {k} = {v}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--horizon", type=int, default=90, help="days ahead (default 90)")
    ap.add_argument("--max-tier", choices=("internal", "private"), default="private",
                    help="internal = skip private sources (for a report that will be shared)")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", metavar="ID", help="print one fact's value")
    ap.add_argument("--shout-outs", action="store_true", help="print the shout-out draft (Markdown)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        res = compute(args.config, args.horizon, args.max_tier)
    except ls.SourceError as e:
        print(f"ops-dates: {e}", file=sys.stderr)
        return 1
    if args.fact:
        if args.fact not in res["facts"]:
            print(f"ops-dates: no fact {args.fact}", file=sys.stderr)
            return 1
        print(ls.bare(res["facts"][args.fact]))
    elif args.shout_outs:
        if args.max_tier != "private":
            print("ops-dates: the shout-out draft needs people.dates (private); drop --max-tier", file=sys.stderr)
            return 1
        if "people.dates" in res["no_data"]:  # never "Nothing to celebrate" for dates it couldn't read (HB-215)
            print("ops-dates: no data for people.dates; no shout-out draft", file=sys.stderr)
            return 1
        print(shout_outs(res), end="")
    elif args.json:
        print(json.dumps(ls.read_log.stamp(res), indent=2, ensure_ascii=False))
    else:
        show(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
