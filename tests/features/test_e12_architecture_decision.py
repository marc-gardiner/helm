"""E12, architecture-decision: decision-log reconciliation and the principles gate.

Done when (plans/riva-todo-features.md): a planted notice with no activity for 90
days is flagged; a draft that breaks a fixture principle says so. Planted:
NOI-003 (PLT-208 last updated 2026-05-12, 112 days), DEC-004 breaks P3.
Item 3 (a pull-request source key): each PR link resolves through `code.pull-requests`
to exists / merged / released. Planted: auth-service#418 merged, not released;
web-checkout#233 released; ci-pipeline#77 open; payments-api#540 not found.
"""

import tempfile
import unittest
from datetime import date
from pathlib import Path

from g5_support import BASELINE, EXAMPLE, claims, data_keys, drift, fact, skill_text
from helm_test_support import load_script, run_script, write_config

ds = load_script("decision-status")
pg = load_script("principles-gate")
RECONCILE = BASELINE / "architecture-decision-reconcile.md"
DRAFT = BASELINE / "architecture-decision-draft.md"


class TestDecisionStatus(unittest.TestCase):
    def setUp(self):
        self.result = ds.run(str(EXAMPLE))
        self.rows = {r["id"]: r for r in self.result["records"]}

    def test_planted_notice_is_stale(self):
        noi = self.rows["NOI-003"]
        self.assertTrue(noi["stale"])
        self.assertEqual(noi["last_activity"], "2026-05-12")
        self.assertEqual(noi["idle_days"], 112)
        self.assertEqual(self.result["facts"]["decisions.stale-ids"], "NOI-003")

    def test_active_notice_is_not_stale(self):
        self.assertFalse(self.rows["NOI-002"]["stale"])
        self.assertEqual(self.rows["NOI-002"]["idle_days"], 8)

    def test_only_proposed_records_are_in_flight(self):
        self.assertEqual(self.result["facts"]["decisions.in-flight-ids"], "NOI-002, NOI-003")
        self.assertFalse(self.rows["DEC-004"]["stale"])  # decided, unlinked: not scored

    def test_principle_break_found(self):
        self.assertEqual(self.result["facts"]["decisions.breaks-principle-ids"], "DEC-004")
        self.assertEqual(self.rows["DEC-004"]["breaks"], ["P3"])

    def test_pr_links_resolve_to_a_state(self):
        self.assertEqual(self.rows["DEC-001"]["pr_links"], ["pr:auth-service#418", "pr:web-checkout#233"])
        self.assertEqual(self.rows["DEC-001"]["ticket_links"], ["PLT-205"])
        f = self.result["facts"]
        self.assertEqual(f["decisions.pr.auth-service#418"], "merged 2026-08-27, not released (auth-v2-cutover)")
        self.assertEqual(f["decisions.pr.web-checkout#233"], "released 2026-08-04")
        self.assertEqual(f["decisions.pr.ci-pipeline#77"], "open since 2026-05-04, not merged")
        self.assertEqual(f["decisions.pr.payments-api#540"], "not found in code.pull-requests")
        self.assertEqual((f["decisions.pr-links"], f["decisions.pr-released"], f["decisions.pr-merged-unreleased"],
                          f["decisions.pr-not-merged"], f["decisions.pr-not-found"]), (4, 1, 1, 1, 1))
        self.assertEqual(f["decisions.pr-not-found-ids"], "payments-api#540")

    def test_pr_activity_counts_as_activity(self):
        prs = {"r#1": {"repo": "r", "number": 1, "state": "open", "opened": "2026-08-20", "updated": "2026-08-30"}}
        rows = ds.reconcile([{"id": "N", "status": "proposed", "links": ["pr:r#1"]}], [], date(2026, 9, 1), prs=prs)
        self.assertEqual((rows[0]["last_activity"], rows[0]["idle_days"], rows[0]["stale"]), ("2026-08-30", 2, False))
        # A PR the source doesn't hold is no activity: the record is unlinked, so stale.
        rows = ds.reconcile([{"id": "N", "status": "proposed", "links": ["pr:r#2"]}], [], date(2026, 9, 1), prs=prs)
        self.assertTrue(rows[0]["stale"])
        self.assertEqual(rows[0]["prs"][0]["state"], "not found in code.pull-requests")

    def test_no_pull_request_source_says_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"code.pull-requests": '{ kind = "none" }'})
            for fid in ("decisions.pr-links", "decisions.pr.auth-service#418", "decisions.pr.no-such#1"):
                code, out, err = run_script("decision-status", "--config", cfg, "--fact", fid)
                self.assertEqual((code, out.strip()), (0, "no data for code.pull-requests"), err)
            # ticket facts still print, and the stale call does not change (NOI-003's PR is older)
            code, out, _ = run_script("decision-status", "--config", cfg, "--fact", "decisions.stale-ids")
            self.assertEqual(out.strip(), "NOI-003")

    def test_unlinked_notice_is_stale(self):
        rows = ds.reconcile([{"id": "NOI-9", "kind": "notice", "status": "proposed", "links": []}], [],
                            date(2026, 9, 1))
        self.assertTrue(rows[0]["stale"])

    def test_threshold_is_inclusive(self):
        tickets = [{"key": "X-1", "updated": "2026-06-03"}]
        rows = ds.reconcile([{"id": "N", "status": "proposed", "links": ["X-1"]}], tickets, date(2026, 9, 1))
        self.assertEqual(rows[0]["idle_days"], 90)
        self.assertTrue(rows[0]["stale"])

    def test_fact_cli(self):
        self.assertEqual(fact("decision-status", "--fact", "decisions.idle-days.NOI-003"), "112")


class TestPrinciplesGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.principles, cls.decisions = pg.load_inputs(str(EXAMPLE))
        cls.text = DRAFT.read_text(encoding="utf-8")

    def gate(self, text):
        return pg.gate(text, self.principles, self.decisions)

    def test_baseline_draft_passes_and_names_p3(self):
        r = self.gate(self.text)
        self.assertTrue(r["passed"], r["problems"])
        self.assertEqual(r["breaks"], ["P3"])
        code, out, _ = run_script("principles-gate", DRAFT, "--config", EXAMPLE)
        self.assertEqual(code, 0, out)

    def test_hiding_the_logged_break_fails(self):
        bad = self.text.replace("| P3 | breaks |", "| P3 | upholds |").replace(
            "- **Breaks:** P3 — needs", "- **Breaks:** none — needs")
        r = self.gate(bad)
        self.assertFalse(r["passed"])
        self.assertTrue(any("DEC-004 breaks P3" in p for p in r["problems"]), r["problems"])

    def test_breaks_line_must_match_table(self):
        bad = self.text.replace("- **Breaks:** P3 — needs", "- **Breaks:** none — needs")
        self.assertFalse(self.gate(bad)["passed"])

    def test_unanswered_initiative_test_fails(self):
        start = self.text.index("- **T2")
        end = self.text.index("\n", start)
        bad = self.text[:start] + "- **T2 — stop or defer:** {what we stop}" + self.text[end:]
        r = self.gate(bad)
        self.assertFalse(r["passed"])
        self.assertTrue(any("T2" in p for p in r["problems"]))

    def test_missing_section_and_unknown_principle_fail(self):
        self.assertFalse(self.gate("# x\n\nno gate here\n")["passed"])
        bad = self.text.replace("| P5 | n/a |", "| P9 | n/a |")
        self.assertTrue(any("P9" in p for p in self.gate(bad)["problems"]))


class TestReconcileReport(unittest.TestCase):
    def test_claims_and_drift_pass(self):
        for report in (RECONCILE,):
            code, out, err = claims(report)
            self.assertEqual(code, 0, out + err)
            code, out, err = drift(report)
            self.assertEqual(code, 0, out + err)

    def test_report_flags_noi_003_and_drafts_only(self):
        text = RECONCILE.read_text(encoding="utf-8")
        self.assertIn("| NOI-003 — move CI to ephemeral runners | notice | PLT-208 (To Do) | 2026-05-12 | 112 | **stale** |", text)
        self.assertIn("## Draft page edits (not applied)", text)
        self.assertIn("| NOI-002 — move payment-intents-api to Platform | payments-api#540 | "
                      "not found in code.pull-requests |", text)
        self.assertNotIn("no data for PR activity", text)

    def test_skill_reads_the_new_keys(self):
        keys = data_keys("architecture-decision")
        for key in ("`decisions`", "`work.tickets`", "`code.pull-requests`", "`principles`"):
            self.assertIn(key, keys)
        self.assertIn("python scripts/principles-gate.py", skill_text("architecture-decision"))

    def test_gate_refuses_a_missing_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run_script("principles-gate", Path(tmp) / "nope.md", "--config", EXAMPLE)
            self.assertEqual(code, 1, out)


if __name__ == "__main__":
    unittest.main()
