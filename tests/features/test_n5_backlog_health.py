"""N5 backlog-health: counts per rule recomputed by script; the planted duplicate pair is found.

Done when (plans/riva-todo-features.md): counts per rule recomputed by script; a planted
duplicate pair is found. Also: proposes only, and the sample report's figures pass
claims-check and carry no names.
"""

import json
import re
import tempfile
import unittest

from helm_test_support import REPO, run_script, write_config

BASELINE = REPO / "tests" / "baseline" / "backlog-health-all.md"
SKILL = REPO / ".claude" / "skills" / "backlog-health" / "SKILL.md"


def facts(*extra):
    code, out, err = run_script("backlog-health", "--json", *extra)
    assert code == 0, out + err
    return json.loads(out)


class TestRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = facts()
        cls.f = cls.res["facts"]

    def test_planted_duplicate_pair_is_found_and_no_other(self):
        self.assertEqual(self.f["backlog.duplicate-pairs"], 1)
        self.assertEqual(self.f["backlog.duplicate-keys"], "GRW-315/GRW-316")
        merge = self.res["proposals"]["merge"]
        self.assertEqual(merge[0]["merge"], "GRW-315")  # no acceptance criteria
        self.assertEqual(merge[0]["into"], "GRW-316")

    def test_counts_match_the_planted_items(self):
        f = self.f
        self.assertEqual(f["backlog.stale-keys"], "LED-130, PLT-208, PLT-216, GRW-317, GRW-318, MOB-420")
        self.assertEqual(f["backlog.planned-no-activity-keys"], "LED-131, PLT-217, GRW-319")
        self.assertEqual(f["backlog.missing-ac"], 8)
        self.assertEqual(f["backlog.owner-off-team-keys"], "LED-125")

    def test_every_backlog_ticket_is_in_exactly_one_bucket(self):
        f = self.f
        total = f["backlog.bankruptcy.auto-close"] + f["backlog.bankruptcy.revalidate"] + f["backlog.bankruptcy.keep"]
        self.assertEqual(total, f["backlog.todo"])
        keys = [k for b in self.res["bankruptcy"] for k in b["keys"]]
        self.assertEqual(len(keys), len(set(keys)))

    def test_protected_work_is_never_auto_closed(self):
        tickets = json.loads((REPO / "mock-data/work/tickets.json").read_text(encoding="utf-8-sig"))["tickets"]
        by = {t["key"]: t for t in tickets}
        for key in self.res["proposals"]["close"]:
            t = by[key]
            self.assertIn(t["priority"], ("Low", "Lowest", "Medium"), key)
            self.assertFalse(set(t["labels"]) & {"escalation", "security", "pir-action"}, key)
        # PLT-208 is stale but a notice of intent links it, so it is revalidated, not closed
        self.assertIn("PLT-208", self.res["proposals"]["revalidate"])
        self.assertNotIn("PLT-208", self.res["proposals"]["close"])

    def test_without_decisions_the_link_protection_is_gone(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"decisions": '{ kind = "none" }'})
            res = facts("--config", cfg)
        self.assertIn("PLT-208", res["proposals"]["close"])

    def test_no_tickets_source_says_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"work.tickets": '{ kind = "none" }'})
            code, out, err = run_script("backlog-health", "--config", cfg, "--fact", "backlog.open")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.strip(), "no data for work.tickets")

    def test_ranked_backlog_shows_inputs_and_drops_closes_and_merges(self):
        ranked = self.res["ranked"]
        keys = {r["key"] for r in ranked}
        self.assertFalse(keys & set(self.res["proposals"]["close"]))
        self.assertNotIn("GRW-315", keys)
        for r in ranked:
            self.assertAlmostEqual(r["score"], round((r["value"] + r["boost"]) / r["size"], 2))
        self.assertEqual([r["rank"] for r in ranked], list(range(1, len(ranked) + 1)))

    def test_team_filter(self):
        res = facts("--team", "growth")
        self.assertTrue(all(r["team"] == "growth" for r in res["ranked"]))
        self.assertEqual(res["facts"]["backlog.duplicate-pairs"], 1)


class TestSampleReport(unittest.TestCase):
    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unchecked", out)

    def test_every_rule_count_is_a_checked_fact(self):
        text = BASELINE.read_text(encoding="utf-8")
        for fact in ("backlog.stale", "backlog.duplicate-pairs", "backlog.no-owner", "backlog.owner-off-team",
                     "backlog.missing-ac", "backlog.planned-no-activity", "backlog.bankruptcy.auto-close",
                     "backlog.bankruptcy.revalidate", "backlog.bankruptcy.keep"):
            self.assertRegex(text, rf"\| {re.escape(fact)} \|.*--fact {re.escape(fact)}`")

    def test_no_names_and_safe_for_product(self):
        code, out, err = run_script("leak-check", BASELINE)
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("share-check", BASELINE, "--share", "leads")
        self.assertEqual(code, 0, out + err)

    def test_proposes_only(self):
        self.assertIn("Nothing here has been done", BASELINE.read_text(encoding="utf-8"))
        self.assertIn("closes nothing", SKILL.read_text(encoding="utf-8"))

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", BASELINE, "--dir", BASELINE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
