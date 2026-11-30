"""E10 quality-review: Sonar baseline per repo and mutation testing per team (plan E10).

Done when: Sonar baseline numbers match the Sonar CLI's output on a fixture. In this
repo the `quality.sonar` fixture stands in for that output, so every per-repo number
scripts/sonar-baseline.py prints must equal the fixture's own value, read here
independently; mutation status per team must match the fixture and the latest
mutation_score_pct in quality.quality-signals.
"""

import json
import unittest

from helm_test_support import REPO, load_script, run_script

sb = load_script("sonar-baseline")
kit = load_script("script_kit")
EXAMPLE = REPO / "helm.config.example.toml"
SONAR = json.loads((REPO / "mock-data" / "quality" / "sonar.json").read_text(encoding="utf-8-sig"))
SIGNALS = json.loads((REPO / "mock-data" / "quality" / "quality-signals.json").read_text(encoding="utf-8-sig"))
BASELINE = REPO / "tests" / "baseline" / "quality-review-baseline.md"
SKILL = (REPO / ".claude" / "skills" / "quality-review" / "SKILL.md").read_text(encoding="utf-8")


class TestBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = sb.baseline(kit.config(str(EXAMPLE)))
        cls.facts = sb.facts(cls.b)

    def test_per_repo_numbers_match_the_source(self):
        self.assertEqual(self.b["projects"], len(SONAR["projects"]))
        for p in SONAR["projects"]:
            k = f"sonar.{p['repo']}"
            sev = p["issues_by_severity"]
            self.assertEqual(self.facts[f"{k}.coverage"], p["coverage"])
            self.assertEqual(self.facts[f"{k}.new-coverage"], p["new_coverage"])
            self.assertEqual(self.facts[f"{k}.blocker-critical"], sev["blocker"] + sev["critical"])

    def test_gate_bars(self):
        f = self.facts
        self.assertEqual(f["sonar.payments-api.new-code"], "below")
        self.assertEqual(f["sonar.web-checkout.new-code"], "meets")  # 70 against a bar of 70
        self.assertEqual(f["sonar.growth-web.new-code"], "no real bar")  # new_coverage lt 0 can't fail
        self.assertEqual(f["sonar.no-real-bar"], ["growth-web"])
        self.assertEqual((f["sonar.new-code-meets"], f["sonar.new-code-below"]), (4, 4))

    def test_mutation_status_per_team(self):
        f = self.facts
        self.assertEqual(f["mutation.ledger.status"], "2 of 3")
        self.assertEqual(f["mutation.platform.status"], "1 of 2")
        self.assertEqual(f["mutation.growth.status"], "not measured")
        self.assertEqual(f["mutation.mobile.status"], "not measured")

    def test_mutation_scores_match_quality_signals(self):
        for team, t in self.b["teams"].items():
            latest = SIGNALS["squads"][team][-1]["mutation_score_pct"]
            if t["mean_score"] is None:
                self.assertIsNone(latest, team)
            else:
                self.assertEqual(t["mean_score"], latest, team)

    def test_fact_cli(self):
        code, out, err = run_script("sonar-baseline", "--config", EXAMPLE, "--fact", "sonar.coverage-mean")
        self.assertEqual((code, out.strip()), (0, "68.8"), err)


class TestSkill(unittest.TestCase):
    def test_skill_reads_sonar_and_has_baseline_mode(self):
        data = SKILL.split("## Data it reads", 1)[1].split("## ", 1)[0]
        self.assertIn("`quality.sonar`", data)
        self.assertIn("### `baseline` mode", SKILL)
        self.assertIn("python scripts/sonar-baseline.py", SKILL)

    def test_sample_report(self):
        text = BASELINE.read_text(encoding="utf-8")
        self.assertIn("Tier: shareable", text)
        code, out, err = run_script("claims-check", BASELINE, "--config", EXAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("UNCHECKED", out)
        code, out, err = run_script("drift-check", BASELINE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("share-check", BASELINE, "--share", "leads", "--config", EXAMPLE)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
