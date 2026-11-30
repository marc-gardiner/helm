"""Bug-hunt repros, lane B batch 3: escalation-stats leave dates, agenda-items, transcript-digest line
numbers and the flow-stats earlier baseline.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md (Batch 3).
Every test builds its config and fixtures in a temporary folder; nothing is written inside the repo.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)


def fixture(rel):
    return json.loads((REPO / "mock-data" / rel).read_text(encoding="utf-8-sig"))


def config(folder, files=None, sources=None):
    """The example config with output_dir set to an empty temp folder (`<folder>/out`); each key in
    `files` pointed at a temp JSON file holding that object, each key in `sources` set as given."""
    text = EXAMPLE
    entries = dict(sources or {})
    for key, obj in (files or {}).items():
        p = Path(folder) / (key.replace(".", "_") + ".json")
        p.write_text(json.dumps(obj), encoding="utf-8")
        entries[key] = "{ kind = \"file\", path = '" + p.as_posix() + "' }"
    for key, entry in entries.items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        text, n = pat.subn(lambda _m: f'"{key}" = {entry}', text)
        assert n == 1, key
    out = Path(folder) / "out"
    out.mkdir(exist_ok=True)
    text = text.replace('output_dir = ".untracked/"', f"output_dir = '{out.as_posix()}'")
    p = Path(folder) / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
    return r.returncode, r.stdout, r.stderr


class TestHB226(unittest.TestCase):
    @bughunt
    def test_leave_with_datetimes_is_read(self):  # HB-226: an ISO datetime in people.leave crashes every escalation-stats run
        with tempfile.TemporaryDirectory() as t:
            leave = fixture("people/leave.json")
            for r in leave["leave"]:
                r["start"] += "T00:00:00"
                r["end"] += "T23:59:59"
            cfg = config(t, files={"people.leave": leave})
            code, out, err = run("escalation-stats", "--config", cfg, "--fact", "oncall.leave-clashes")
            self.assertNotIn("Traceback", err)
            self.assertEqual(code, 0, err[-300:])
            self.assertEqual(out.strip(), "1")  # the same clash as with date-only leave (lee-park, week of 2026-09-08)


class TestHB227(unittest.TestCase):
    @bughunt
    def test_docs_calendar_is_no_data_not_no_meeting(self):  # HB-227: a docs/mcp calendar reads as "Next: none found"
        for entry in ('{ kind = "docs", path = "mock-data/calendar/events.json", notes = "calendar export" }',
                      '{ kind = "mcp", server = "outlook", notes = "read the calendar" }'):
            with self.subTest(entry=entry), tempfile.TemporaryDirectory() as t:
                cfg = config(t, sources={"calendar.events": entry})
                code, out, err = run("agenda-items", "--config", cfg, "--meeting", "Platform sync", "--json")
                self.assertEqual(code, 0, err)
                res = json.loads(out)
                self.assertIn("calendar.events", res["no_data"])


class TestHB228(unittest.TestCase):
    @bughunt
    def test_empty_meeting_name_is_refused(self):  # HB-228: --meeting "" matches 17 TODO items, fact id agenda.meeting..items
        for name in ("", "   "):
            with self.subTest(name=repr(name)), tempfile.TemporaryDirectory() as t:
                cfg = config(t)
                code, out, err = run("agenda-items", "--config", cfg, "--meeting", name)
                self.assertNotEqual(code, 0, out[-300:])
                self.assertNotIn("agenda.meeting..items", out)


TWO_PART = """---
date: 2026-09-02
title: Two-part sync
attendee_ids: marc, pm-lee
source: meeting-tool recording 2026-09-02, two parts
fact: 99 | The pen-test quote is needed by 2026-09-20.
---

001 [00:00:01] marc: Part one.
002 [00:00:05] pm-lee: Decision: we ship the launch on 2026-09-22.
003 [00:00:09] marc: Action on me: send the notes by 2026-09-03.
001 [00:30:01] marc: Part two, after the break.
002 [00:30:05] pm-lee: Fine.
"""


class TestHB229(unittest.TestCase):
    def transcript_config(self, t):
        folder = Path(t) / "transcripts"
        folder.mkdir()
        (folder / "2026-09-02-two-part.md").write_text(TWO_PART, encoding="utf-8")
        return config(t, sources={"meetings.transcripts": "{ kind = \"file\", path = '" + (folder / "*.md").as_posix() + "' }"})

    @bughunt
    def test_repeated_line_number_does_not_drop_a_decision(self):  # HB-229: a restarted numbering overwrites line 002, the decision vanishes
        with tempfile.TemporaryDirectory() as t:
            cfg = self.transcript_config(t)
            code, out, err = run("transcript-digest", "--config", cfg, "--transcript", "2026-09-02",
                                 "--fact", "digest.2026-09-02-two-part.decisions")
            refused = code == 1 and re.search(r"\b0*2\b", err) and "Traceback" not in err
            # Either the decision on the first line 002 is counted, or the run stops and names the repeated number.
            self.assertTrue(refused or out.strip() == "1", (code, out, err[-300:]))

    @bughunt
    def test_fact_citing_a_line_past_the_end_is_reported(self):  # HB-229: fact: 99 in a 5-line transcript passes silently
        with tempfile.TemporaryDirectory() as t:
            cfg = self.transcript_config(t)
            code, out, err = run("transcript-digest", "--config", cfg, "--transcript", "2026-09-02")
            self.assertNotIn("Traceback", err)
            self.assertIn("99", err, "a header fact citing a line the transcript doesn't have must be named")


class TestHB230(unittest.TestCase):
    @bughunt
    def test_unreadable_earlier_baseline_does_not_stop_the_run(self):  # HB-230: a broken earlier baseline makes every flow-stats figure exit 1
        for content in (b'{"as_of": "2026-08-15", "metrics": {', '{"as_of": "2026-08-15", "metrics": {}}'.encode("utf-16")):
            with self.subTest(content=content[:12]), tempfile.TemporaryDirectory() as t:
                cfg = config(t)
                (Path(t) / "out" / "flow-baseline-2026-08-15.json").write_bytes(content)
                code, out, err = run("flow-stats", "--config", cfg, "--fact", "flow.baseline.ledger.cfr-pct")
                self.assertNotIn("Traceback", err)
                self.assertEqual((code, out.strip()), (0, "22"), err[-300:])

    @bughunt
    def test_missing_against_file_is_an_error(self):  # HB-230: --against <typo> says "No earlier baseline to compare with", exit 0
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t)
            missing = Path(t) / "flow-baseline-2026-08-01.json"
            code, out, err = run("flow-stats", "--config", cfg, "--against", missing)
            self.assertNotEqual(code, 0, "the file asked for doesn't exist")
            self.assertIn("flow-baseline-2026-08-01.json", err)


if __name__ == "__main__":
    unittest.main()
