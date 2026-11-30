"""ROADMAP item 8, leads-note all-hands mode: themes, numbers worth saying, likely questions.

Done when: `leads-note all-hands` drafts an all-hands prep from shareable keys only,
names no person or customer, every number it states is a script fact in its Figures
table, and the sample (tests/baseline/leads-note-all-hands.md) passes the share step
for both audiences (`share-check.py --share leads` and `--share manager`; today both
apply the same rules, so passing both stays right if one gets stricter).
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script

cc = load_script("check-config")
DRAFT = REPO / "tests" / "baseline" / "leads-note-all-hands.md"
TEMPLATE = REPO / "templates" / "leads-note-all-hands.md"
SKILL = REPO / ".claude" / "skills" / "leads-note" / "SKILL.md"
NAMES = json.loads((REPO / "mock-data" / "people" / "names.json").read_text(encoding="utf-8-sig"))


def all_hands_keys():
    """Keys whose 'Data it reads' bullet says it is for the all-hands mode."""
    out = []
    for line in cc.data_section(SKILL.read_text(encoding="utf-8")):
        if " — all-hands" in line:
            out += re.findall(r"`([^`]+)`", line.split(" — ", 1)[0])
    return out


class TestSkill(unittest.TestCase):
    def test_all_hands_reads_shareable_keys_only(self):
        keys = all_hands_keys()
        self.assertEqual(sorted(keys), ["okrs", "principles", "quality.sonar"])
        meta = cc.load_source_meta()
        for k in keys:
            self.assertEqual(meta[k]["tier"], "shareable", k)

    def test_mode_is_offered_and_draft_only(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("| all-hands", text)
        self.assertIn("Draft only", text)
        self.assertIn("--share manager", text)


class TestDraft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DRAFT.read_text(encoding="utf-8")
        cls.body = cls.text.split("## Figures", 1)[0]

    def test_header_is_shareable_and_sources_are_shareable(self):
        self.assertIn("· Tier: shareable", self.text)
        meta = cc.load_source_meta()
        sources = re.findall(r"`([^`]+)`", next(l for l in self.text.splitlines() if l.startswith("Sources:")))
        self.assertTrue(sources)
        for k in sources:
            self.assertEqual(meta[k]["tier"], "shareable", k)

    def test_passes_the_share_step_for_both_audiences(self):
        for audience in ("leads", "manager"):
            code, out, err = run_script("share-check", DRAFT, "--share", audience)
            self.assertEqual(code, 0, out + err)
            self.assertIn("0 name(s) found", out)

    def test_claims_and_drift(self):
        code, out, err = run_script("claims-check", DRAFT)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unchecked", out)
        code, out, err = run_script("drift-check", DRAFT, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_sections_and_length(self):
        heads = [l[3:] for l in self.body.splitlines() if l.startswith("## ")]
        self.assertEqual(heads, ["Summary", "Themes", "Numbers worth saying", "Likely questions"])
        self.assertLessEqual(len(self.body.split()), 600)
        themes = re.findall(r"^\d\. \*\*", self.body.split("## Themes", 1)[1].split("\n## ", 1)[0], re.M)
        self.assertTrue(2 <= len(themes) <= 3, themes)

    def test_every_number_and_answer_traces_to_the_figures(self):
        facts = {f["fact_id"] for f in run_parse(self.text)}
        nums = rows(self.body, "Numbers worth saying")
        self.assertTrue(4 <= len(nums) <= 8, nums)
        for r in nums:
            self.assertIn(r[2], facts, r)
        qs = rows(self.body, "Likely questions")
        self.assertTrue(3 <= len(qs) <= 6, qs)
        for r in qs:
            for ref in [x.strip() for x in r[2].split(",")]:
                self.assertTrue(ref in facts or re.fullmatch(r"[PT]\d", ref), (ref, r))

    def test_no_person_or_customer_name(self):
        for name in list(NAMES.get("people", {}).values()) + list(NAMES.get("customers", [])):
            self.assertNotIn(name, self.text)
            first = name.split()[0]
            self.assertIsNone(re.search(rf"\b{re.escape(first)}\b", self.text), name)

    def test_an_internal_source_makes_it_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "internal.md"
            p.write_text(self.text.replace("Sources: `okrs`", "Sources: `initiatives`, `okrs`", 1), encoding="utf-8")
            code, out, _ = run_script("share-check", p, "--share", "leads")
            self.assertEqual(code, 1, out)
            self.assertIn("header says shareable, but its sources are internal", out)
            p.write_text(self.text.replace("| Are we launching", "| Will Kestrel Freight see it? Are we launching", 1),
                         encoding="utf-8")
            code, out, _ = run_script("share-check", p, "--share", "manager")
            self.assertEqual(code, 1, out)


class TestTemplate(unittest.TestCase):
    def test_template_is_shareable_only(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("Tier: shareable", text)
        for sec in ("## Themes", "## Numbers worth saying", "## Likely questions", "## Figures"):
            self.assertIn(sec, text)


def run_parse(text):
    rp = load_script("report_parts")
    return rp.parse_report(text)["figures"]


def rows(body, section):
    sec = body.split(f"## {section}", 1)[1].split("\n## ", 1)[0]
    out = []
    for line in sec.splitlines():
        if line.startswith("| ") and not re.match(r"\|\s*(Number|Question)\s*\|", line) and "---" not in line:
            out.append([c.strip() for c in line.strip().strip("|").split("|")])
    return out


if __name__ == "__main__":
    unittest.main()
