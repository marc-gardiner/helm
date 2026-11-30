"""Roadmap item 4, support-triage impact: the customer-impact loop (scripts/release-impact.py).

Done when: releases (from `release.checklists` and released PRs in `code.pull-requests`)
are lined up against weekly support tickets and CSAT per product (`support.trends`),
every figure comes from the script with a fact id, and every pairing is labelled
correlation, not cause, with what would confirm it. The test is fixed before the data.
Planted (mock-data/README.md): 11 shipped releases, 13 pairings, 4 worse
(mobile-4.2.0 / mobile-app the sharp one), none better; auth-v2-cutover and
checkout-2026.09.22 not shipped.
"""

import json
import tempfile
import unittest

from helm_test_support import REPO, load_script, run_script, write_config

BASELINE = REPO / "tests" / "baseline" / "support-triage-impact.md"
SKILL = REPO / ".claude" / "skills" / "support-triage" / "SKILL.md"
ri = load_script("release-impact")


def result(*extra):
    code, out, err = run_script("release-impact", "--json", *extra)
    assert code == 0, out + err
    return json.loads(out)


class TestTheTest(unittest.TestCase):
    def test_skill_and_script_state_the_same_test(self):
        skill = SKILL.read_text(encoding="utf-8")
        self.assertIn(f"up to {ri.BEFORE_WEEKS} weeks before the release week", skill)
        self.assertIn(f"up to {ri.AFTER_WEEKS - 1} weeks after", skill)
        self.assertIn(f"tickets per week up {ri.TICKETS_MOVE_PCT}%+, or CSAT down {ri.CSAT_MOVE_POINTS}+ points", skill)
        self.assertIn(f"{ri.RISING_PCT}%+ first to last", skill)
        self.assertRegex(skill, r"fixed\s+\*\*before\*\*\s+the data is read")
        self.assertIn("correlation, not cause", skill)


class TestPlantedResult(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = result()
        cls.f = cls.res["facts"]
        cls.pairs = {(p["version"], p["product"]): p for p in cls.res["pairings"]}

    def test_counts(self):
        self.assertEqual((self.f["impact.events"], self.f["impact.pairings"], self.f["impact.worse"],
                          self.f["impact.better"]), (11, 13, 4, 0))
        self.assertEqual(self.f["impact.not-shipped"], "auth-v2-cutover, checkout-2026.09.22")
        self.assertEqual(self.f["impact.worse-pairings"],
                         "growth-2026.08.1 / dashboard, ledger-2026.08.2 / payments, growth-2026.08.3 / dashboard, "
                         "mobile-4.2.0 / mobile-app")

    def test_events_come_from_checklists_and_released_prs(self):
        ids = self.f["impact.event-ids"].split(", ")
        self.assertIn("mobile-4.2.0", ids)          # in release.checklists
        self.assertIn("ledger-2026.08.1", ids)      # only named by released PRs
        self.assertNotIn("auth-v2-cutover", ids)    # dated after today

    def test_the_crash_release(self):
        p = self.pairs[("mobile-4.2.0", "mobile-app")]
        self.assertEqual((p["tickets_before"], p["tickets_after"], p["csat_change"]), (4.0, 131.0, -28.3))
        self.assertEqual(p["caveats"], ["short after-window", "reverted later: mobile-app#314"])
        self.assertEqual((p["escalations_before"], p["escalations_after"]), (1, 1))

    def test_a_rising_trend_is_a_caveat_not_hidden(self):
        p = self.pairs[("ledger-2026.08.2", "payments")]
        self.assertEqual(p["signal"], "worse")
        self.assertIn("already rising", p["caveats"])
        self.assertIn("overlaps ledger-2026.08.1", p["caveats"])

    def test_products_follow_the_prs_repos(self):
        # ledger-2026.08.1 shipped payments-api and web-checkout PRs: both products, nothing else
        self.assertEqual(sorted(k[1] for k in self.pairs if k[0] == "ledger-2026.08.1"), ["checkout", "payments"])

    def test_every_pairing_is_labelled_and_says_what_would_confirm_it(self):
        for p in self.res["pairings"]:
            self.assertEqual(p["label"], "correlation, not cause")
            self.assertTrue(p["confirm"])

    def test_thresholds_on_a_toy_series(self):
        weekly = [{"product": "x", "week": w, "tickets": n, "csat_pct": 80, "csat_responses": 10}
                  for w, n in (("2026-08-03", 10), ("2026-08-10", 10), ("2026-08-17", 10), ("2026-08-24", 12))]
        event = {"version": "v", "date": "2026-08-25", "teams": [], "repos": ["r"], "prs": [], "products": ["x"]}
        from datetime import date
        p = ri.pairing(event, {"id": "x", "repos": ["r"], "escalation_products": []}, weekly, [], [event],
                       date(2026, 8, 24))
        self.assertEqual((p["tickets_change_pct"], p["signal"]), (20, "no clear move"))  # 20% is under 25%
        weekly[-1]["tickets"] = 13
        p = ri.pairing(event, {"id": "x", "repos": ["r"], "escalation_products": []}, weekly, [], [event],
                       date(2026, 8, 24))
        self.assertEqual((p["tickets_change_pct"], p["signal"]), (30, "worse"))
        weekly = weekly[2:]  # one week before: not enough to call
        p = ri.pairing(event, {"id": "x", "repos": ["r"], "escalation_products": []}, weekly, [], [event],
                       date(2026, 8, 24))
        self.assertEqual(p["signal"], "not enough data")


class TestNoData(unittest.TestCase):
    def test_no_trends_means_no_data_not_zero(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"support.trends": '{ kind = "none" }'})
            for fid in ("impact.worse", "impact.mobile-4.2.0.mobile-app.signal"):
                code, out, err = run_script("release-impact", "--config", cfg, "--fact", fid)
                self.assertEqual((code, out.strip()), (0, "no data for support.trends"), err)

    def test_no_pull_requests_falls_back_to_checklists_and_teams(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"code.pull-requests": '{ kind = "none" }'})
            res = result("--config", cfg)
        self.assertEqual(res["no_data"], ["code.pull-requests"])
        self.assertEqual(res["facts"]["impact.events"], 3)  # the three shipped checklist releases
        products = {e["version"]: e["products"] for e in res["events"]}
        self.assertEqual(products["ledger-2026.08.2"], ["payments", "checkout"])  # by team

    def test_no_escalations_reads_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"incidents.escalations": '{ kind = "none" }'})
            code, out, _ = run_script("release-impact", "--config", cfg, "--fact",
                                      "impact.mobile-4.2.0.mobile-app.escalations-after")
        self.assertEqual(out.strip(), "no data for incidents.escalations")


class TestSampleReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BASELINE.read_text(encoding="utf-8")

    def test_test_comes_before_the_result_and_every_row_is_labelled(self):
        self.assertLess(self.text.index("**Test (fixed before the data was read)**"),
                        self.text.index("| Release | Date | Product |"))
        table = self.text.split("| Release | Date | Product |", 1)[1].split("\n\n", 1)[0]
        rows = [l for l in table.splitlines() if l.startswith("| ") and not l.startswith("|---")]
        self.assertEqual(len(rows), 13)
        for row in rows:
            self.assertTrue(row.rstrip().endswith("| correlation, not cause |"), row)

    def test_each_worse_pairing_says_what_would_confirm_it(self):
        for name in ("mobile-4.2.0 / mobile-app", "ledger-2026.08.2 / payments", "growth-2026.08.1 / dashboard",
                     "growth-2026.08.3 / dashboard"):
            section = self.text.split(f"### {name} — worse", 1)[1].split("###", 1)[0]
            self.assertIn("**What would confirm it:**", section, name)
            self.assertIn("**What else could explain it:**", section, name)

    def test_claims_and_drift_pass(self):
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("drift-check", BASELINE, "--dir", BASELINE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
