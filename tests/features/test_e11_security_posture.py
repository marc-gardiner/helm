"""E11, security-posture: the findings list, private tier.

Done when (plans/todo-list-features.md): output carries the private tier; the share
step refuses it. Planted: SF-03 has no ticket, SF-02 has no owner team.
"""

import unittest

from g5_support import BASELINE, EXAMPLE, claims, data_keys, share, skill_text
from helm_test_support import load_script

sf = load_script("security-findings")
rp = load_script("report_parts")
REPORT = BASELINE / "security-posture-findings.md"


class TestFindings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = sf.run(str(EXAMPLE))
        cls.rows = {r["id"]: r for r in cls.result["findings"]}

    def test_planted_gaps(self):
        self.assertEqual(self.rows["SF-03"]["ticket"], "UNTRACKED")
        self.assertEqual(self.rows["SF-02"]["owner_team"], "UNOWNED")
        f = self.result["facts"]
        self.assertEqual((f["security.findings.untracked-ids"], f["security.findings.unowned-ids"]), ("SF-03", "SF-02"))

    def test_priority_and_ticket_status(self):
        self.assertEqual({k: r["priority"] for k, r in self.rows.items()},
                         {"SF-01": "P1", "SF-02": "P1", "SF-03": "P2", "SF-04": "P3", "SF-05": "P3"})
        self.assertEqual(self.rows["SF-01"]["ticket_status"], "To Do")

    def test_priority_rule(self):
        self.assertEqual(sf.priority({"severity": "medium"}, owned=False, tracked=False), "P1")
        self.assertEqual(sf.priority({"severity": "low"}, owned=True, tracked=True), "P4")
        self.assertEqual(sf.priority({"severity": "critical"}, owned=False, tracked=False), "P1")

    def test_unknown_ticket_is_untracked(self):
        rows = sf.triage([{"id": "X", "severity": "high", "owner_team": "a", "ticket": "NOPE-1"}], [])
        self.assertEqual(rows[0]["ticket_status"], "ticket not found")
        self.assertEqual(sf.facts(rows)["security.findings.untracked"], 1)


class TestPrivateReport(unittest.TestCase):
    def test_header_is_private(self):
        parsed = rp.read_report(REPORT)
        self.assertEqual(parsed["tier"], "private")
        self.assertIn("security.findings", parsed["sources"])

    def test_share_step_refuses_it(self):
        for audience in ("leads", "manager"):
            code, out, _ = share(REPORT, audience)
            self.assertEqual(code, 1, out)
            self.assertIn("FAIL  the header tier is private", out)
            self.assertIn("FAIL  source `security.findings` is private", out)

    def test_claims_pass(self):
        code, out, err = claims(REPORT)
        self.assertEqual(code, 0, out + err)

    def test_board_cut_never_reads_findings(self):
        text = skill_text("security-posture")
        self.assertIn("`security.findings`", data_keys("security-posture"))
        self.assertIn("The board cut never reads `security.findings`", text)


if __name__ == "__main__":
    unittest.main()
