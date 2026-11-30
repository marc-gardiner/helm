"""Roadmap item 7: vendor-renewals portfolio — the whole tool estate from scripts/vendor-portfolio.py.

Done when: cost per engineer per category, overlapping tools and utilisation come from
a script with --json and --fact; the Datawatch passthrough is counted once; a key with
no data reads "no data for <key>"; the sample report passes claims-check and drift-check.
"""

import json
import tempfile
import unittest

from helm_test_support import REPO, run_script, write_config

SAMPLE = REPO / "tests" / "baseline" / "vendor-renewals-portfolio.md"
SKILL = (REPO / ".claude" / "skills" / "vendor-renewals" / "SKILL.md").read_text(encoding="utf-8")


def result(*extra):
    code, out, err = run_script("vendor-portfolio", "--json", *extra)
    assert code == 0, out + err
    return json.loads(out)


def facts_with(sources):
    with tempfile.TemporaryDirectory() as t:
        return result("--config", write_config(t, sources))["facts"]


class TestScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = result()
        cls.f = cls.res["facts"]

    def test_totals_and_per_engineer(self):
        vendors = json.loads((REPO / "mock-data" / "vendors" / "vendors.json").read_text(encoding="utf-8"))["vendors"]
        want = sum(v["annual_cost_usd"] * v.get("engineering_share_pct", 100) // 100
                   for v in vendors if v["category"] != "cloud-infrastructure")
        self.assertEqual(self.f["portfolio.annual-cost"], want)
        self.assertEqual(self.f["portfolio.headcount"], 27)
        self.assertEqual(self.f["portfolio.cost-per-engineer"], round(want / 27))
        self.assertEqual(self.f["portfolio.observability.per-engineer"], round(180000 / 27))
        self.assertEqual(self.f["portfolio.design-tooling.annual"], 9000)  # engineering's half
        self.assertEqual(self.f["portfolio.excluded"], "CloudBase")

    def test_datawatch_counted_once(self):
        # The cloud bill's passthrough line is the same money: the total holds whether or not the bill is read.
        self.assertEqual(self.f["portfolio.passthrough"], "datawatch")
        self.assertEqual(self.f["portfolio.datawatch.passthrough-monthly"], 15000)
        self.assertEqual(self.f["portfolio.datawatch.passthrough-named-back"], "yes")
        no_spend = facts_with({"finops.cloud-spend": '{ kind = "none" }'})
        self.assertEqual(no_spend["portfolio.annual-cost"], self.f["portfolio.annual-cost"])
        self.assertEqual(no_spend["portfolio.datawatch.passthrough-monthly"], "no data for finops.cloud-spend")

    def test_right_size_from_the_pricing(self):
        self.assertEqual(self.f["portfolio.datawatch.right-size-saving"], 180000 - (65000 + 460 * 120))
        self.assertEqual(self.f["portfolio.annual-cost-after-right-size"],
                         self.f["portfolio.annual-cost"] - self.f["portfolio.right-size-saving"])

    def test_overlap_and_utilisation(self):
        self.assertEqual(self.f["portfolio.overlaps"], "ai:review")
        self.assertEqual(self.f["portfolio.ai-review.tools"], "CodeMate, ReviewLens")
        self.assertEqual(self.f["portfolio.under-used"], "Datawatch, ReviewLens")
        self.assertEqual(self.f["portfolio.declining"], "Datawatch")
        self.assertEqual(self.f["portfolio.testforge.use-pct"], "no usage data")
        self.assertEqual(self.f["portfolio.gitflow-ci.use-pct"], "not seat-based")

    def test_ai_tools_have_no_cost_and_stay_out_of_totals(self):
        self.assertEqual(self.f["portfolio.cost-unknown"], "CodeMate, ReviewLens, TestForge, SpecDraft")
        self.assertEqual(self.f["portfolio.ai-review.annual"], "cost unknown")
        no_ai = facts_with({"tools.ai-adoption": '{ kind = "none" }'})
        self.assertEqual(no_ai["portfolio.ai-tools"], "no data for tools.ai-adoption")
        self.assertEqual(no_ai["portfolio.annual-cost"], self.f["portfolio.annual-cost"])

    def test_no_org_means_no_per_engineer_figure(self):
        f = facts_with({"org": '{ kind = "none" }'})
        self.assertEqual(f["portfolio.cost-per-engineer"], "no data for org")
        self.assertEqual(f["portfolio.observability.per-engineer"], "no data for org")

    def test_no_vendors_means_no_data_everywhere(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"vendors.vendors": '{ kind = "none" }'})
            code, out, err = run_script("vendor-portfolio", "--config", cfg, "--fact", "portfolio.annual-cost")
        self.assertEqual((code, out.strip()), (0, "no data for vendors.vendors"), err)


class TestSkillAndSample(unittest.TestCase):
    def test_skill_has_portfolio_mode(self):
        self.assertIn("portfolio", SKILL.split("\n")[2])  # argument-hint
        self.assertIn("## Mode: portfolio — definition of done", SKILL)
        self.assertIn("python scripts/vendor-portfolio.py", SKILL)
        self.assertIn("- `org` —", SKILL)
        self.assertTrue((REPO / "templates" / "vendor-renewals-portfolio.md").is_file())

    def test_sample_counts_datawatch_once(self):
        text = SAMPLE.read_text(encoding="utf-8")
        self.assertIn("## Counted once", text)
        self.assertIn("Tier: internal", text)
        self.assertNotIn("career.engineers", text)

    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", SAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("OK         portfolio.cost-per-engineer = 16556", out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", SAMPLE, "--dir", SAMPLE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
