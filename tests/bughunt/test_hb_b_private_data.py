"""Bug-hunt repros, lane B batch 1: the private-data scripts (agenda-items, transcript-digest,
leads-note-inputs) and the `today` they share with escalation-stats and flow-stats.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md.
Every test builds its config and fixtures in a temporary folder; nothing is written
inside the repo.
"""

import json
import os
import re
import shutil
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
TRANSCRIPT = REPO / "mock-data" / "transcripts" / "2026-08-31-product-eng-sync.md"


def lit(path, tail=""):
    """A path (plus an optional pattern tail such as "/*.md") as a TOML literal string."""
    return "'" + Path(path).as_posix() + tail + "'"


def config(folder, sources=None, today=None):
    """The example config with each `key = entry` in `sources` replaced, written to folder/config.toml."""
    text = EXAMPLE
    for key, entry in (sources or {}).items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        text, n = pat.subn(lambda _m: f'"{key}" = {entry}', text)
        assert n == 1, key
    if today is not None:
        text, n = re.subn(r'^today = "2026-09-01"', today, text, flags=re.MULTILINE)
        assert n == 1
    p = Path(folder) / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


class TestHB200(unittest.TestCase):
    def test_toml_date_today_is_read_not_a_traceback(self):  # HB-200: an unquoted TOML date in `today` crashes three scripts
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, today="today = 2026-09-01")
            code, out, err = run("check-config", "--config", cfg, "--quiet")
            self.assertEqual(code, 0, out + err)  # check-config accepts it: a valid config
            code, out, err = run("agenda-items", "--config", cfg, "--meeting", "Platform sync", "--json")
            self.assertNotIn("Traceback", err)
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["next"]["source"], "calendar-export:EVT-014")
            code, out, err = run("escalation-stats", "--config", cfg, "--fact", "escalations.count")
            self.assertNotIn("Traceback", err)
            self.assertEqual((code, out.strip()), (0, "13"), err)
            code, out, err = run("flow-stats", "--config", cfg, "--json")
            self.assertNotIn("Traceback", err)
            self.assertEqual(code, 0, err)


class TestHB201(unittest.TestCase):
    def test_full_stem_picks_its_own_transcript(self):  # HB-201: --transcript <stem> fails when another file name starts with the stem
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t) / "transcripts"
            folder.mkdir()
            shutil.copy(TRANSCRIPT, folder / TRANSCRIPT.name)
            shutil.copy(TRANSCRIPT, folder / "2026-08-31-product-eng-sync-notes.md")  # a notes file next to it
            cfg = config(t, {"meetings.transcripts": f'{{ kind = "glob", path = {lit(folder, "/*.md")} }}'})
            stem = "2026-08-31-product-eng-sync"
            code, out, err = run("transcript-digest", "--config", cfg, "--transcript", stem, "--fact",
                                 f"digest.{stem}.lines")
            self.assertEqual((code, out.strip()), (0, "23"), err)


class TestHB202(unittest.TestCase):
    def test_transcript_that_is_not_utf8_gives_a_message_not_a_traceback(self):  # HB-202: a cp1252 or UTF-16 transcript crashes the script
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t) / "transcripts"
            folder.mkdir()
            shutil.copy(TRANSCRIPT, folder / TRANSCRIPT.name)
            text = "---\ndate: 2026-09-02\ntitle: Ledger sync\n---\n\n001 [00:00:01] tomas-guerrero: Tomás here.\n"
            (folder / "2026-09-02-ledger-sync.md").write_bytes(text.encode("cp1252"))
            cfg = config(t, {"meetings.transcripts": f'{{ kind = "glob", path = {lit(folder, "/*.md")} }}'})
            for args in (("--list",), (), ("--transcript", "2026-09-02")):
                code, out, err = run("transcript-digest", "--config", cfg, *args)
                self.assertNotIn("Traceback", err, args)
                self.assertIn("2026-09-02-ledger-sync.md", out + err, args)  # the message names the file


class TestHB203(unittest.TestCase):
    def test_non_json_source_is_not_read_as_empty(self):  # HB-203: a docs (non-JSON) source gives 0 topics / 0 decisions / 0 disagreements
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {
                "people.one-on-ones": '{ kind = "docs", path = "mock-data/one-on-ones", notes = "one file per person" }',
                "commitments.todo": '{ kind = "docs", path = "mock-data/commitments/todo.json", notes = "the TODO list" }',
                "decisions": '{ kind = "docs", path = "mock-data/decisions/decisions.json", notes = "records" }',
            })
            code, out, err = run("check-config", "--config", cfg, "--quiet")
            self.assertEqual(code, 0, out + err)
            # vp-morgan has a 1:1 file with 5 open topics; Platform sync has 2 TODO items; T-004 disagrees
            # with line 18; DEC-004 was decided on 2026-08-20. None of them may come back as a plain 0.
            checks = [
                ("agenda-items", "--person", "vp-morgan", "--fact", "agenda.vp-morgan.open-topics"),
                ("agenda-items", "--meeting", "Platform sync", "--fact", "agenda.meeting.platform-sync.items"),
                ("transcript-digest", "--transcript", "2026-08-31", "--fact",
                 "digest.2026-08-31-product-eng-sync.disagreements"),
                ("leads-note-inputs", "--fact", "leads.decisions-since.2026-08-18"),
            ]
            for script, *args in checks:
                code, out, err = run(script, "--config", cfg, *args)
                self.assertNotEqual((code, out.strip()), (0, "0"), f"{script} {args}: a false zero")
            code, out, err = run("agenda-items", "--config", cfg, "--person", "vp-morgan")
            self.assertNotIn("no 1:1 file for vp-morgan", out)
            # escalation-stats (found by the fixer, same class): incidents.escalations as docs gave
            # escalations.count = 0 (there are 13).
            cfg = config(t, {"incidents.escalations":
                             '{ kind = "docs", path = "mock-data/incidents/escalations.json", notes = "export" }'})
            code, out, err = run("escalation-stats", "--config", cfg, "--fact", "escalations.count")
            self.assertNotEqual((code, out.strip()), (0, "0"), "escalation-stats: a false zero")


class TestHB204(unittest.TestCase):
    def test_topic_with_no_source_is_not_counted(self):  # HB-204: an unsourced topic is left off the agenda but still counted
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t) / "one-on-ones"
            shutil.copytree(REPO / "mock-data" / "one-on-ones", folder)
            p = folder / "vp-morgan.json"
            rec = json.loads(p.read_text(encoding="utf-8-sig"))
            del rec["open_topics"][0]["source"]
            p.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
            cfg = config(t, {"people.one-on-ones": f'{{ kind = "glob", path = {lit(folder, "/*.json")} }}'})
            code, out, err = run("agenda-items", "--config", cfg, "--person", "vp-morgan", "--json")
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            self.assertEqual(len(res["unsourced"]), 1)
            self.assertEqual(res["facts"]["agenda.vp-morgan.open-topics"], 4)  # 5 in the file, 1 can't go on the agenda
            self.assertEqual(res["facts"]["agenda.vp-morgan.topics"], 7)


if __name__ == "__main__":
    unittest.main()
