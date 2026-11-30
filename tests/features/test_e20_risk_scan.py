"""E20, risk-scan: company-style risk sources and a leads version with no names.

Done when (plans/todo-list-features.md): the leads version passes the leak check.
The sample leads run is tests/baseline/risk-scan-leads.md.
"""

import json
import unittest

from g5_support import BASELINE, EXAMPLE, claims, data_keys, drift, share, skill_text
from helm_test_support import load_script, run_script

rs = load_script("risk-signals")
lc = load_script("leak-check")
cfgmod = load_script("check-config")
REPORT = BASELINE / "risk-scan-leads.md"


class TestRiskSignals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = rs.run(str(EXAMPLE))
        cls.names = lc.ls.load("people.names", str(EXAMPLE))

    def test_escalation_hot_spots(self):
        f = self.result["facts"]
        self.assertEqual(f["risk.escalations.total"], 13)
        self.assertEqual((f["risk.escalations.top-team"], f["risk.escalations.top-team-count"]), ("ledger", 5))
        self.assertEqual(f["risk.escalations.top-product"], "mobile-app")

    def test_bus_factor(self):
        self.assertEqual(self.result["facts"]["risk.bus-factor-1-ids"],
                         "payment-intents-api, ci-cd-pipeline, data-warehouse-and-pipelines")

    def test_output_carries_no_names(self):
        for args in ((), ("--json",)):
            code, out, err = run_script("risk-signals", *args, "--config", EXAMPLE)
            self.assertEqual(code, 0, err)
            self.assertEqual(lc.find_leaks(out, self.names), [], args)
        self.assertNotIn("customer", json.dumps(self.result))


class TestLeadsVersion(unittest.TestCase):
    def test_passes_the_leak_check_and_share_step(self):
        code, out, err = run_script("leak-check", REPORT, "--config", EXAMPLE)
        self.assertEqual(code, 0, out + err)
        code, out, err = share(REPORT, "leads")
        self.assertEqual(code, 0, out + err)

    def test_claims_and_drift_pass(self):
        for run in (claims, drift):
            code, out, err = run(REPORT)
            self.assertEqual(code, 0, out + err)

    def test_reads_no_private_source(self):
        meta = cfgmod.load_source_meta()
        parsed = load_script("report_parts").read_report(REPORT)
        self.assertTrue(parsed["sources"])
        self.assertEqual([k for k in parsed["sources"] if meta[k]["tier"] == "private"], [])

    def test_skill_describes_the_leads_version(self):
        text = skill_text("risk-scan")
        self.assertIn("### Leads version (`--share leads`)", text)
        for private in ("`career.lead-levels`", "`career.retention-signals`", "`hiring.pipeline`"):
            self.assertIn(private, text.split("### Leads version")[1].split("## Data it reads")[0])
        keys = data_keys("risk-scan")
        for key in ("`incidents.escalations`", "`release.checklists`", "`work.tickets`"):
            self.assertIn(key, keys)

    def test_a_named_version_would_fail(self):
        text = REPORT.read_text(encoding="utf-8").replace("owner Platform lead", "owner Tomás Guerrero")
        self.assertTrue(lc.find_leaks(text, lc.ls.load("people.names", str(EXAMPLE))))


if __name__ == "__main__":
    unittest.main()
