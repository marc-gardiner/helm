"""E17 finops-review: CI minutes as a spend line (plans/riva-todo-features.md, E17).

Done when: the waste estimate is recomputed by script from fixture run data. The
planted figures in mock-data/README.md ("ci.usage" rows: 106 waste minutes = 62
superseded + 44 duplicate, total 485 minutes / $11.04, Windows premium $0.80) must
come out of scripts/ci-usage.py, and the test recomputes them from the runs itself.
"""

import json
import re
import unittest

from helm_test_support import REPO, load_script, run_script

ci = load_script("ci-usage")
kit = load_script("script_kit")
EXAMPLE = REPO / "helm.config.example.toml"
USAGE = json.loads((REPO / "mock-data" / "ci" / "usage.json").read_text(encoding="utf-8-sig"))
README = (REPO / "mock-data" / "README.md").read_text(encoding="utf-8")
BASELINE = REPO / "tests" / "baseline" / "finops-review-ci.md"
SKILL = (REPO / ".claude" / "skills" / "finops-review" / "SKILL.md").read_text(encoding="utf-8")


def fact(fid):
    code, out, err = run_script("ci-usage", "--config", EXAMPLE, "--fact", fid)
    assert code == 0, err
    return out.strip()


class TestPlantedFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = ci.analyse(kit.config(str(EXAMPLE)))

    def test_readme_waste_figure_reproduced(self):
        row = next(l for l in README.splitlines() if l.startswith("| `ci.usage` | Waste minutes"))
        planted = int(re.search(r"\*\*(\d+)\*\*", row).group(1))
        self.assertEqual(self.a["waste_minutes"], planted)
        self.assertEqual(fact("ci.waste-minutes"), str(planted))

    def test_waste_recomputed_from_runs(self):
        runs = USAGE["runs"]
        sup = sum(r["minutes"] for r in runs if r["cancelled_superseded"])
        dup = sum(r["minutes"] for r in runs if r.get("duplicate_of"))
        self.assertEqual((sup, dup), (62, 44))
        self.assertEqual(self.a["superseded"]["minutes"], sup)
        self.assertEqual(self.a["duplicates"]["minutes"], dup)

    def test_totals_and_windows_premium(self):
        self.assertEqual(self.a["total_minutes"], 485)
        self.assertAlmostEqual(self.a["total_cost"], 11.04)
        self.assertAlmostEqual(self.a["windows"]["premium"], 0.80)
        self.assertEqual(fact("ci.windows-premium"), "0.8")

    def test_breakdowns(self):
        self.assertEqual(self.a["by_os"]["windows"]["minutes"], 100)
        self.assertEqual(self.a["by_os"]["macos"]["minutes"], 75)
        self.assertEqual(self.a["by_repo"]["payments-api"]["minutes"], 154)
        self.assertEqual(sum(v["minutes"] for v in self.a["by_workflow"].values()), 485)

    def test_every_pattern_has_an_estimate_or_says_why_not(self):
        got = {p["pattern"]: p for p in self.a["patterns"]}
        self.assertEqual(set(got), {"no-cancel-in-progress", "full-history-checkout", "windows-runner",
                                    "duplicate-checks"})
        self.assertEqual(got["no-cancel-in-progress"]["minutes_saved"], 56)  # 4 runs x (15 - 1)
        self.assertEqual(got["duplicate-checks"]["minutes_saved"], 44)
        self.assertEqual(got["windows-runner"]["minutes_saved"], 0)
        self.assertIsNone(got["full-history-checkout"]["minutes_saved"])
        self.assertIn("not measurable", got["full-history-checkout"]["basis"])
        self.assertEqual(self.a["minutes_saved"], 100)
        # the 6 minutes that stay: 2 already-cancelled payments-api runs + 4 x 1 minute
        self.assertEqual(self.a["waste_left_after_fixes"], 6)


class TestSkill(unittest.TestCase):
    def test_skill_reads_the_keys_and_uses_the_script(self):
        data = SKILL.split("## Data it reads", 1)[1].split("## ", 1)[0]
        self.assertIn("`ci.usage`", data)
        self.assertIn("`repos.settings`", data)
        self.assertIn("python scripts/ci-usage.py", SKILL)

    def test_sample_report(self):
        text = BASELINE.read_text(encoding="utf-8")
        self.assertIn("106", text)
        code, out, err = run_script("claims-check", BASELINE, "--config", EXAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("UNCHECKED", out)
        code, out, err = run_script("drift-check", BASELINE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("leak-check", BASELINE)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
