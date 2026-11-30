"""Bug-hunt repros, lane B batch 2: flow-stats (flow-audit E3) and rhythm-stats (operating-rhythm E16).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md.
Every test builds its config (and any changed fixture) in a temporary folder, with output_dir set
to an empty temporary folder; nothing is written inside the repo.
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


def config(folder, sources=None):
    """The example config with each `key = entry` in `sources` replaced and output_dir set to an
    empty folder inside `folder`; written to folder/config.toml."""
    text = EXAMPLE
    for key, entry in (sources or {}).items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        text, n = pat.subn(lambda _m: f'"{key}" = {entry}', text)
        assert n == 1, key
    out = Path(folder) / "out"
    out.mkdir(exist_ok=True)
    text, n = re.subn(r"^output_dir = .*$", f"output_dir = '{out.as_posix()}/'", text, flags=re.MULTILINE)
    assert n == 1
    p = Path(folder) / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def docs(path):
    return f'{{ kind = "docs", path = "{path}", notes = "the same JSON, read as documents" }}'


def file_entry(path):
    return f"{{ kind = \"file\", path = '{Path(path).as_posix()}' }}"


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def fixture(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8-sig"))


class TestHB211(unittest.TestCase):
    @bughunt
    def test_non_json_sources_are_no_data_not_zero(self):  # HB-211: flow-stats reads a docs source as empty -> 0 outside-team, 0 escalation share, no flagged board
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"career.engineers": docs("mock-data/career/engineers.json"),
                             "work.boards": docs("mock-data/work/boards.json"),
                             "incidents.escalations": docs("mock-data/incidents/escalations.json")})
            code, out, _ = run("flow-stats", "--config", cfg)
            self.assertEqual(code, 0)
            for key in ("career.engineers", "work.boards", "incidents.escalations"):
                self.assertIn(f"no data for {key}", out)
            # With JSON the planted LED-125 is outside its team and Growth's board is flagged; a source
            # the script can't read must leave the figure out (--fact exits 1, as for `none`), never 0.
            for fact in ("flow.outside-team", "flow.board-order-flagged"):
                code, out, err = run("flow-stats", "--config", cfg, "--fact", fact)
                self.assertEqual(code, 1, f"{fact} printed {out.strip()!r}")
            # Without escalation data the script falls back to the `escalation` label (as it does for
            # `none`): Ledger's S17 escalation share is 23, not 0.
            code, out, _ = run("flow-stats", "--config", cfg, "--fact", "flow.commit-done.ledger.2026-S17.escalation-share-pct")
            self.assertEqual(out.strip(), "23")


class TestHB212(unittest.TestCase):
    @bughunt
    def test_baseline_uses_the_latest_finished_sprint(self):  # HB-212: the baseline takes a sprint that started yesterday (0% done) as "latest"
        with tempfile.TemporaryDirectory() as t:
            org = fixture("mock-data/org.json")
            org["sprints"].append({"id": "2026-S19", "start": "2026-08-31", "end": "2026-09-11"})  # under way on 2026-09-01
            tickets = fixture("mock-data/work/tickets.json")
            n = 0
            for tk in tickets["tickets"]:
                if tk["team"] == "ledger" and tk["status_category"] != "done" and n < 3:
                    tk["sprints"] = list(tk.get("sprints") or []) + ["2026-S19"]
                    n += 1
            (Path(t) / "org.json").write_text(json.dumps(org), encoding="utf-8")
            (Path(t) / "tickets.json").write_text(json.dumps(tickets), encoding="utf-8")
            cfg = config(t, {"org": file_entry(Path(t) / "org.json"), "work.tickets": file_entry(Path(t) / "tickets.json")})
            # S18 (ended 2026-08-28) is Ledger's latest finished sprint: 41% done, 19% escalation share.
            code, out, err = run("flow-stats", "--config", cfg, "--fact", "flow.baseline.ledger.commit-done-pct")
            self.assertEqual((code, out.strip()), (0, "41"), err)
            code, out, err = run("flow-stats", "--config", cfg, "--fact", "flow.baseline.ledger.escalation-share-pct")
            self.assertEqual((code, out.strip()), (0, "19"), err)


class TestHB213(unittest.TestCase):
    @bughunt
    def test_non_json_calendar_is_no_data_not_zero(self):  # HB-213: rhythm-stats reads a docs calendar as empty -> 0 moves, 0 organizers, exit 0
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"calendar.events": docs("mock-data/calendar/events.json")})
            code, out, _ = run("rhythm-stats", "--config", cfg)
            self.assertIn("no data for calendar.events", out)
            for fact in ("rhythm.moves", "rhythm.organizers.engineering", "rhythm.organizers.outside"):
                code, out, _ = run("rhythm-stats", "--config", cfg, "--fact", fact)
                self.assertEqual(code, 1, f"{fact} printed {out.strip()!r}")

    @bughunt
    def test_non_json_org_is_named_as_no_data(self):  # HB-213: a docs org silently counts every squad lead as outside engineering
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"org": docs("mock-data/org.json")})
            code, out, _ = run("rhythm-stats", "--config", cfg)
            self.assertEqual(code, 0)
            # The same output a `none` org gives: the gap is named, not hidden.
            self.assertIn("no data for org", out)


class TestHB214(unittest.TestCase):
    @bughunt
    def test_meetings_booked_counts_meetings_only(self):  # HB-214: "meetings booked" counts solo focus blocks and declined events (44 + 12 = 56 events, 47 meetings)
        facts = {}
        for fact in ("rhythm.meetings", "rhythm.organizers.engineering", "rhythm.organizers.outside"):
            code, out, err = run("rhythm-stats", "--fact", fact)
            self.assertEqual(code, 0, err)
            facts[fact] = int(out.strip())
        # The script's own rule: a meeting has other attendees and was not declined; solo events are
        # the owner's own time. Who books the meetings must add up to the meetings.
        self.assertEqual(facts["rhythm.organizers.engineering"] + facts["rhythm.organizers.outside"],
                         facts["rhythm.meetings"])
        self.assertEqual(facts["rhythm.organizers.engineering"], 35)


if __name__ == "__main__":
    unittest.main()
