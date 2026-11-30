"""E13 exec-brief manager mode: every figure passes claims-check; the shareable version
passes share-check --share manager.

Done when (plans/todo-list-features.md): a deck (here: the Markdown the company workspace's
deck step starts from) with every figure passing F3's claims check and the leak check.
The tests also prove the share step would catch a private source or a planted name.
"""

import json
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, run_script, load_script, write_config

BASELINE = REPO / "tests" / "baseline" / "exec-brief-manager.md"
SKILL = REPO / ".claude" / "skills" / "exec-brief" / "SKILL.md"
rp = load_script("report_parts")
cc = load_script("check-config")


class TestScript(unittest.TestCase):
    def test_reads_only_non_private_keys(self):
        mi = load_script("manager-insights")
        meta = cc.load_source_meta()
        for key in mi.KEYS:
            self.assertNotEqual(meta[key]["tier"], "private", key)

    def test_thirty_day_figures(self):
        code, out, err = run_script("manager-insights", "--json")
        self.assertEqual(code, 0, err)
        f = json.loads(out)["facts"]
        self.assertEqual(f["mgr.window"], "2026-08-03 to 2026-09-01")
        self.assertEqual(f["mgr.escalations"], 7)
        self.assertEqual(f["mgr.escalation-share-by-team"], "ledger 19%, platform 27%, growth 0%, mobile 63%")
        self.assertEqual(f["mgr.oncall-unassigned-weeks"], "2026-09-15")

    def test_a_none_key_says_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"incidents.escalations": '{ kind = "none" }'})
            code, out, err = run_script("manager-insights", "--config", cfg, "--fact", "mgr.escalations")
        self.assertEqual(out.strip(), "no data for incidents.escalations")


class TestSampleBrief(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BASELINE.read_text(encoding="utf-8")
        cls.parsed = rp.parse_report(cls.text)

    def test_every_figure_is_checked_and_right(self):
        self.assertTrue(all(r["check"] for r in self.parsed["figures"]))
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)

    def test_shareable_with_the_manager(self):
        code, out, err = run_script("share-check", BASELINE, "--share", "manager")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.parsed["tier"], "internal")

    def test_five_insight_parts_and_the_deck_note(self):
        for heading in ("## Top themes", "## Quick wins", "## Risks", "## Capacity", "## Stressors"):
            self.assertIn(heading, self.text)
        self.assertIn("company workspace", self.text)

    def test_share_step_catches_a_private_source_or_a_name(self):
        names = json.loads((REPO / "mock-data/people/names.json").read_text(encoding="utf-8-sig"))
        manager_name = names["people"]["vp-morgan"]
        cases = {
            "private source": self.text.replace("`risks.register`", "`risks.register`, `people.one-on-ones`", 1),
            "planted name": self.text.replace("## Capacity\n", f"## Capacity\nAs {manager_name} asked:\n", 1),
        }
        for label, text in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as t:
                p = Path(t) / "brief.md"
                p.write_text(text, encoding="utf-8")
                code, out, err = run_script("share-check", p, "--share", "manager")
                self.assertEqual(code, 1, out)

    def test_skill_keeps_private_sources_out_of_the_brief(self):
        skill = SKILL.read_text(encoding="utf-8")
        self.assertIn("--audience vp|cto|board|manager", skill)
        self.assertIn("--share manager", skill)
        self.assertIn("never the brief", skill)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", BASELINE, "--dir", BASELINE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
