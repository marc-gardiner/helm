"""N7, project-charter: the charter passes the principles gate and owns every milestone.

Done when (plans/todo-list-features.md): a fixture charter passes the principles
gate (E12) and has an owner for every milestone. The fixture charter is the
skill's sample run on the Unified Checkout initiative.
"""

import unittest

from g5_support import BASELINE, EXAMPLE, claims, data_keys, drift, fact, share
from helm_test_support import REPO, load_script, run_script

cc = load_script("charter-check")
pg = load_script("principles-gate")
CHARTER = BASELINE / "project-charter-unified-checkout.md"


class TestCharter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = CHARTER.read_text(encoding="utf-8")
        cls.principles, cls.decisions = pg.load_inputs(str(EXAMPLE))
        cls.ini = cc.find_initiative(cc.ls.load("initiatives", str(EXAMPLE)), "unified-checkout")

    def check(self, text):
        return cc.check(text, self.principles, self.decisions, self.ini)

    def test_fixture_charter_passes(self):
        r = self.check(self.text)
        self.assertTrue(r["passed"], r["problems"])
        self.assertEqual(r["milestones"], 5)
        code, out, _ = run_script("charter-check", CHARTER, "--initiative", "unified-checkout", "--config", EXAMPLE)
        self.assertEqual(code, 0, out)

    def test_principles_gate_passes_and_names_breaks(self):
        r = pg.gate(self.text, self.principles, self.decisions)
        self.assertTrue(r["passed"], r["problems"])
        self.assertEqual(r["breaks"], ["P5", "P6"])

    def test_every_milestone_has_an_owner(self):
        rows = cc.milestones_table(self.text)
        self.assertEqual(sorted(r["milestone"] for r in rows), sorted(m["id"] for m in self.ini["milestones"]))
        for r in rows:
            self.assertFalse(cc.NO_OWNER.match(r["owner"]), r)

    def test_missing_or_all_owner_fails(self):
        for owner in ("", "all", "TBD"):
            bad = self.text.replace("| ga-cutover | Director of Engineering |", f"| ga-cutover | {owner} |")
            r = self.check(bad)
            self.assertFalse(r["passed"], owner)
            self.assertIn("milestone 'ga-cutover' has no owner", r["problems"])

    def test_missing_milestone_fails(self):
        start = self.text.index("| experiment-wrapper | Growth lead |")
        bad = self.text[:start] + self.text[self.text.index("\n", start) + 1:]
        self.assertIn("milestone 'experiment-wrapper' of unified-checkout is not in the Milestones table",
                      self.check(bad)["problems"])

    def test_trust_checks_pass_and_it_can_go_to_the_leads(self):
        for run in (claims, drift, share):
            code, out, err = run(CHARTER)
            self.assertEqual(code, 0, f"{run.__name__}: {out}{err}")

    def test_initiative_facts(self):
        self.assertEqual(fact("charter-check", "--initiative", "unified-checkout",
                              "--fact", "charter.unified-checkout.max-slip-days"), "28")

    def test_template_sections(self):
        tpl = (REPO / "templates" / "project-charter.md").read_text(encoding="utf-8")
        for section in ("## Purpose and success measure", "## Scope", "## Teams and RACI", "## Milestones",
                        "## Dependencies", "## Risks — people / process / technology", "## Principles check",
                        "## Status"):
            self.assertIn(section, tpl)
        self.assertIn("`principles`", data_keys("project-charter"))


if __name__ == "__main__":
    unittest.main()
