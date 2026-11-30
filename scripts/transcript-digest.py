#!/usr/bin/env python3
"""The mechanical part of a meeting digest: numbered lines, decisions, actions, and dates that disagree with the TODO list.

    python scripts/transcript-digest.py [--transcript 2026-08-31] [--config PATH]
    python scripts/transcript-digest.py --transcript 2026-08-31 --line 18     # one line's text
    python scripts/transcript-digest.py --list                                # the transcripts
    python scripts/transcript-digest.py --transcript 2026-08-31 --json
    python scripts/transcript-digest.py --transcript 2026-08-31 --fact digest.2026-08-31-product-eng-sync.actions

Reads, through the config (--config, else HELM_CONFIG, local, example):
  meetings.transcripts  the transcript files: a header between `---` lines
                        (date, title, attendee_ids, `fact: <line> | <text>` lines),
                        then one numbered line per utterance:
                        `NNN [hh:mm:ss] <person id>: <text>`
  commitments.todo      open items with a `due` date, to find dates that disagree

--transcript picks a file by its name or stem (an exact match wins), else by the
start of its name (a date works); the default is the latest by `date`. A file
that isn't UTF-8, or that numbers two lines the same (a restarted recording), is
named, not read. A header fact citing a line the transcript doesn't have is named
on stderr and left out of the facts and deadlines.

Rules:
  - Decision: a line whose text contains "Decision:".
  - Action: a line containing "Action on me:" (owner = the speaker) or
    "Action for <person id>:" (owner = that id); `by` = an ISO date after "by".
  - Deadline: an ISO date right after "by", "due", "before", "until" or
    "needed by", in a line or in a header fact (the fact cites its line).
  - Disagreement: for each deadline, the open TODO item(s) whose title shares the
    most significant words with the deadline's text (at least 2), when that
    item's `due` is a different date. The digest
    proposes the edit; it never makes it.

With commitments.todo `none` or not JSON, the disagreements figure is left out
(its --fact exits 1), never 0.

Fact ids: digest.<stem>.lines, digest.<stem>.facts (header facts),
digest.<stem>.decisions, digest.<stem>.actions, digest.<stem>.disagreements
(<stem> = the file name without .md).

Read-only: prints only; writes nothing. Standard library only.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

LINE = re.compile(r"^(\d{3,})\s+\[([0-9:]+)\]\s+([^:]+):\s?(.*)$")
FACT = re.compile(r"^fact:\s*(\d+)\s*\|\s*(.*)$")
ISO = r"\d{4}-\d{2}-\d{2}"
DEADLINE = re.compile(r"\b(?:needed by|by|due|before|until)\s+(" + ISO + r")\b", re.IGNORECASE)
ACTION_ME = re.compile(r"\baction on me:\s*(.*)", re.IGNORECASE)
ACTION_FOR = re.compile(r"\baction for ([a-z0-9-]+):\s*(.*)", re.IGNORECASE)
BY_DATE = re.compile(r"\bby\s+(" + ISO + r")\b", re.IGNORECASE)
WORD = re.compile(r"[a-z0-9]+(?:[-/][a-z0-9]+)*")
STOP = set("""a an and or the to of in on for with by is are be was were not no that this it its we our us i
me my you your he she they them his her at as from then than so do does did if any all about before after until
due needed need needs wants want now next last get make one two can will would should into out up
there here what when who how which also just only still more most less very by-then pre-read""".split())


def is_placeholder(data):
    """True when load-source.py gave a stand-in instead of data: a `docs` source or a non-JSON
    file (`files` is a list of paths), a non-JSON command (`stdout`) or an `mcp` source. The
    script can't compute from these, so the key counts as "no data", never as empty (HB-203;
    the same test as fact_tool.is_placeholder)."""
    if not isinstance(data, dict) or "drop_fields" not in data:
        return False
    return isinstance(data.get("files"), list) or "stdout" in data or "mcp" in data


def words(text):
    return {w for w in WORD.findall(text.lower()) if w not in STOP and len(w) > 2 and not re.fullmatch(ISO, w)}


def parse(path):
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:  # HB-202: a message, not a traceback
        raise ls.SourceError(f"{Path(path).name} is not UTF-8 text ({e.reason})") from None
    lines = text.splitlines()
    header, facts, body, repeated = {}, [], {}, []
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), len(lines))
        for raw in lines[1:end]:
            m = FACT.match(raw.strip())
            if m:
                facts.append({"ref": int(m.group(1)), "text": m.group(2).strip()})
            elif ":" in raw:
                k, v = raw.split(":", 1)
                header[k.strip()] = v.strip()
        lines = lines[end + 1:]
    for raw in lines:
        m = LINE.match(raw.strip())
        if m:
            if int(m.group(1)) in body:  # HB-229: every citation points at a number, so it must be unique
                repeated.append(m.group(1))
                continue
            body[int(m.group(1))] = {"line": int(m.group(1)), "time": m.group(2), "speaker": m.group(3).strip(),
                                    "text": m.group(4).strip()}
    if repeated:
        why = [f"line {', '.join(dict.fromkeys(repeated))} appears twice (a restarted recording?): number the lines once"]
        why += [f"fact cites line {f['ref']:03d}, which the transcript doesn't have" for f in facts if f["ref"] not in body]
        raise ls.SourceError(f"{Path(path).name}: " + "; ".join(why))
    if "attendee_ids" in header:
        header["attendee_ids"] = [a.strip() for a in header["attendee_ids"].split(",") if a.strip()]
    return header, facts, body


def transcripts(config):
    data = ls.load("meetings.transcripts", config)
    if data.get("none"):
        return None
    files = data.get("files") or []
    if isinstance(files, dict):
        files = list(files)
    return [REPO / f if not Path(f).is_absolute() else Path(f) for f in files]


def pick(paths, name):
    if name:
        # An exact name or stem wins; the prefix rule is only for a partial name such as a date (HB-201).
        hits = [p for p in paths if p.name == name or p.stem == name] or             [p for p in paths if p.name.startswith(name)]
        if len(hits) != 1:
            raise ls.SourceError(f"--transcript {name!r} matches {len(hits)} transcripts")
        return hits[0]
    dated = sorted(((h.get("date", ""), p.name, p) for p, h in readable(paths)), key=lambda x: x[:2])
    if not dated:
        raise ls.SourceError("meetings.transcripts has no files")
    return dated[-1][2]


def readable(paths):
    """(path, header) for each transcript that can be read; an unreadable one is named on stderr and
    skipped, so one bad file doesn't stop the others (HB-202)."""
    for p in paths:
        try:
            yield p, parse(p)[0]
        except ls.SourceError as e:
            print(f"transcript-digest: skipped {e}", file=sys.stderr)


def digest(path, config=None):
    header, facts, body = parse(path)
    stem = Path(path).stem
    # A header fact rests on the line it cites: one citing a line the transcript doesn't have is
    # named and left out of the facts and the deadlines (HB-229; "No line, no fact").
    uncited = [f for f in facts if f["ref"] not in body]
    for f in uncited:
        print(f"transcript-digest: {Path(path).name}: fact cites line {f['ref']:03d}, which the transcript "
              f"doesn't have: left out ({f['text']})", file=sys.stderr)
    facts = [f for f in facts if f["ref"] in body]
    decisions = [{"line": n, "speaker": b["speaker"], "text": b["text"]} for n, b in sorted(body.items())
                 if "decision:" in b["text"].lower()]
    actions = []
    for n, b in sorted(body.items()):
        m, f = ACTION_ME.search(b["text"]), ACTION_FOR.search(b["text"])
        if m or f:
            what = (m.group(1) if m else f.group(2)).strip()
            by = BY_DATE.search(what)
            actions.append({"line": n, "owner": b["speaker"] if m else f.group(1), "text": what,
                            "by": by.group(1) if by else None})
    deadlines = []
    for n, b in sorted(body.items()):
        for d in DEADLINE.findall(b["text"]):
            deadlines.append({"ref": n, "date": d, "text": b["text"], "from": "line"})
    for fct in facts:
        for d in DEADLINE.findall(fct["text"]):
            deadlines.append({"ref": fct["ref"], "date": d, "text": fct["text"], "from": "fact"})
    todo = ls.load("commitments.todo", config)
    no_data = []
    disagreements = []
    if todo.get("none") or is_placeholder(todo):
        no_data.append("commitments.todo")
    else:
        open_due = [t for t in todo.get("items") or [] if t.get("section") != "Done" and t.get("due")]
        for dl in deadlines:
            scored = [(len(words(dl["text"]) & words(t.get("title", ""))), t) for t in open_due]
            top = max((n for n, _ in scored), default=0)
            if top < 2:
                continue
            for n, item in scored:
                key = (item.get("id"), dl["date"])
                if n == top and dl["date"] != item["due"] and key not in {(d["todo_id"], d["transcript_date"]) for d in disagreements}:
                    disagreements.append({"todo_id": item.get("id"), "todo_title": item.get("title"),
                                          "todo_due": item["due"], "todo_source": item.get("source"),
                                          "ref": dl["ref"], "transcript_date": dl["date"],
                                          "shared_words": sorted(words(dl["text"]) & words(item.get("title", ""))),
                                          "text": dl["text"]})
    facts_out = {f"digest.{stem}.lines": len(body), f"digest.{stem}.facts": len(facts),
                 f"digest.{stem}.decisions": len(decisions), f"digest.{stem}.actions": len(actions),
                 f"digest.{stem}.disagreements": len({(d['todo_id'], d['transcript_date']) for d in disagreements})}
    if no_data:  # no TODO list to compare with: the figure is unknown, not 0 (HB-203)
        del facts_out[f"digest.{stem}.disagreements"]
    return {"transcript": Path(path).name, "stem": stem, "header": header, "header_facts": facts,
            "uncited_facts": uncited,
            "lines": [body[n] for n in sorted(body)], "decisions": decisions, "actions": actions,
            "deadlines": deadlines, "disagreements": disagreements, "no_data": no_data, "facts": facts_out}


def show(res):
    h = res["header"]
    print(f"{res['transcript']}: {h.get('title', '')} on {h.get('date', '')}; {len(res['lines'])} lines; "
          f"attendees {', '.join(h.get('attendee_ids') or [])}")
    for k in res["no_data"]:
        print(f"no data for {k}")
    print("\nHeader facts:")
    for f in res["header_facts"]:
        print(f"  line {f['ref']:>3}: {f['text']}")
    print("\nDecisions:")
    for d in res["decisions"] or [{"line": "-", "text": "none"}]:
        print(f"  line {d['line']}: {d['text']}")
    print("\nActions:")
    for a in res["actions"]:
        print(f"  line {a['line']}: {a['owner']} - {a['text']}" + (f" (by {a['by']})" if a["by"] else ""))
    if not res["actions"]:
        print("  none")
    print("\nDates that disagree with the TODO list:")
    for d in res["disagreements"]:
        print(f"  line {d['ref']} says {d['transcript_date']}; {d['todo_id']} ({d['todo_source']}) is due "
              f"{d['todo_due']}: {d['todo_title']}  [shared: {', '.join(d['shared_words'])}]")
    if not res["disagreements"]:
        print("  can't check: no data for commitments.todo" if res["no_data"] else "  none")
    print()
    for k, v in res["facts"].items():
        print(f"  {k} = {v}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--transcript", help="file name, stem or its start (e.g. a date); default the latest")
    ap.add_argument("--list", action="store_true", help="list the transcripts")
    ap.add_argument("--line", type=int, help="print the text of one numbered line")
    ap.add_argument("--json", action="store_true", help="print every result as JSON")
    ap.add_argument("--fact", metavar="ID", help="print one fact's value")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        paths = transcripts(args.config)
        if paths is None:
            print("no data for meetings.transcripts")
            return 0
        if args.list:
            for p, h in readable(sorted(paths)):
                print(f"{p.name:<40} {h.get('date', ''):<11} {h.get('title', '')}")
            return 0
        res = digest(pick(paths, args.transcript), args.config)
    except (ls.SourceError, OSError) as e:
        print(f"transcript-digest: {e}", file=sys.stderr)
        return 1
    if args.line is not None:
        hit = next((l for l in res["lines"] if l["line"] == args.line), None)
        if not hit:
            print(f"transcript-digest: no line {args.line}", file=sys.stderr)
            return 1
        print(f"{hit['speaker']}: {hit['text']}")
    elif args.fact:
        if args.fact not in res["facts"]:
            print(f"transcript-digest: no fact {args.fact}", file=sys.stderr)
            return 1
        print(ls.bare(res["facts"][args.fact]))
    elif args.json:
        print(json.dumps(ls.read_log.stamp(res), indent=2, ensure_ascii=False))
    else:
        show(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
