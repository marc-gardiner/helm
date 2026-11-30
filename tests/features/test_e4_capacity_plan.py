"""E4 capacity-plan hours mode: capacity in hours over a window, and a scenario compare.

Done when (plans/riva-todo-features.md): per-team headroom in hours for two
scenarios, recomputed by script from the fixture. scripts/capacity-hours.py does
the computation; this test recomputes the key figures straight from the JSON
fixtures and checks the script agrees, that the planted leave hours over the
freeze are found, that a person move takes their leave with them, that a missing
source is said rather than guessed, that workload stays team-level, and that the
sample report (tests/baseline/capacity-plan-hours.md) passes the trust checks.
"""

import datetime as dt
import json
import re
import tempfile
import unittest

from helm_test_support import REPO, run_script, write_config

BASELINE = REPO / "tests" / "baseline" / "capacity-plan-hours.md"
MOCK = REPO / "mock-data"


def facts(*args, config=None):
    extra = ["--config", config] if config else []
    code, out, err = run_script("capacity-hours", "--json", *extra, *args)
    assert code == 0, out + err
    return json.loads(out)


def fixture(rel):
    return json.loads((MOCK / rel).read_text(encoding="utf-8-sig"))


def person_ids():
    ids = {e["id"] for e in fixture("career/engineers.json")["engineers"]}
    return ids | {s["lead"] for s in fixture("org.json")["squads"]}


HOURS = re.compile(r"(?<![\w-])-?\d+(\.\d+)?\s*(h|hours)\b")


class TestHeadroom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = facts()
        cls.f = cls.out["facts"]

    def test_two_scenarios_per_team(self):
        expected = {
            "as-is": {"growth": 20, "ledger": 62.7, "mobile": 156.5, "platform": -48.5},
            "borrow-mobile": {"growth": 20, "ledger": 62.7, "mobile": 51.5, "platform": 31.5},
        }
        for sc, teams in expected.items():
            for team, value in teams.items():
                self.assertAlmostEqual(self.f[f"capacity.hours.{sc}.{team}.headroom"], value, places=1,
                                       msg=f"{sc} {team}")

    def test_recomputed_from_the_fixture(self):
        cap = fixture("planning/capacity.json")["hours_view"]
        eng = fixture("career/engineers.json")["engineers"]
        esc = fixture("incidents/escalations.json")["escalations"]
        start, end = dt.date(2026, 9, 14), dt.date(2026, 9, 27)
        weekdays = sum(1 for i in range((end - start).days + 1) if (start + dt.timedelta(i)).weekday() < 5)
        self.assertEqual(weekdays, self.f["capacity.window.weekdays"])
        per = weekdays * cap["hours_per_day"]
        for team in ("ledger", "platform", "growth", "mobile"):
            gross = per * sum(1 for e in eng if e["squad"] == team)
            leave = 0
            for r in fixture("people/leave.json")["leave"]:
                if r["team"] != team:
                    continue
                a, b = max(start, dt.date.fromisoformat(r["start"])), min(end, dt.date.fromisoformat(r["end"]))
                leave += sum(1 for i in range((b - a).days + 1) if (a + dt.timedelta(i)).weekday() < 5) * 8 \
                    if a <= b else 0
            n_esc = sum(1 for e in esc if e["team"] == team)
            esc_h = n_esc * 14 / 90 * cap["escalation_hours_each"]
            ded = sum(d["hours"] for d in cap["dedicated"] if d["team"] == team)
            com = sum(p["hours"] for p in cap["packages"] if p["team"] == team)
            oncall = self.f[f"capacity.hours.as-is.{team}.oncall"]
            head = gross - leave - oncall - esc_h - ded - com
            self.assertAlmostEqual(self.f[f"capacity.hours.as-is.{team}.headroom"], round(head, 1), places=1,
                                   msg=team)
            self.assertEqual(self.f[f"capacity.hours.as-is.{team}.gross"], gross)
            self.assertEqual(self.f[f"capacity.hours.as-is.{team}.committed"], com)

    def test_planted_leave_over_the_freeze(self):
        # mock-data/README.md "Planted for tests": Growth 80, Mobile 56, Ledger 48, Platform 16 hours.
        for team, hours in {"growth": 80, "mobile": 56, "ledger": 48, "platform": 16}.items():
            self.assertEqual(self.f[f"capacity.hours.as-is.{team}.leave"], hours, team)

    def test_on_call_inside_the_window(self):
        # Week of 2026-09-08 (Platform) overlaps one weekday, week of 2026-09-22 (Growth) four,
        # and the unassigned week of 2026-09-15 five: uncovered as booked, Mobile's in borrow-mobile.
        self.assertEqual(self.f["capacity.hours.as-is.platform.oncall"], 5)
        self.assertEqual(self.f["capacity.hours.as-is.growth.oncall"], 20)
        self.assertEqual(self.f["capacity.hours.as-is.uncovered-oncall"], 25)
        self.assertEqual(self.f["capacity.hours.borrow-mobile.uncovered-oncall"], 0)
        self.assertEqual(self.f["capacity.hours.borrow-mobile.mobile.oncall"], 25)

    def test_escalation_load(self):
        self.assertEqual(self.f["capacity.escalations.ledger.count-90d"], 5)
        self.assertEqual(self.f["capacity.escalations.platform.count-90d"], 4)
        self.assertEqual(self.f["capacity.escalations.mobile.count-90d"], 4)
        self.assertEqual(self.f["capacity.escalations.growth.count-90d"], 0)
        self.assertEqual(self.f["capacity.escalations.platform.p1-90d"], 2)

    def test_fte_gap(self):
        self.assertEqual(self.f["capacity.hours.as-is.platform.fte-gap"], 0.6)
        self.assertEqual(self.f["capacity.hours.borrow-mobile.platform.fte-gap"], 0)


class TestMovesAndGaps(unittest.TestCase):
    def test_a_moved_person_takes_their_leave(self):
        f = facts("--scenario", "custom", "--move", "person:yuki-sato=mobile")["facts"]
        self.assertEqual(f["capacity.hours.custom.growth.leave"], 0)
        self.assertEqual(f["capacity.hours.custom.mobile.leave"], 56 + 80)
        self.assertEqual(f["capacity.hours.custom.growth.gross"], 480)

    def test_a_duty_move(self):
        f = facts("--scenario", "custom", "--move", "duty:PKG-04=mobile")["facts"]
        self.assertEqual(f["capacity.hours.custom.platform.committed"], 300)
        self.assertEqual(f["capacity.hours.custom.mobile.committed"], 260)

    def test_fact_prints_only_the_value(self):
        code, out, err = run_script("capacity-hours", "--fact", "capacity.hours.as-is.platform.headroom")
        self.assertEqual((code, out.strip()), (0, "-48.5"), err)
        code, _, _ = run_script("capacity-hours", "--fact", "capacity.no-such-fact")
        self.assertEqual(code, 1)

    def test_missing_source_is_said_not_guessed(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"people.leave": '{ kind = "none" }'})
            out = facts(config=cfg)
        self.assertIn("no data for people.leave: leave counted as 0", out["notes"])
        self.assertEqual(out["facts"]["capacity.hours.as-is.growth.leave"], 0)

    def test_another_window_drops_the_booked_packages(self):
        out = facts("--start", "2026-09-07", "--end", "2026-09-11", "--scenario", "as-is")
        self.assertEqual(out["facts"]["capacity.hours.as-is.platform.committed"], 0)
        self.assertTrue(any("not the booked window" in n for n in out["notes"]))


class TestTeamLevelOnly(unittest.TestCase):
    def check_text(self, text, where):
        ids = person_ids()
        for n, line in enumerate(text.splitlines(), 1):
            named = [p for p in ids if re.search(rf"(?<![\w-]){re.escape(p)}(?![\w-])", line)]
            if not named:
                continue
            self.assertFalse(line.lstrip().startswith("|"), f"{where}:{n} a table row names {named}: {line}")
            self.assertIsNone(HOURS.search(line), f"{where}:{n} pairs {named} with hours: {line}")

    def test_script_output(self):
        code, out, err = run_script("capacity-hours", "--move", "person:lee-park=ledger")
        self.assertEqual(code, 0, err)
        self.check_text(out, "capacity-hours.py")

    def test_sample_report(self):
        self.check_text(BASELINE.read_text(encoding="utf-8"), BASELINE.name)


class TestSampleReport(unittest.TestCase):
    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 wrong", out)
        self.assertIn("0 unchecked", out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", BASELINE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_header(self):
        text = BASELINE.read_text(encoding="utf-8")
        self.assertIn("Config: example · As of: 2026-09-01 · Tier: private", text)
        self.assertIn("## Summary", text)

    def test_every_scenario_table_cell_matches_the_script(self):
        f = facts()["facts"]
        cols = ["gross", "leave", "oncall", "escalations", "dedicated", "committed", "headroom", "fte-gap"]
        scenario, checked = None, 0
        for line in BASELINE.read_text(encoding="utf-8").splitlines():
            m = re.match(r"## Scenario (\S+):", line)
            if m:
                scenario = m.group(1)
                continue
            if line.startswith("## "):
                scenario = None
            if not scenario or not line.startswith("| ") or line.startswith("| Team"):
                continue
            cells = [c.strip().strip("*") for c in line.strip("|").split("|")]
            for col, value in zip(cols, cells[1:]):
                self.assertAlmostEqual(float(value), f[f"capacity.hours.{scenario}.{cells[0]}.{col}"], places=1,
                                       msg=f"{scenario} {cells[0]} {col}")
                checked += 1
        self.assertEqual(checked, 2 * 4 * len(cols))


if __name__ == "__main__":
    unittest.main()
