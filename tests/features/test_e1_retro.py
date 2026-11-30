"""E1, retro timeline mode: a sourced timeline from a transcript or a chat export.

Done when (plans/todo-list-features.md, a Phase 0 pilot on real data that runs from
the company workspace): every timeline entry cites a line in the export. Here the mode
is built and tested on mock data: tests/baseline/retro-timeline.md is a skill run
of `retro timeline INC-252` (the chat thread pasted as INC-252) on the example
config, and scripts/timeline-check.py proves each row's citation and time against
the source, for chat exports and for `meetings.transcripts` alike.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script

REPORT = REPO / "tests" / "baseline" / "retro-timeline.md"
PEOPLE = sorted(json.loads((REPO / "mock-data/people/names.json").read_text(encoding="utf-8-sig"))["people"])
rp = load_script("report_parts")
cc = load_script("check-config")
tc = load_script("timeline-check")

HEAD = "# T\n\nConfig: example · As of: 2026-09-01 · Tier: private\nSources: `meetings.transcripts`\n\n"


def report(rows, folder):
    text = HEAD + "## Timeline\n\n| Time | Event | Category | Source |\n|---|---|---|---|\n" + \
        "\n".join(f"| {t} | {e} | process | {s} |" for t, e, s in rows) + "\n"
    p = Path(folder) / "r.md"
    p.write_text(text, encoding="utf-8")
    return p


class TestBaselineTimeline(unittest.TestCase):
    def test_every_entry_cites_a_line_and_passes(self):
        code, out, err = run_script("timeline-check", REPORT)
        self.assertEqual(code, 0, out + err)
        n, problems, oks = tc.check(REPORT)
        self.assertGreaterEqual(n, 5)
        self.assertEqual(problems, [])
        self.assertGreaterEqual(len(oks), n)

    def test_timeline_is_blameless(self):
        rows = tc.timeline_rows(REPORT.read_text(encoding="utf-8"))
        person = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, PEOPLE)) + r")(?![\w-])")
        for _, row in rows:
            self.assertIsNone(person.search(row["event"]), row["event"])
            self.assertIn(row["category"], ("people", "process", "technology"))

    def test_findings_and_continuity_use_follow_through(self):
        text = REPORT.read_text(encoding="utf-8")
        for heading in ("## Findings", "## Continuity", "## Actions"):
            self.assertIn(heading, text)
        self.assertIn("Seen coming?", text)
        self.assertIn("never tracked", text)
        self.assertIn("MOB-403", text)

    def test_header_claims_and_drift(self):
        parsed = rp.read_report(REPORT)
        meta = cc.load_source_meta()
        self.assertEqual(parsed["tier"], cc.strictest_tier([meta[k]["tier"] for k in parsed["sources"]]))
        code, out, err = run_script("claims-check", REPORT)
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("drift-check", REPORT, "--dir", REPORT.parent)
        self.assertEqual(code, 0, out + err)


class TestTimelineCheckOnTranscripts(unittest.TestCase):
    SYNC = "2026-08-31-product-eng-sync.md"

    def test_transcript_citations_by_utterance_number(self):
        with tempfile.TemporaryDirectory() as t:
            ok = report([("00:01:44", "Launch date held, with a fallback", f"`{self.SYNC}:12`"),
                         ("00:02:03", "Daily status agreed", f"`{self.SYNC}:014`"),
                         ("00:02:35", "Budget pre-read moved", f"`{self.SYNC}:18`, `{self.SYNC}:19`")], t)
            code, out, err = run_script("timeline-check", ok)
        self.assertEqual(code, 0, out + err)
        self.assertIn("3 timeline rows, 4 citations ok, 0 problems", out)

    def test_each_fault_is_caught(self):
        bad = [
            ("00:01:44", "no citation at all", "the meeting"),
            ("00:09:00", "wrong time", f"`{self.SYNC}:12`"),
            ("00:01:44", "no such utterance", f"`{self.SYNC}:99`"),
            ("00:01:44", "unknown file", "`no-such-meeting.md:12`"),
            ("", "no time", f"`{self.SYNC}:12`"),
        ]
        with tempfile.TemporaryDirectory() as t:
            code, out, err = run_script("timeline-check", report(bad, t))
        self.assertEqual(code, 1, out + err)
        self.assertEqual(out.count("FAIL"), len(bad), out)

    def test_chat_export_given_by_path(self):
        with tempfile.TemporaryDirectory() as t:
            export = Path(t) / "thread.txt"
            export.write_text("**ops** — 2026-08-27 09:15\nsomething broke\n\n**ops** — 09:40\nrolled back\n",
                              encoding="utf-8")
            r = report([("09:15", "Break reported", "`thread.txt:2`"), ("09:40", "Rolled back", "`thread.txt:5`")], t)
            code, out, err = run_script("timeline-check", r, "--source", export)
            self.assertEqual(code, 0, out + err)
            code, out, err = run_script("timeline-check", r)  # not a configured source, not given
            self.assertEqual(code, 1, out + err)


if __name__ == "__main__":
    unittest.main()
