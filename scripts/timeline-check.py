#!/usr/bin/env python3
"""Check that every row of a report's Timeline table cites a real line in its source.

    python scripts/timeline-check.py <report.md> [--config PATH] [--source FILE ...]

retro's timeline mode builds a `## Timeline` table (Time | Event | Category? |
Source) from a meeting transcript or a chat export. Each Source cell holds one
or more citations written `<file name>:<n>` in backticks:

  - a file of `meetings.transcripts`: n is the utterance number (`014` or `14`,
    the `NNN` that starts the line), and the row's Time must match that line's
    `[hh:mm:ss]` stamp (to the minute, or exactly when Time has seconds);
    with several citations, the Time is checked against the first and the
    others must exist;
  - any other file (a chat export pasted into `incidents.postmortems`, or a
    file given with --source): n is the file's line number, and the row's
    hh:mm must be the time in force at that line (the last hh:mm on that line
    or above it, which is how chat exports stamp a message).

The check fails (exit 1) for a row with no citation, a file it can't find, a
line that doesn't exist or is blank, a time that doesn't match, or a cited file
it can't read as UTF-8 (a UTF-16 export: one FAIL line naming it); a --source
path that isn't a file exits 1 with a message. It prints
each cited line so a reader can see what each entry rests on. Files are found
through the config (--config, else HELM_CONFIG, local, example): every file of
`meetings.transcripts` and `incidents.postmortems`, plus each --source FILE.
Read-only. Standard library only.
"""

import argparse
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import report_parts as rp  # noqa: E402

_spec = importlib.util.spec_from_file_location("load_source", REPO / "scripts" / "load-source.py")
ls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ls)

CITE = re.compile(r"`([^`:]+\.(?:md|txt|log|json)):(\d+)`")
UTTERANCE = re.compile(r"^(\d{3,})\s+\[(\d{2}):(\d{2}):(\d{2})\]")
CLOCK = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?::(\d{2}))?(?!\d)")


def source_files(config, extra=()):
    """{file name: (path, is_transcript)} for every file a timeline may cite."""
    cfg = ls.load_config(config)
    out = {}
    for key, transcript in (("incidents.postmortems", False), ("meetings.transcripts", True)):
        src = ls.resolve(key, cfg)
        if src.get("kind") in ("file", "glob", "docs"):
            for f in ls.cc.resolve_files(src):
                out[f.name] = (f, transcript)
    for f in extra:
        p = Path(f).resolve()
        out[p.name] = (p, False)
    return out


def timeline_rows(text):
    """[(line number, {column: cell})] for the `## Timeline` table."""
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.strip().lower() == "## timeline"), None)
    if start is None:
        return None
    header, rows = None, []
    for n in range(start + 1, len(lines)):
        line = lines[n]
        if line.startswith("## "):
            break
        if not line.strip().startswith("|"):
            if header is not None and line.strip():
                break
            continue
        cells = [c.strip() for c in rp.split_row(line)]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        rows.append((n + 1, dict(zip(header, cells))))
    return rows


def wanted_time(cell):
    m = CLOCK.search(cell or "")
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), (int(m.group(3)) if m.group(3) else None)


def check_citation(name, n, want, files, check_time=True):
    """(ok, detail) for one citation; the time is checked only when check_time."""
    if name not in files:
        return False, f"{name}: not a file of meetings.transcripts or incidents.postmortems"
    path, transcript = files[name]
    try:  # a UTF-16 / cp1252 export or an unreadable path is a FAIL line, never a traceback (HB-220)
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except UnicodeDecodeError as e:
        return False, f"{name}: not UTF-8 text ({e.reason}); save the export as UTF-8"
    except OSError as e:
        return False, f"{name}: can't read {path}: {e.strerror or e}"
    if transcript:
        for line in lines:
            m = UTTERANCE.match(line)
            if m and int(m.group(1)) == n:
                got = (int(m.group(2)), int(m.group(3)), int(m.group(4)))
                break
        else:
            return False, f"{name}:{n}: no utterance line {n:03d}"
        text = line
    else:
        if not 1 <= n <= len(lines) or not lines[n - 1].strip():
            return False, f"{name}:{n}: no such line, or it is blank"
        text = lines[n - 1]
        got = None
        for k in range(n - 1, -1, -1):
            clocks = CLOCK.findall(lines[k])
            if clocks:
                h, m_, s = clocks[-1]
                got = (int(h), int(m_), int(s) if s else None)
                break
    if not check_time:
        return True, f"{name}:{n}: {text.strip()[:110]}"
    if want is None:
        return False, f"{name}:{n}: the row's Time has no hh:mm"
    if got is None:
        return False, f"{name}:{n}: no time at or above the line"
    same = got[:2] == want[:2] and (want[2] is None or got[2] is None or got[2] == want[2])
    if not same:
        return False, f"{name}:{n}: row says {want[0]:02d}:{want[1]:02d}, the source says {got[0]:02d}:{got[1]:02d}"
    return True, f"{name}:{n}: {text.strip()[:110]}"


def check(report, config=None, extra=()):
    """(rows checked, [problems], [ok details])."""
    rows = timeline_rows(Path(report).read_text(encoding="utf-8-sig"))
    if rows is None:
        return 0, ["no `## Timeline` section"], []
    files = source_files(config, extra)
    problems, oks = [], []
    for line_no, row in rows:
        src = row.get("source", "")
        cites = CITE.findall(src)
        if not cites:
            problems.append(f"report line {line_no}: no `<file>:<line>` citation in Source ({src or 'empty'})")
            continue
        want = wanted_time(row.get("time", ""))
        for i, (name, n) in enumerate(cites):
            ok, detail = check_citation(name, int(n), want, files, check_time=(i == 0))
            (oks if ok else problems).append(f"report line {line_no}: {detail}")
    if not rows:
        problems.append("the Timeline table has no rows")
    return len(rows), problems, oks


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("report")
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--source", action="append", default=[], help="another file the timeline may cite (a chat export)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    if not Path(args.report).is_file():
        print(f"timeline-check: no such report: {args.report}")
        return 1
    for f in args.source:
        if not Path(f).is_file():  # a mistyped --source path (HB-220)
            print(f"timeline-check: no such --source file: {f}")
            return 1
    try:
        n, problems, oks = check(args.report, args.config, args.source)
    except ls.SourceError as e:
        print(f"timeline-check: {e}")
        return 1
    print(f"timeline-check: {args.report}")
    for o in oks:
        print(f"  OK    {o}")
    for p in problems:
        print(f"  FAIL  {p}")
    print(f"\n{n} timeline rows, {len(oks)} citations ok, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
