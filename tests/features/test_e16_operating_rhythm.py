"""E16, operating-rhythm: personal fragmentation, a proposed weekly layout, who books what.

Done when (plans/riva-todo-features.md): on a fixture calendar, focus hours before
and after the proposed layout are computed by script; the layout moves no meeting
that has other attendees unless it is marked "needs their OK".
"""

import json
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script, toml_path, write_config

rs = load_script("rhythm-stats")
BASELINE = REPO / "tests" / "baseline" / "operating-rhythm-marc.md"


class TestFixtureCalendar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = rs.compute(str(REPO / "helm.config.example.toml"))
        cls.weeks = {w["week"]: w for w in cls.res["weeks"]}

    def test_planted_fragmented_week(self):
        w1, w2 = self.weeks["2026-08-31"], self.weeks["2026-09-07"]
        # mock-data/README.md "Planted for tests": week 1 is fragmented
        self.assertEqual((w1["events"], w1["one_to_ones"], w1["one_to_one_days"], w1["focus_block_hours"]), (34, 8, 4, 4.5))
        self.assertEqual((w2["events"], w2["focus_block_hours"]), (22, 6.5))
        self.assertGreater(w1["short_gaps"], w2["short_gaps"])

    def test_focus_hours_before_and_after_come_from_the_script(self):
        f = self.res["facts"]
        self.assertEqual(f["rhythm.focus-hours-before.2026-08-31"], 15.25)
        self.assertEqual(f["rhythm.focus-hours-after.2026-08-31"], 21.25)
        self.assertEqual((f["rhythm.focus-hours-before"], f["rhythm.focus-hours-after"]), (40, 48.5))
        for w in self.weeks.values():
            self.assertGreaterEqual(w["focus_hours_after"], w["focus_hours_before"])

    def test_no_meeting_with_others_moves_without_needs_their_ok(self):
        self.assertTrue(self.res["moves"])
        self.assertEqual(self.res["facts"]["rhythm.moves-without-ok"], 0)
        for m in self.res["moves"]:
            self.assertGreater(m["attendee_count"], 1)
            self.assertTrue(m["needs_their_ok"], m)

    def test_only_one_to_ones_move_and_nothing_overlaps_after(self):
        cal = json.loads((REPO / "mock-data/calendar/events.json").read_text(encoding="utf-8-sig"))
        events = [rs.parse(e) for e in cal["events"]]
        for week in sorted({rs.monday(e["_day"]) for e in events}):
            evs = [e for e in events if rs.monday(e["_day"]) == week]
            placed, moves = rs.propose(evs, week)
            moved = {m["source"] for m in moves}
            for before, after in zip(evs, placed):
                slot_b, slot_a = (before["_day"], before["_s"]), (after["_day"], after["_s"])
                if before["source"] in moved:
                    self.assertTrue(rs.is_one_to_one(before), before["title"])
                    self.assertNotEqual(slot_b, slot_a)
                else:
                    self.assertEqual(slot_b, slot_a, before["title"])
            for a in placed:
                self.assertFalse(rs.overlaps(a["_day"], a["_s"], a["_e"], placed, a), a["title"])
                self.assertTrue(rs.DAY_START <= a["_s"] or a["source"] not in moved)

    def test_who_books_which_meetings(self):
        o = self.res["organizers"]
        self.assertEqual(o["outside"], {"pm-lee": 6, "vp-morgan": 6})
        # Meetings only (HB-214): marc's focus blocks and the declined event don't count.
        self.assertEqual(sum(o["engineering"].values()), 35)
        self.assertEqual(sum(o["engineering"].values()) + sum(o["outside"].values()), self.res["facts"]["rhythm.meetings"])
        self.assertEqual(o["engineering"]["marc"], 29)
        self.assertEqual(o["engineering"]["jomo-adeyemi"], 1)

    def test_recording_coverage(self):
        f = self.res["facts"]
        self.assertEqual(f["rhythm.recorded.dept-standup"], "0/10")
        self.assertEqual(f["rhythm.recorded.product-sync"], "2/2")
        self.assertEqual(f["rhythm.recorded.incident-review"], "0/1")
        self.assertEqual(f["rhythm.recorded.staff-meeting"], "not stated")

    def test_fact_cli_prints_only_the_value(self):
        code, out, err = run_script("rhythm-stats", "--fact", "rhythm.focus-hours-after.2026-08-31")
        self.assertEqual((code, out.strip()), (0, "21.25"), err)


class TestSmallCalendar(unittest.TestCase):
    """The rules on a hand-made calendar, through a test config."""

    def run_on(self, events):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "cal.json"
            p.write_text(json.dumps({"as_of": "2026-09-01", "window": {"start": "2026-09-01", "end": "2026-09-01"},
                                     "events": events}), encoding="utf-8")
            cfg = write_config(tmp, {"calendar.events": f'{{ kind = "file", path = {toml_path(p)} }}'})
            return rs.compute(str(cfg))

    def ev(self, start, end, title, n, **kw):
        return {"start": f"2026-09-01T{start}:00", "end": f"2026-09-01T{end}:00", "title": title,
                "organizer_id": "marc", "attendee_count": n, "recurring": False, "my_response": "organizer",
                "focus_block": n == 1, "source": f"x:{title}", **kw}

    def test_focus_counts_only_long_stretches(self):
        res = self.run_on([self.ev("10:00", "11:00", "Planning", 6), self.ev("11:15", "11:45", "Review", 4)])
        # 09:00-10:00 (60) and 11:45-17:00 (315) count; the 15-minute gap is a short gap
        self.assertEqual(res["facts"]["rhythm.focus-hours-before"], 6.25)  # window = that day only
        self.assertEqual(res["facts"]["rhythm.short-gaps"], 1)

    def test_group_meetings_never_move(self):
        res = self.run_on([self.ev("10:00", "11:00", "Planning", 6), self.ev("13:00", "13:30", "Sync", 3)])
        self.assertEqual(res["moves"], [])

    def test_declined_meetings_free_the_time(self):
        res = self.run_on([self.ev("10:00", "16:00", "Offsite", 9, my_response="declined")])
        self.assertEqual(res["facts"]["rhythm.focus-hours-before"], 8)


class TestBaselineReport(unittest.TestCase):
    def test_claims_and_drift_checks_pass(self):
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 wrong", out)
        code, out, err = run_script("drift-check", BASELINE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_header_tier_and_layout_rows(self):
        text = BASELINE.read_text(encoding="utf-8")
        self.assertIn("Tier: private", text)  # career.engineers is private
        section = text.split("## Proposed weekly layout", 1)[1].split("\n## ", 1)[0]
        rows = [l for l in section.splitlines() if l.startswith("| ") and "calendar-export:" in l]
        self.assertEqual(len(rows), rs.compute(str(REPO / "helm.config.example.toml"))["facts"]["rhythm.moves"])
        for r in rows:
            self.assertIn("| yes |", r)


if __name__ == "__main__":
    unittest.main()
