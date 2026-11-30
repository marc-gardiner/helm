"""N2, leads-note (new skill): the weekly note to the leads, drafts only.

Done when (plans/todo-list-features.md): a draft built from fixture sources passes
the leak check at the leads tier (`share-check.py --share leads`: no private
source, no name from `people.names`). One page at most.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script

lni = load_script("leads-note-inputs")
lc = load_script("leak-check")
cc = load_script("check-config")
EXAMPLE = str(REPO / "helm.config.example.toml")
DRAFT = REPO / "tests" / "baseline" / "leads-note.md"
SKILL = REPO / ".claude" / "skills" / "leads-note" / "SKILL.md"
NAMES = json.loads((REPO / "mock-data" / "people" / "names.json").read_text(encoding="utf-8-sig"))


class TestInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = lni.compute(EXAMPLE)

    def test_reads_no_private_source(self):
        meta = cc.load_source_meta()
        tiers = {k: meta[k]["tier"] for k in self.res["sources_read"]}
        self.assertNotIn("private", tiers.values(), tiers)
        self.assertEqual(self.res["tier"], "internal")

    def test_skill_names_no_private_key(self):
        refs, _ = cc.skill_refs(SKILL.read_text(encoding="utf-8"))
        meta = cc.load_source_meta()
        for k in refs:
            self.assertNotEqual(meta[k]["tier"], "private", k)

    def test_planted_asks_are_found(self):
        whats = [a["what"] for a in self.res["asks"]]
        # release.checklists: auth-v2-cutover spans ledger + platform, no go/no-go owner, no rollback
        self.assertEqual(sum("go/no-go owner for auth-v2-cutover" in w for w in whats), 2)
        self.assertTrue(any("rollback" in w and "auth-v2-cutover" in w for w in whats))
        self.assertTrue(any("CRED-02" in w for w in whats))
        self.assertTrue(any("2026-09-15" in w and "on-call" in w for w in whats))
        self.assertEqual(self.res["facts"]["leads.asks.14d"], 9)
        self.assertEqual([d["id"] for d in self.res["decisions"]], ["DEC-004"])

    def test_people_become_roles(self):
        dumped = json.dumps({k: self.res[k] for k in ("decisions", "asks")}, ensure_ascii=False)
        self.assertEqual(lc.find_leaks(dumped, NAMES), [])
        self.assertEqual(self.res["decisions"][0]["owner"], "Ledger lead")


class TestDraft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DRAFT.read_text(encoding="utf-8")

    def test_passes_the_share_step_for_the_leads(self):
        code, out, err = run_script("share-check", DRAFT, "--share", "leads")
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 name(s) found", out)

    def test_claims_and_drift_checks_pass(self):
        code, out, err = run_script("claims-check", DRAFT)
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("drift-check", DRAFT, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_one_page_with_the_template_sections_in_order(self):
        body = self.text.split("## Figures", 1)[0]
        self.assertLessEqual(len(body.split()), 450)
        heads = [l[3:] for l in body.splitlines() if l.startswith("## ")]
        self.assertEqual(heads, ["Summary", "Headline", "Decisions made", "What I need from you",
                                 "Coming up (next 14 days)", "FYI"])

    def test_every_ask_has_who_and_by_when(self):
        sec = self.text.split("## What I need from you", 1)[1].split("\n## ", 1)[0]
        rows = [r for r in sec.splitlines() if r.startswith("| ") and not r.startswith("| Who")]
        self.assertTrue(rows)
        for r in rows:
            who, what, by = [c.strip() for c in r.strip("|").split("|")]
            self.assertRegex(who, r"lead")
            self.assertRegex(by, r"^\d{4}-\d{2}-\d{2}$")

    def test_a_name_or_private_source_makes_it_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            named = Path(tmp) / "named.md"
            named.write_text(self.text.replace("Ledger lead | Say", "Priya Raman | Say", 1), encoding="utf-8")
            code, out, _ = run_script("share-check", named, "--share", "leads")
            self.assertEqual(code, 1, out)
            private = Path(tmp) / "private.md"
            private.write_text(self.text.replace("Sources: `org`", "Sources: `commitments.todo`, `org`", 1),
                               encoding="utf-8")
            code, out, _ = run_script("share-check", private, "--share", "leads")
            self.assertEqual(code, 1, out)
            self.assertIn("source `commitments.todo` is private", out)

    def test_draft_only(self):
        skill = SKILL.read_text(encoding="utf-8")
        self.assertIn("Draft only", skill)
        src = (REPO / "scripts" / "leads-note-inputs.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"write_text|open\([^)]*['\"][wax]|urlopen|smtplib", src))


if __name__ == "__main__":
    unittest.main()
