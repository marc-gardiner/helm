"""ROADMAP item 2: the release freeze window lives in calendar.business-events.

Done when: release-readiness, capacity-plan's hours view (capacity-hours.py) and
incident-review's on-call cover (escalation-stats.py) take the window from the
freeze event in `calendar.business-events` (internal) instead of private
`people.leave`; `--freeze` still overrides it; with no data for the key, or no
freeze event, the window is "unknown", never guessed; and the leave fixture no
longer carries a `freeze_window`. Planted (mock-data/README.md): the freeze event
`release-freeze-2026-09`, 2026-09-14 to 2026-09-27.
"""

import json
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script, toml_path, write_config

rr = load_script("release-readiness")
ft = load_script("fact_tool")
od = load_script("ops-dates")
EXAMPLE = REPO / "helm.config.example.toml"
EVENTS = json.loads((REPO / "mock-data" / "calendar" / "business-events.json").read_text(encoding="utf-8"))
NONE = '{ kind = "none" }'


def events_without_freeze(folder, change=None):
    """A copy of the business events with the freeze removed (or changed by `change`)."""
    data = json.loads(json.dumps(EVENTS))
    if change is None:
        data["events"] = [e for e in data["events"] if not e.get("freeze")]
    else:
        for e in data["events"]:
            if e.get("freeze"):
                change(e)
    p = Path(folder) / "business-events.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return '{ kind = "file", path = ' + toml_path(p) + " }"


class TestFixture(unittest.TestCase):
    def test_one_freeze_event_and_no_freeze_in_leave(self):
        freezes = [e for e in EVENTS["events"] if e.get("freeze") is True]
        self.assertEqual([(e["id"], e["date"], e["end"]) for e in freezes],
                         [("release-freeze-2026-09", "2026-09-14", "2026-09-27")])
        leave = json.loads((REPO / "mock-data" / "people" / "leave.json").read_text(encoding="utf-8"))
        self.assertNotIn("freeze_window", leave)
        sources = (REPO / "docs" / "SOURCES.md").read_text(encoding="utf-8")
        self.assertNotIn("`freeze_window`", sources)
        self.assertIn("`events[].freeze`", sources)

    def test_no_script_reads_a_freeze_window_from_leave(self):
        for p in (REPO / "scripts").glob("*.py"):
            if p.name == "check-fixtures.py":
                continue  # it checks the field is gone
            # a read like leave.get("freeze_window") or data["people.leave"].get("freeze_window")
            self.assertNotIn('.get("freeze_window")', p.read_text(encoding="utf-8"), p.name)


class TestRule(unittest.TestCase):
    def test_in_force_or_next(self):
        import datetime as dt
        evs = [{"id": "a", "freeze": True, "date": "2026-07-01", "end": "2026-07-05"},
               {"id": "b", "freeze": True, "date": "2026-12-14", "end": "2026-12-31"},
               {"id": "c", "freeze": True, "date": "2026-09-14", "end": "2026-09-27"}]
        self.assertEqual(ft.freeze_from_events(evs, dt.date(2026, 9, 1))["id"], "c")
        self.assertEqual(ft.freeze_from_events(evs, dt.date(2026, 9, 20))["id"], "c")  # in force
        self.assertEqual(ft.freeze_from_events(evs, dt.date(2026, 10, 1))["id"], "b")
        self.assertIsNone(ft.freeze_from_events(evs, dt.date(2027, 1, 1)))

    def test_bad_freeze_event_is_an_error_not_no_freeze(self):
        import datetime as dt
        with self.assertRaises(ValueError):
            ft.freeze_from_events([{"id": "x", "freeze": True, "date": "2026-09-14"}], dt.date(2026, 9, 1))
        with self.assertRaises(ValueError):
            ft.freeze_from_events([{"id": "x", "freeze": True, "date": "2026-09-14", "end": "2026-09-01"}],
                                  dt.date(2026, 9, 1))


class TestReleaseReadiness(unittest.TestCase):
    def test_window_comes_from_the_calendar(self):
        res = rr.run(str(EXAMPLE))
        self.assertEqual(res["facts"]["freeze.window"], "2026-09-14 to 2026-09-27")
        self.assertEqual(res["facts"]["freeze.risky-ids"], "MOB-418")
        self.assertEqual(res["freeze"]["source"], "calendar.business-events:release-freeze-2026-09")
        self.assertIn("calendar.business-events", res["sources_read"])

    def test_freeze_argument_overrides_and_skips_the_calendar(self):
        res = rr.run(str(EXAMPLE), freeze_window=("2026-09-01", "2026-09-12"))
        self.assertEqual(res["facts"]["freeze.window"], "2026-09-01 to 2026-09-12")
        self.assertEqual(res["freeze"]["releases"], ["auth-v2-cutover"])
        self.assertNotIn("calendar.business-events", res["sources_read"])

    def test_no_calendar_data_is_unknown_never_a_guess(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = write_config(d, {"calendar.business-events": NONE})
            for fid in ("freeze.window", "freeze.items", "freeze.risky-ids"):
                code, out, err = run_script("release-readiness", "--config", cfg, "--fact", fid)
                self.assertEqual((code, out.strip()), (0, "no data for calendar.business-events"), fid + err)
            code, out, err = run_script("release-readiness", "--config", cfg, "--fact", "release.count")
            self.assertEqual((code, out.strip()), (0, "5"), err)
            code, out, _ = run_script("release-readiness", "--config", cfg)
            self.assertIn("freeze window unknown", out)
            # --freeze still works without the calendar
            code, out, err = run_script("release-readiness", "--config", cfg, "--freeze", "2026-09-14", "2026-09-27",
                                        "--fact", "freeze.risky-ids")
            self.assertEqual((code, out.strip()), (0, "MOB-418"), err)

    def test_calendar_with_no_freeze_says_none_scheduled(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = write_config(d, {"calendar.business-events": events_without_freeze(d)})
            code, out, err = run_script("release-readiness", "--config", cfg, "--fact", "freeze.window")
            self.assertEqual((code, out.strip()), (0, "none scheduled"), err)
            code, out, err = run_script("release-readiness", "--config", cfg, "--fact", "freeze.items")
            self.assertEqual(code, 1)
            self.assertIn("no release freeze", err)

    def test_freeze_event_without_an_end_stops_the_run(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = write_config(d, {"calendar.business-events": events_without_freeze(d, lambda e: e.pop("end"))})
            code, out, err = run_script("release-readiness", "--config", cfg, "--fact", "freeze.window")
            self.assertEqual(code, 1)
            self.assertIn("needs a `date` and an `end`", err)
            self.assertNotIn("Traceback", err)


class TestCapacityHours(unittest.TestCase):
    def test_falls_back_to_the_calendar_freeze(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = write_config(d, {"planning.capacity": NONE})
            code, out, err = run_script("capacity-hours", "--config", cfg, "--fact", "capacity.window.start")
            self.assertEqual((code, out.strip()), (0, "2026-09-14"), err)
            code, out, err = run_script("capacity-hours", "--config", cfg)
            self.assertIn("window from calendar.business-events:release-freeze-2026-09", out)

    def test_no_window_anywhere_stops_and_asks(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = write_config(d, {"planning.capacity": NONE, "calendar.business-events": NONE})
            code, out, err = run_script("capacity-hours", "--config", cfg, "--fact", "capacity.window.start")
            self.assertEqual(code, 1)
            self.assertIn("no data for calendar.business-events", out + err)
            self.assertIn("--start and --end", out + err)


class TestOnCallCover(unittest.TestCase):
    def test_freeze_weeks_from_the_calendar(self):
        code, out, err = run_script("escalation-stats", "--config", EXAMPLE, "--fact", "oncall.freeze-window")
        self.assertEqual((code, out.strip()), (0, "2026-09-14 to 2026-09-27"), err)
        code, out, err = run_script("escalation-stats", "--config", EXAMPLE, "--fact", "oncall.freeze-weeks")
        self.assertEqual((code, out.strip()), (0, "2026-09-08, 2026-09-15, 2026-09-22"), err)

    def test_no_calendar_data_leaves_the_freeze_out(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = write_config(d, {"calendar.business-events": NONE})
            code, out, err = run_script("escalation-stats", "--config", cfg, "--fact", "oncall.freeze-window")
            self.assertEqual(code, 1)
            self.assertIn("no data for calendar.business-events", err)
            code, out, err = run_script("escalation-stats", "--config", cfg, "--fact", "oncall.leave-clashes")
            self.assertEqual((code, out.strip()), (0, "1"), err)


class TestOpsDates(unittest.TestCase):
    def test_the_leads_now_see_the_freeze(self):
        res = od.compute(str(EXAMPLE), 14, "internal")
        self.assertIn("Release freeze 2026-09-14 to 2026-09-27", [i["title"] for i in res["items"]])
        self.assertEqual(res["facts"]["ops.items-in-window.14d-internal"], 20)
        self.assertNotIn("people.leave", res["sources_read"])


class TestSamples(unittest.TestCase):
    def test_sample_reports(self):
        for name, tier in (("release-readiness-all.md", "internal"), ("risk-scan-leads.md", "internal"),
                           ("incident-review-escalations.md", "private"), ("leads-note.md", "internal")):
            report = REPO / "tests" / "baseline" / name
            text = report.read_text(encoding="utf-8")
            self.assertIn(f"Tier: {tier}", text, name)
            self.assertIn("`calendar.business-events`", text.splitlines()[3], name)
            self.assertNotIn("--freeze", text, name)
            code, out, err = run_script("claims-check", report, "--config", EXAMPLE)
            self.assertEqual(code, 0, out + err)
            code, out, err = run_script("drift-check", report, "--dir", REPO / "tests" / "baseline")
            self.assertEqual(code, 0, out + err)

    def test_skills_read_the_calendar_for_the_freeze(self):
        for skill in ("release-readiness", "capacity-plan", "incident-review"):
            text = (REPO / ".claude" / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            data = text.split("## Data it reads", 1)[1].split("\n## ", 1)[0]
            self.assertIn("`calendar.business-events`", data, skill)
            self.assertNotIn("freeze window in\n   `people.leave`", text, skill)
            self.assertNotIn("freeze window from `people.leave`", text, skill)


if __name__ == "__main__":
    unittest.main()
