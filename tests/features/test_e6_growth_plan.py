"""E6 growth-plan goal: one goal in the HR system's goal shape, with dated milestones.

Done when (plans/riva-todo-features.md): a goal with dated milestones, each mapped
to a framework competency. The mock ladders stand in for the department's career
framework (career.lead-ladder / career.engineer-ladder). The sample run
(tests/baseline/growth-plan-goal.md) is checked by scripts/goal-check.py: dates
in order inside the goal window, each competency an exact ladder dimension, a
done signal on each. Broken goals fail it, and pointing the ladder key at another
framework changes which competencies count. The trust checks pass on the sample.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, run_script, write_config

SAMPLE = REPO / "tests" / "baseline" / "growth-plan-goal.md"
LADDER = REPO / "mock-data" / "career" / "lead-ladder.md"


def goal_check(report, *args):
    return run_script("goal-check", report, *args)


def ladder_dimensions():
    text = LADDER.read_text(encoding="utf-8")
    section = text[text.index("## Dimensions"):text.index("## Promotion readiness")]
    return [re.sub(r"^\d+\.\s*", "", m) for m in re.findall(r"^### (.+)$", section, re.MULTILINE)]


def milestone_rows(text):
    goal = text[text.index("## Goal"):]
    goal = goal[:goal.index("\n## ", 3)]
    rows = [l for l in goal.splitlines() if re.match(r"\| \d{4}-\d{2}-\d{2} \|", l)]
    return [[c.strip() for c in r.strip("|").split("|")] for r in rows]


class TestSampleGoal(unittest.TestCase):
    def test_goal_check_passes(self):
        code, out, err = goal_check(SAMPLE)
        self.assertEqual(code, 0, out + err)

    def test_every_milestone_dated_and_mapped(self):
        rows = milestone_rows(SAMPLE.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(rows), 3)
        dims = ladder_dimensions()
        self.assertEqual(len(dims), 5)
        dates = [r[0] for r in rows]
        self.assertEqual(dates, sorted(dates))
        for due, _milestone, competency, signal in rows:
            self.assertIn(competency, dims, due)
            self.assertTrue(signal, due)
        self.assertTrue(dates[0] >= "2026-09-01" and dates[-1] <= "2027-05-31")

    def test_goal_is_six_to_nine_months(self):
        code, out, _ = goal_check(SAMPLE, "--fact", "goal.tomas-guerrero.months")
        self.assertEqual(code, 0)
        self.assertTrue(6 <= int(out) <= 9, out)

    def test_gap_dimensions_each_get_a_milestone(self):
        comps = {r[2] for r in milestone_rows(SAMPLE.read_text(encoding="utf-8"))}
        self.assertTrue({"Stakeholder influence", "People development"} <= comps)

    def test_claims_and_drift(self):
        code, out, err = run_script("claims-check", SAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unchecked", out)
        code, out, err = run_script("drift-check", SAMPLE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_header_is_private(self):
        self.assertIn("· Tier: private", SAMPLE.read_text(encoding="utf-8"))


class TestBrokenGoals(unittest.TestCase):
    def broken(self, old, new):
        text = SAMPLE.read_text(encoding="utf-8")
        self.assertIn(old, text)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, "g.md")
            p.write_text(text.replace(old, new, 1), encoding="utf-8")
            code, out, err = goal_check(p, "--json")
        return code, json.loads(out)["problems"]

    def test_made_up_competency(self):
        code, problems = self.broken("| Technical direction | The inventory", "| Vision | The inventory")
        self.assertEqual(code, 1)
        self.assertTrue(any("'Vision' is not a career.lead-ladder dimension" in p for p in problems), problems)

    def test_milestone_outside_the_goal(self):
        code, problems = self.broken("| 2027-05-31 | Roadmap v2", "| 2027-07-31 | Roadmap v2")
        self.assertEqual(code, 1)
        self.assertTrue(any("outside the goal" in p for p in problems), problems)

    def test_milestones_out_of_order(self):
        code, problems = self.broken("| 2026-10-15 |", "| 2026-12-15 |")
        self.assertEqual(code, 1)
        self.assertTrue(any("before the one above it" in p for p in problems), problems)

    def test_missing_done_signal(self):
        code, problems = self.broken("| v2 is presented at the leads standup without Marc prompting it |", "|  |")
        self.assertEqual(code, 1)
        self.assertTrue(any("no done signal" in p for p in problems), problems)


class TestFrameworkFromConfig(unittest.TestCase):
    def test_another_framework_changes_the_competencies(self):
        with tempfile.TemporaryDirectory() as t:
            fw = Path(t, "framework.md")
            fw.write_text("# Career framework\n\n## Dimensions\n\n### Craft\n### Leadership\n", encoding="utf-8")
            cfg = write_config(t, {"career.lead-ladder": f"{{ kind = \"file\", path = '{fw.as_posix()}' }}"})
            code, out, err = goal_check(SAMPLE, "--config", cfg, "--json")
        self.assertEqual(code, 1)
        problems = json.loads(out)["problems"]
        self.assertTrue(any("(Craft, Leadership)" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
