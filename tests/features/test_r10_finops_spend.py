"""UI spec task 0.2: the finops spend figures come from scripts/finops-spend.py.

Done when: monthly actual vs budget, variance, spend by squad and service, run-rate,
waste and commitments come from a script with --json and --fact; the Datawatch
passthrough is counted once; the Savings Plan saving is measured against August's
run-rate; a key with no data reads "no data for <key>", never 0; finops-review uses the
script; and its sample report passes claims-check and drift-check.
"""

import json
import tempfile
import unittest

from helm_test_support import REPO, run_script, write_config

EXAMPLE = REPO / "helm.config.example.toml"
SAMPLE = REPO / "tests" / "baseline" / "finops-review.md"
SKILL = (REPO / ".claude" / "skills" / "finops-review" / "SKILL.md").read_text(encoding="utf-8")
SPEND = json.loads((REPO / "mock-data" / "finops" / "cloud-spend.json").read_text(encoding="utf-8"))
VENDORS = json.loads((REPO / "mock-data" / "vendors" / "vendors.json").read_text(encoding="utf-8"))["vendors"]


def result(*extra):
    code, out, err = run_script("finops-spend", "--json", *extra)
    assert code == 0, out + err
    return json.loads(out)


def facts_with(sources):
    with tempfile.TemporaryDirectory() as t:
        return result("--config", write_config(t, sources))["facts"]


def fact(fid, config=EXAMPLE):
    code, out, err = run_script("finops-spend", "--config", config, "--fact", fid)
    assert code == 0, out + err
    return out.strip()


class TestScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = result("--config", EXAMPLE)
        cls.f = cls.res["facts"]

    def test_latest_month_variance(self):
        aug = SPEND["months"][-1]
        self.assertEqual(self.f["finops.month"], "2026-08")
        self.assertEqual(self.f["finops.actual"], aug["actual_usd"])
        self.assertEqual(self.f["finops.variance"], aug["actual_usd"] - aug["budget_usd"])
        self.assertEqual(self.f["finops.variance-pct"], 18.1)  # 38,000 / 210,000, not the fixture's rounded 18
        self.assertEqual(self.f["finops.mom-change"], 13000)
        self.assertEqual(self.f["finops.change-since-first"], 36000)

    def test_ytd_and_run_rate(self):
        self.assertEqual((self.f["finops.ytd.variance"], self.f["finops.ytd.variance-pct"]), (32000, 1.9))
        self.assertEqual(self.f["finops.ytd.earlier-months"], "2026-01 to 2026-04")
        self.assertEqual(self.f["finops.ytd.earlier-variance"], -43000)
        self.assertEqual(self.f["finops.run-rate.annual"], 248000 * 12)
        self.assertEqual(self.f["finops.fy.projection"], 1712000 + 4 * 248000)
        self.assertEqual(self.f["finops.fy.projection-variance-pct"], 7.3)
        # the Savings Plan lapses after September: Oct-Dec at the lapse cost
        self.assertEqual(self.f["finops.fy.lapse-cost"], round(3 * 66000 * 0.275 / 0.725))

    def test_by_squad_and_service_reconcile(self):
        squads = [k for k in self.f if k.startswith("finops.squad.") and k.endswith(".change")]
        services = [k for k in self.f if k.startswith("finops.service.") and k.endswith(".change")]
        self.assertEqual(sum(self.f[k] for k in squads), 36000)
        self.assertEqual(sum(self.f[k] for k in services), 36000)
        self.assertEqual(self.f["finops.squad.growth.change"], 20000)
        self.assertEqual(self.f["finops.service.compute.change"], 20000)
        self.assertEqual(self.f["finops.service.managed-db.actual"], 45000)

    def test_unit_economics_from_raw_numbers(self):
        self.assertEqual(self.f["finops.unit.cost-per-transaction"], 0.04)
        self.assertEqual(self.f["finops.unit.cost-per-transaction-change-pct"], -9.4)
        self.assertEqual(self.f["finops.unit.transactions-change-pct"], 29.2)

    def test_waste_and_ranking(self):
        self.assertEqual(self.f["finops.waste.total"], 32000)
        self.assertEqual(self.f["finops.waste.recoverable"], 22800)
        self.assertEqual(self.f["finops.waste.growth-nonprod-247.recoverable"], 12000)
        self.assertEqual(self.f["finops.waste.datapipe-double-write.recoverable"], 4000)  # the whole line
        self.assertEqual(self.f["finops.optimization.ranked"].split(", "), [
            "growth-nonprod-247", "platform-ci-runners-oversized", "ledger-orphaned-resources",
            "search-cluster-ondemand", "datapipe-double-write", "mobile-build-cache-overprovisioned"])
        self.assertEqual(self.f["finops.optimization.recoverable"], 25300)

    def test_savings_plan_saving_against_todays_bill(self):
        # Only the extra 18 points of coverage save against August's run-rate: 18% x $128k x 27.5%.
        self.assertEqual(self.f["finops.commitment.compute-sp-1yr.saving-vs-run-rate"], 6336)
        self.assertEqual(self.f["finops.commitment.compute-sp-1yr.saving-vs-run-rate-annual"], 76032)
        self.assertEqual(self.f["finops.commitment.compute-sp-1yr.lapse-cost"], 25034)
        self.assertEqual(self.f["finops.commitment.compute-sp-1yr.saving-vs-on-demand"], 31370)
        self.assertEqual(self.f["finops.commitment.search-cluster-ondemand.saving-vs-run-rate"], 2500)
        self.assertEqual(fact("finops.commitment.compute-sp-1yr.saving-vs-run-rate"), "6336")

    def test_path_to_budget(self):
        self.assertEqual((self.f["finops.gap.after-waste"], self.f["finops.gap.after-waste-pct"]), (15200, 7.2))
        self.assertEqual(self.f["finops.gap.after-compute-sp-1yr"], 8864)
        self.assertEqual((self.f["finops.gap.after-search-cluster-ondemand"],
                          self.f["finops.gap.after-search-cluster-ondemand-pct"]), (6364, 3.0))
        self.assertEqual((self.f["finops.gap.after-datawatch-right-size"],
                          self.f["finops.gap.after-datawatch-right-size-pct"]), (1381, 0.7))

    def test_datawatch_counted_once(self):
        self.assertEqual(self.f["finops.passthrough"], "datawatch")
        self.assertEqual(self.f["finops.passthrough.datawatch.line-monthly"], 15000)
        self.assertEqual(self.f["finops.passthrough.datawatch.named-back"], "yes")
        want = sum(v["annual_cost_usd"] * v.get("engineering_share_pct", 100) // 100 for v in VENDORS
                   if not v.get("billed_via") and v["category"] != "cloud-infrastructure")
        self.assertEqual(self.f["finops.vendors.annual"], want)
        self.assertEqual(self.f["finops.vendors.excluded"], "CloudBase")
        # cloud (with the Datawatch line inside it) + the other vendors: Datawatch's $15k appears once
        self.assertEqual(self.f["finops.total.cloud-and-vendors-monthly"], 248000 + want / 12)
        self.assertEqual(self.f["finops.total.monthly"], 670000 + 248000 + want / 12)
        # with no cloud bill to read, the vendor side still leaves Datawatch out
        no_spend = facts_with({"finops.cloud-spend": '{ kind = "none" }'})
        self.assertEqual(no_spend["finops.vendors.annual"], want)

    def test_fact_flag(self):
        self.assertEqual(fact("finops.variance"), "38000")
        self.assertEqual(fact("finops.ytd.period"), "2026-01 to 2026-08")
        self.assertEqual(fact("finops.gap.after-waste-pct"), "7.2")
        code, out, err = run_script("finops-spend", "--config", EXAMPLE, "--fact", "finops.no-such-fact")
        self.assertEqual(code, 1)
        self.assertIn("unknown fact", err)


class TestNoData(unittest.TestCase):
    def test_no_cloud_spend(self):
        f = facts_with({"finops.cloud-spend": '{ kind = "none" }'})
        for k in ("finops.actual", "finops.variance", "finops.ytd.variance", "finops.run-rate.monthly",
                  "finops.gap.after-waste", "finops.total.monthly"):
            self.assertEqual(f[k], "no data for finops.cloud-spend", k)
        self.assertEqual(f["finops.waste.recoverable"], 22800)  # other keys still answer

    def test_no_waste_is_not_zero(self):
        f = facts_with({"finops.waste": '{ kind = "none" }'})
        self.assertEqual(f["finops.waste.recoverable"], "no data for finops.waste")
        self.assertEqual(f["finops.waste.total"], "no data for finops.waste")
        self.assertEqual(f["finops.gap.after-waste"], "no data for finops.waste")
        self.assertEqual(f["finops.variance"], 38000)

    def test_no_commitments(self):
        f = facts_with({"finops.commitments": '{ kind = "none" }'})
        self.assertEqual(f["finops.commitments.saving-vs-run-rate"], "no data for finops.commitments")
        self.assertEqual(f["finops.fy.projection-with-lapse"], "no data for finops.commitments")

    def test_per_item_ids_with_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"finops.commitments": '{ kind = "none" }', "finops.cloud-spend": '{ kind = "none" }'})
            self.assertEqual(fact("finops.commitment.compute-sp-1yr.saving-vs-run-rate", cfg),
                             "no data for finops.commitments")
            self.assertEqual(fact("finops.squad.growth.change", cfg), "no data for finops.cloud-spend")

    def test_no_org_or_vendors(self):
        f = facts_with({"org": '{ kind = "none" }'})
        self.assertEqual(f["finops.total.monthly"], "no data for org")
        self.assertEqual(f["finops.total.cloud-and-vendors-monthly"], 270250)
        f = facts_with({"vendors.vendors": '{ kind = "none" }'})
        self.assertEqual(f["finops.vendors.annual"], "no data for vendors.vendors")
        self.assertEqual(f["finops.gap.after-search-cluster-ondemand"], 6364)
        self.assertNotIn("finops.gap.after-datawatch-right-size", f)


class TestSkillAndSample(unittest.TestCase):
    def test_skill_uses_the_script(self):
        self.assertIn("python scripts/finops-spend.py", SKILL)
        self.assertIn("python scripts/finops-spend.py --fact <id>", SKILL)

    def test_sample_has_the_header(self):
        text = SAMPLE.read_text(encoding="utf-8")
        self.assertIn("Config: example · As of: 2026-09-01 · Tier: internal", text)
        self.assertIn("## Summary", text)
        self.assertIn("python scripts/finops-spend.py --fact finops.commitment.compute-sp-1yr.saving-vs-run-rate",
                      text)

    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", SAMPLE, "--config", EXAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("UNCHECKED", out)
        self.assertIn("OK         finops.gap.after-search-cluster-ondemand = 6364", out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", SAMPLE, "--dir", SAMPLE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
