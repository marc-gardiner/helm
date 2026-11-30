"""E19 support-triage: code health vs customer pain.

Done when (plans/riva-todo-features.md): with a fixture, the match test is defined before
the data is read, and the result is stated either way. The skill and the script state
the same thresholds; the sample report prints the test before the result.
"""

import json
import re
import tempfile
import unittest

from helm_test_support import REPO, load_script, run_script, write_config

BASELINE = REPO / "tests" / "baseline" / "support-triage-code-health.md"
SKILL = REPO / ".claude" / "skills" / "support-triage" / "SKILL.md"
MAP = ("payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,"
       "mobile-app/sdk/analytics/=TICK-MOB-01,auth-service/src/refresh/=TICK-AUTH-01,"
       "growth-web/src/activity-feed/=TICK-PERF-01,data-pipelines/export/=TICK-RPT-01,"
       "settlement-engine/src/tax/=TICK-BILL-01")
cpm = load_script("code-pain-match")


def facts(*extra, mapping=MAP):
    code, out, err = run_script("code-pain-match", "--map", mapping, "--json", *extra)
    assert code == 0, out + err
    return json.loads(out)["facts"]


class TestMatchTest(unittest.TestCase):
    def test_skill_and_script_state_the_same_test(self):
        skill = SKILL.read_text(encoding="utf-8")
        self.assertIn(f"{cpm.HOT_CHURN}+ commits and {cpm.HOT_DEFECTS}+ defect-fix commits", skill)
        self.assertIn(f"{cpm.PAIN_TICKETS}+ tickets", skill)
        self.assertIn(f"overlap {cpm.MATCH_AT}%+", skill)
        self.assertIn(f"{cpm.PARTIAL_AT}–{cpm.MATCH_AT - 1}%", skill)
        self.assertRegex(skill, r"fixed\s+\*\*before\*\*")

    def test_fixture_result_matches_the_plant(self):
        f = facts()
        self.assertEqual((f["codehealth.hot"], f["codehealth.pain"], f["codehealth.match"]), (5, 5, 3))
        self.assertEqual(f["codehealth.match-modules"],
                         "payments-api/src/webhooks/, web-checkout/src/decline/, mobile-app/sdk/analytics/")
        self.assertEqual(f["codehealth.pain-no-hot"], "auth-service/src/refresh/, growth-web/src/activity-feed/")
        self.assertEqual(f["codehealth.verdict"], "partial match")

    def test_result_is_stated_either_way(self):
        # Only the three matching clusters mapped: the shapes match.
        f = facts(mapping="payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01,"
                          "mobile-app/sdk/analytics/=TICK-MOB-01")
        self.assertEqual(f["codehealth.verdict"], "shapes match")
        # Only clusters on quiet code mapped: the shapes differ, and that is a stated result too.
        f = facts(mapping="auth-service/src/refresh/=TICK-AUTH-01,growth-web/src/activity-feed/=TICK-PERF-01")
        self.assertEqual(f["codehealth.verdict"], "shapes differ")
        self.assertEqual(f["codehealth.match"], 0)

    def test_a_bad_map_is_refused_not_guessed(self):
        code, out, err = run_script("code-pain-match", "--map", "no/such/=TICK-PAY-01", "--fact", "codehealth.hot")
        self.assertEqual(code, 1)
        self.assertIn("not a code.activity module", err)

    def test_none_source_says_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"code.activity": '{ kind = "none" }'})
            f = facts("--config", cfg)
        self.assertEqual(f["codehealth.verdict"], "no data")
        self.assertEqual(f["codehealth.hot"], "no data for code.activity")


class TestSampleReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BASELINE.read_text(encoding="utf-8")

    def test_test_is_printed_before_the_result(self):
        test_at = self.text.index("**Match test (fixed before the data was read)**")
        result_at = self.text.index("**Result:**")
        self.assertLess(test_at, result_at)
        self.assertRegex(self.text[result_at:], r"^\*\*Result:\*\* partial match — overlap 43%")

    def test_claims_check_passes_with_the_printed_map(self):
        self.assertIn(f"`--map {MAP}`", self.text)
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("OK         codehealth.verdict = partial match", out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", BASELINE, "--dir", BASELINE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
