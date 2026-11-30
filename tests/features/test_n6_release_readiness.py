"""N6, release-readiness: checklists with evidence, go/no-go owners, freeze and rollout.

Done when (plans/riva-todo-features.md): on a fixture release, a missing go/no-go
owner and a missing rollback step are both flagged. Planted: auth-v2-cutover
(Ledger + Platform, Platform checklist with no go/no-go owner and has_rollback
false). Freeze window in the mock world: 2026-09-14 to 2026-09-27.
"""

import unittest
from datetime import date

from g5_support import BASELINE, EXAMPLE, claims, data_keys, drift, fact
from helm_test_support import REPO, load_script

rr = load_script("release-readiness")
REPORT = BASELINE / "release-readiness-all.md"
FREEZE = ("2026-09-14", "2026-09-27")


class TestReleases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = rr.run(str(EXAMPLE), freeze_window=FREEZE, rollout_version="auth-v2-cutover")
        cls.rel = {a["version"]: a for a in cls.result["releases"]}

    def test_planted_release_flags_both_gaps(self):
        a = self.rel["auth-v2-cutover"]
        self.assertEqual(a["go_no_go"], "GAP")
        self.assertTrue(a["spans_teams"])
        self.assertEqual(a["rollback"], "GAP")
        self.assertIn("no go/no-go owner on a release that spans teams", a["flags"])
        self.assertIn("no rollback step on the checklist", a["flags"])

    def test_only_the_planted_release_has_those_gaps(self):
        f = self.result["facts"]
        self.assertEqual(f["release.gaps.go-no-go-ids"], "auth-v2-cutover")
        self.assertEqual(f["release.gaps.cross-team-go-no-go"], 1)
        self.assertEqual(f["release.gaps.rollback-ids"], "auth-v2-cutover")
        self.assertEqual(f["release.gaps.monitoring-ids"], "mobile-4.2.0")

    def test_skips_keep_their_reasons(self):
        skips = {a["version"]: a["skipped"] for a in self.result["releases"] if a["skipped"]}
        self.assertEqual(sorted(skips), ["growth-2026.08.3", "ledger-2026.08.2"])
        self.assertTrue(all(s[0]["stage"] == "tester entry" and s[0]["reason"] for s in skips.values()))

    def test_shipped_steps_without_evidence(self):
        self.assertEqual(self.rel["growth-2026.08.3"]["no_evidence"], 4)
        self.assertEqual(self.rel["mobile-4.2.0"]["no_evidence"], 1)
        self.assertEqual(self.rel["ledger-2026.08.2"]["no_evidence"], 0)
        self.assertEqual(self.rel["auth-v2-cutover"]["no_evidence"], 0)  # not shipped yet: "not yet"

    def test_freeze_readiness(self):
        fz = self.result["freeze"]
        self.assertEqual(fz["releases"], ["checkout-2026.09.22"])
        self.assertEqual(sorted(i["key"] for i in fz["items"]), ["LED-123", "LED-126", "MOB-416", "MOB-418"])
        risky = [i for i in fz["items"] if i["risks"]]
        self.assertEqual([(i["key"], i["proposal"]) for i in risky], [("MOB-418", "hold")])

    def test_rollout_tracking(self):
        ro = self.result["rollout"]
        self.assertEqual((ro["target"], ro["days_to_target"]), ("2026-09-10", 9))
        self.assertEqual((ro["tickets_done"], ro["test_steps_done"]), ("0/3", "0/2"))

    def test_a_complete_release_has_no_flags(self):
        cl = {"team": "t", "kind": "release", "go_no_go_owner": "x", "has_rollback": True,
              "has_post_release_monitoring": True,
              "stages": [{"name": "scope", "items": [{"text": "a", "evidence_required": True}]}]}
        rel = {"version": "t-1", "teams": ["t", "u"], "date": "2026-08-01", "checklist_team": "t",
               "steps_done": [{"stage": "scope", "item": "a", "evidence": "ci:1"}]}
        self.assertEqual(rr.assess_release(rel, [cl], date(2026, 9, 1))["flags"], [])

    def test_fact_cli(self):
        self.assertEqual(fact("release-readiness", "--fact", "release.auth-v2-cutover.go-no-go"), "GAP")
        self.assertEqual(fact("release-readiness", "--freeze", *FREEZE, "--fact", "freeze.risky-ids"), "MOB-418")


class TestReport(unittest.TestCase):
    def test_claims_and_drift_pass(self):
        code, out, err = claims(REPORT)
        self.assertEqual(code, 0, out + err)
        code, out, err = drift(REPORT)
        self.assertEqual(code, 0, out + err)

    def test_report_flags_both_gaps(self):
        text = REPORT.read_text(encoding="utf-8")
        self.assertIn("| auth-v2-cutover | ledger, platform | 2026-09-10 | platform release | **GAP** (cross-team) | **GAP** |", text)
        for section in ("## Release", "## Checklist by stage", "## Risks", "## Post-release monitoring",
                        "## Freeze readiness", "## Rollout tracking", "## Decision needed", "## Figures"):
            self.assertIn(section, text)

    def test_skill_and_template_exist(self):
        self.assertIn("`release.checklists`", data_keys("release-readiness"))
        self.assertIn("`work.tickets`", data_keys("release-readiness"))
        self.assertTrue((REPO / "templates" / "release-readiness.md").is_file())


if __name__ == "__main__":
    unittest.main()
