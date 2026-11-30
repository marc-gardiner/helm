#!/usr/bin/env python3
"""The sourced topics one-on-one-kit builds an agenda from, for a person or a named group meeting.

    python scripts/agenda-items.py --person vp-morgan [--config PATH]
    python scripts/agenda-items.py --meeting "Platform sync"
    python scripts/agenda-items.py --person bella-cruz --json
    python scripts/agenda-items.py --person vp-morgan --fact agenda.vp-morgan.open-topics
    python scripts/agenda-items.py --list                     # every 1:1 file and its relationship

Reads, through the config (--config, else HELM_CONFIG, local, example):
  people.one-on-ones  the person's file: `open_topics` and `follow_ups` (and
                      `skills_interests` for growth). Never the meeting `log`,
                      `performance_notes` or `framework_notes`: those are not read.
  commitments.todo    open items (section not Done) that name the person in
                      `related`, or, for --meeting, whose title mentions the meeting
  calendar.events     for --meeting, the next occurrence on or after today

A key that is `none`, or that the script can't read as JSON (a `docs` source, a
Markdown file, an `mcp` source), is reported as "no data for <key>" and the
figures that need it are left out (their --fact exits 1); never 0.

Every topic carries the `source` line it came from; a record with no source is
reported under `unsourced`, must not go on an agenda and is not counted. Both inputs are private,
so an agenda built from them is private (Tier: private).

Fact ids: agenda.<person>.open-topics, agenda.<person>.follow-ups,
agenda.<person>.todo-items, agenda.<person>.topics (the sum), and
agenda.meeting.<slug>.items (slug = lower-case meeting name, non-letters as -).
A --meeting name with no letter or digit in it is refused (exit 2): it would match every item.

Read-only. Standard library only.
"""

import argparse
import datetime as dt
import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

MODES = {"manager": "manager", "lead": "lead", "skip": "skip-level", "peer": "peer"}
NEVER_READ = ("log", "performance_notes", "framework_notes")


def is_placeholder(data):
    """True when load-source.py gave a stand-in instead of data: a `docs` source or a non-JSON
    file (`files` is a list of paths), a non-JSON command (`stdout`) or an `mcp` source. The
    script can't compute from these, so the key counts as "no data", never as empty (HB-203;
    the same test as fact_tool.is_placeholder)."""
    if not isinstance(data, dict) or "drop_fields" not in data:
        return False
    return isinstance(data.get("files"), list) or "stdout" in data or "mcp" in data


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def one_on_ones(config):
    data = ls.load("people.one-on-ones", config)
    if data.get("none") or is_placeholder(data):
        return None
    files = data.get("files") if isinstance(data.get("files"), dict) else {"": data}
    out = {}
    for rec in files.values():
        if isinstance(rec, dict) and rec.get("person_id"):
            out[rec["person_id"]] = {k: v for k, v in rec.items() if k not in NEVER_READ}
    return out


def open_todo(config):
    data = ls.load("commitments.todo", config)
    if data.get("none") or is_placeholder(data):
        return None
    return [t for t in data.get("items") or [] if t.get("section") != "Done"]


def topic(kind, text, source, **extra):
    return {"kind": kind, "text": text, "source": source or "", **extra}


def for_person(pid, config):
    files, todo, none = one_on_ones(config), open_todo(config), []
    if files is None:
        none.append("people.one-on-ones")
    if todo is None:
        none.append("commitments.todo")
    rec = (files or {}).get(pid)
    topics = []
    if rec:
        for t in rec.get("open_topics") or []:
            topics.append(topic("open topic", t.get("text", ""), t.get("source")))
        for f in rec.get("follow_ups") or []:
            topics.append(topic("follow-up", f.get("text", ""), f.get("source"), owner=f.get("owner"), by=f.get("by")))
    for t in todo or []:
        if pid in (t.get("related") or []):
            topics.append(topic("todo", t.get("title", ""), t.get("source"), id=t.get("id"), due=t.get("due"),
                                do=t.get("do")))
    interests = [topic("interest", i.get("text", ""), i.get("source"), date=i.get("date"))
                 for i in (rec or {}).get("skills_interests") or []]
    rel = (rec or {}).get("relationship")
    sourced = [t for t in topics if t["source"]]  # only these may go on an agenda, so only these count (HB-204)
    counts = {k: sum(1 for t in sourced if t["kind"] == k) for k in ("open topic", "follow-up", "todo")}
    # A figure from a key with no data is left out, not 0 (HB-203).
    facts = {}
    if files is not None:
        facts[f"agenda.{pid}.open-topics"] = counts["open topic"]
        facts[f"agenda.{pid}.follow-ups"] = counts["follow-up"]
    if todo is not None:
        facts[f"agenda.{pid}.todo-items"] = counts["todo"]
    if files is not None and todo is not None:
        facts[f"agenda.{pid}.topics"] = len(sourced)
    return {"person_id": pid, "found": rec is not None if files is not None else None, "relationship": rel, "mode": MODES.get(rel),
            "team": (rec or {}).get("team"), "file": (rec or {}).get("source"), "topics": topics,
            "interests": interests, "unsourced": [t for t in topics + interests if not t["source"]],
            "no_data": none, "facts": facts}


def for_meeting(name, config):
    todo, none = open_todo(config), []
    if todo is None:
        none.append("commitments.todo")
    pat = re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)", re.IGNORECASE)
    topics = [topic("todo", t.get("title", ""), t.get("source"), id=t.get("id"), due=t.get("due"), do=t.get("do"))
              for t in todo or [] if pat.search(t.get("title", ""))]
    cal = ls.load("calendar.events", config)
    nxt = None
    if cal.get("none") or is_placeholder(cal):  # HB-227: a docs/mcp calendar is no data, not "none found"
        none.append("calendar.events")
    else:
        t = ls.load_config(config).get("today")
        if isinstance(t, dt.datetime):  # an unquoted TOML datetime: keep the day
            t = t.date()
        today = t if isinstance(t, dt.date) else dt.date.fromisoformat(str(t)) if t else dt.date.today()  # HB-200
        hits = sorted((e for e in cal.get("events") or [] if pat.search(e.get("title", ""))
                       and dt.date.fromisoformat(e["start"][:10]) >= today), key=lambda e: e["start"])
        if hits:
            e = hits[0]
            nxt = {"start": e["start"], "end": e["end"], "title": e["title"], "organizer_id": e.get("organizer_id"),
                   "attendee_count": e.get("attendee_count"), "source": e.get("source")}
    key = f"agenda.meeting.{slug(name)}.items"
    return {"meeting": name, "next": nxt, "topics": topics, "unsourced": [t for t in topics if not t["source"]],
            "no_data": none, "facts": {} if todo is None else {key: sum(1 for t in topics if t["source"])}}


def show(res):
    for k in res.get("no_data") or []:
        print(f"no data for {k}")
    if "meeting" in res:
        n = res["next"]
        print(f"Meeting: {res['meeting']}. Next: " + (f"{n['start']} ({n['attendee_count']} attendees, "
                                                     f"organizer {n['organizer_id']}, {n['source']})" if n else
                                                     "unknown (no calendar data)" if "calendar.events" in res["no_data"]
                                                     else "none found"))
    else:
        if res["found"] is False:
            print(f"no 1:1 file for {res['person_id']}")
        print(f"Person: {res['person_id']} ({res['relationship']}, mode {res['mode']}, team {res['team']})")
    for t in res["topics"]:
        extra = "".join(f", {k} {t[k]}" for k in ("owner", "by", "due") if t.get(k))
        print(f"  [{t['kind']}] {t['text']}  (source: {t['source'] or 'NONE'}{extra})")
    for t in res.get("interests") or []:
        print(f"  [interest] {t['text']}  (source: {t['source'] or 'NONE'})")
    for k, v in res["facts"].items():
        print(f"  {k} = {v}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    who = ap.add_mutually_exclusive_group(required=True)
    who.add_argument("--person", help="person id with a 1:1 file")
    who.add_argument("--meeting", help="a named group meeting, e.g. 'Platform sync'")
    who.add_argument("--list", action="store_true", help="list the 1:1 files and their relationship")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", metavar="ID", help="print one fact's value")
    args = ap.parse_args(argv)
    if args.meeting is not None and not re.search(r"\w", args.meeting):
        ap.error("--meeting needs a meeting name (got a blank one)")  # HB-228: a blank name matches everything
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        if args.list:
            files = one_on_ones(args.config)
            if files is None:
                print("no data for people.one-on-ones")
                return 0
            for pid, rec in sorted(files.items()):
                print(f"{pid:<16} {rec.get('relationship', ''):<8} {rec.get('team') or ''}")
            return 0
        res = for_person(args.person, args.config) if args.person else for_meeting(args.meeting, args.config)
    except ls.SourceError as e:
        print(f"agenda-items: {e}", file=sys.stderr)
        return 1
    if args.fact:
        if args.fact not in res["facts"]:
            why = "; ".join(f"no data for {k}" for k in res.get("no_data") or []) or "unknown fact id"
            print(f"agenda-items: no fact {args.fact} ({why})", file=sys.stderr)
            return 1
        print(ls.bare(res["facts"][args.fact]))
    elif args.json:
        print(json.dumps(ls.read_log.stamp(res), indent=2, ensure_ascii=False))
    else:
        show(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
