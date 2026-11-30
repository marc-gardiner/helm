"""E9 org-design: a proposed move shows its autonomy and capacity effect, numbers from a script.

scripts/org-move.py reads ownership from the world-model snapshot (or rebuilds it),
then counts per team, before and after the move: teams waited on, services consumed
from other teams, consumer pairs served, high-friction edges, cross-team co-change,
engineers, net sprints, headcount and cost. The worked example (plan E9, through-line
16) moves payment-intents-api from Ledger to Platform, with and without a person.
"""

import json
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script, write_config

om = load_script("org-move")
wm = load_script("world-model")
kit = load_script("script_kit")
EXAMPLE = REPO / "helm.config.example.toml"
BASELINE = REPO / "tests" / "baseline" / "org-design-move.md"
SKILL = (REPO / ".claude" / "skills" / "org-design" / "SKILL.md").read_text(encoding="utf-8")


def run(*args):
    """org-move.py on the example config with an empty output_dir (so it rebuilds the snapshot)."""
    with tempfile.TemporaryDirectory() as tmp:
        cfg = write_config(tmp, output_dir=(Path(tmp) / "out").as_posix())
        return run_script("org-move", "--config", cfg, *args)


class TestMove(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = kit.config(str(EXAMPLE))
        cls.a = om.analyse(cfg, "system:payment-intents-api", "platform")
        cls.b = om.analyse(cfg, "system:payment-intents-api", "platform", people=["devi-menon"])

    def test_autonomy_effect(self):
        before, after = self.a["before"], self.a["after"]
        self.assertEqual((before["growth"]["waits-on"], after["growth"]["waits-on"]), (["ledger", "platform"], ["platform"]))
        self.assertEqual((len(before["mobile"]["waits-on"]), len(after["mobile"]["waits-on"])), (3, 2))
        self.assertEqual((before["ledger"]["dependencies"], after["ledger"]["dependencies"]), (4, 5))
        self.assertEqual((before["ledger"]["high-friction-in"], after["ledger"]["high-friction-in"]), (2, 0))
        self.assertEqual((before["platform"]["high-friction-in"], after["platform"]["high-friction-in"]), (1, 3))

    def test_capacity_effect_without_people(self):
        before, after = self.a["before"], self.a["after"]
        self.assertEqual((before["platform"]["serves"], after["platform"]["serves"]), (6, 9))
        self.assertEqual(before["platform"]["net-sprints"], after["platform"]["net-sprints"])
        self.assertEqual(self.a["holders"]["primary_in_new_team"], [])
        self.assertEqual(self.a["holders"]["primary_left_behind"], ["priya-raman"])
        self.assertEqual((len(self.a["misplaced_before"]), len(self.a["misplaced_after"])), (3, 2))

    def test_capacity_effect_with_a_person(self):
        after = self.b["after"]
        self.assertEqual((after["ledger"]["engineers"], after["platform"]["engineers"]), (5, 6))
        self.assertEqual((after["ledger"]["net-sprints"], after["platform"]["net-sprints"]), (19.2, 18.8))
        self.assertEqual((after["ledger"]["cost"], after["platform"]["cost"]), (150000, 180000))
        dept = sum(s["cost"] for s in after.values())
        self.assertEqual(dept, sum(s["cost"] for s in self.b["before"].values()))
        self.assertEqual(self.b["holders"]["secondary_in_new_team"], ["devi-menon"])

    def test_fact_cli(self):
        code, out, err = run("--unit", "system:payment-intents-api", "--to", "platform",
                             "--fact", "growth.waits-on.after")
        self.assertEqual((code, out.strip()), (0, "1"), err)


class TestDisputedUnits(unittest.TestCase):
    def test_disputed_unit_needs_an_owner_first(self):
        code, out, err = run("--unit", "path:mobile-app/sdk/analytics/", "--to", "growth")
        self.assertEqual(code, 1)
        self.assertIn("no agreed owner", err)

    def test_co_change_pair_becomes_internal(self):
        code, out, err = run("--unit", "path:mobile-app/sdk/analytics/", "--to", "growth", "--from", "mobile", "--json")
        self.assertEqual(code, 0, err)
        r = json.loads(out)
        self.assertEqual((r["before"]["mobile"]["co-change-out"], r["after"]["mobile"]["co-change-out"]), (12, 0))
        self.assertEqual(r["moved_modules"], ["mobile-app/sdk/analytics/"])

    def test_answer_in_the_snapshot_settles_the_owner(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            cfg = write_config(tmp, output_dir=out.as_posix())
            run_script("world-model", "--config", cfg, "--write")
            path = out / "world-model-2026-09-01.json"
            snap = json.loads(path.read_text(encoding="utf-8"))
            u = next(x for x in snap["units"] if x["id"] == "path:mobile-app/sdk/analytics/")
            u["answer"] = {"owner_team": "mobile", "source": "leads agreed (test)", "date": "2026-09-01"}
            u["owner_team"] = "mobile"
            snap["conflicts"] = [c for c in snap["conflicts"] if c["unit"] != u["id"]]
            path.write_text(json.dumps(snap), encoding="utf-8")
            code, stdout, err = run_script("org-move", "--config", cfg, "--unit", "path:mobile-app/sdk/analytics/",
                                           "--to", "growth")
            self.assertEqual(code, 0, err)
            self.assertIn("world-model-2026-09-01.json", stdout)
            self.assertIn("mobile -> growth", stdout)


class TestSkillAndReport(unittest.TestCase):
    def test_skill_has_move_mode_and_script(self):
        self.assertIn("### `move <unit> <team>", SKILL)
        self.assertIn("python scripts/org-move.py", SKILL)
        data = SKILL.split("## Data it reads", 1)[1].split("## ", 1)[0]
        for key in ("`org.ownership-claims`", "`code.activity`"):
            self.assertIn(key, data)

    def test_sample_report_numbers_come_from_the_script(self):
        text = BASELINE.read_text(encoding="utf-8")
        for word in ("Autonomy", "Capacity"):
            self.assertIn(word, text)
        code, out, err = run_script("claims-check", BASELINE, "--config", EXAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("UNCHECKED", out)
        self.assertIn("ok", out)
        code, out, err = run_script("drift-check", BASELINE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
