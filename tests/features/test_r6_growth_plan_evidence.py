"""ROADMAP item 6, growth-plan evidence pack: sourced evidence per ladder dimension, no rating.

Done when: `growth-plan evidence <person>` gathers dated, cited evidence for each
ladder dimension (lead or engineer ladder) from what the skill reads, names the
gaps (no evidence in the review period, or only older evidence), and never carries
a rating, score, readiness, promotion call or review prose: Marc writes the review.
scripts/evidence-pack.py gathers the items and checks a written pack; the sample
(tests/baseline/growth-plan-evidence-priya-raman.md) passes it and the trust checks.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, run_script

SAMPLE = REPO / "tests" / "baseline" / "growth-plan-evidence-priya-raman.md"
TEMPLATE = REPO / "templates" / "growth-plan-evidence.md"
SKILL = REPO / ".claude" / "skills" / "growth-plan" / "SKILL.md"
ONE_ON_ONES = REPO / "mock-data" / "one-on-ones"
# Independent of the script's own list, so a weakened script check still fails here.
VERDICT = re.compile(r"\b(rating|rated|score[sd]?|exceeds?|meets expectations|below expectations|"
                     r"promot\w*|ready now|readiness|1-2 quarters|verdict|high performer|low performer|"
                     r"underperform\w*|last_review_rating|performance_notes|framework_notes)\b", re.I)


def pack(*args):
    return run_script("evidence-pack", *args)


def gathered(person, *args):
    code, out, err = pack(person, "--json", *args)
    assert code == 0, out + err
    return json.loads(out)


class TestSample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SAMPLE.read_text(encoding="utf-8")

    def test_check_passes(self):
        code, out, err = pack("--check", SAMPLE)
        self.assertEqual(code, 0, out + err)

    def test_claims_and_drift(self):
        code, out, err = run_script("claims-check", SAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unchecked", out)
        code, out, err = run_script("drift-check", SAMPLE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_private_tier(self):
        self.assertIn("· Tier: private", self.text)
        code, out, _ = run_script("share-check", SAMPLE, "--share", "leads")
        self.assertEqual(code, 1, out)

    def test_no_rating_or_verdict_language(self):
        ladder_line = re.compile(r"^Ladder \(TL\d\):")
        hits = [l for l in self.text.splitlines() if VERDICT.search(l) and not ladder_line.match(l)]
        self.assertEqual(hits, [])

    def test_private_notes_never_appear(self):
        notes = []
        for f in ONE_ON_ONES.glob("*.json"):
            data = json.loads(f.read_text(encoding="utf-8-sig"))
            notes += [n["text"] for n in data.get("performance_notes", []) + data.get("framework_notes", [])]
        self.assertTrue(notes)
        for n in notes:
            self.assertNotIn(n, self.text)
            self.assertNotIn(n[:30], self.text)

    def test_every_dimension_and_the_gap(self):
        heads = re.findall(r"^### (.+)$", self.text.split("## Evidence by dimension", 1)[1].split("\n## ", 1)[0], re.M)
        self.assertEqual(heads, ["Technical direction", "People development", "Delivery execution",
                                 "Stakeholder influence", "Organisational impact"])
        code, out, _ = pack("--check", SAMPLE, "--fact", "evidence.priya-raman.2026-03-01.gap-dimensions")
        self.assertEqual((code, out.strip()), (0, "Stakeholder influence"))


class TestTemplateAndSkill(unittest.TestCase):
    def test_template_has_no_rating_field(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertIsNone(VERDICT.search(text), VERDICT.search(text))
        self.assertNotRegex(text, r"(?im)^\s*[-*]?\s*\**(rating|score|level call|recommendation)\**\s*:")

    def test_skill_offers_the_mode_and_the_rule(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("evidence <person-id>", text)
        self.assertIn("evidence-pack.py --check", text)
        self.assertIn("No rating, score, readiness, promotion call or review prose", text)


class TestGather(unittest.TestCase):
    def test_reads_no_rating_field(self):
        for person in ("priya-raman", "tomas-guerrero", "dana-whitfield", "kai-nakamura", "bella-cruz", "devi-menon"):
            dumped = json.dumps(gathered(person))
            for word in ("scores", "promotion_readiness", "retention_risk", "last_review_rating", "performance",
                         "flight_risk", "target_level", "gap_to_target"):
                self.assertNotIn(word, dumped, (person, word))

    def test_every_item_is_cited_and_dated(self):
        r = gathered("priya-raman")
        self.assertEqual(r["kind"], "lead")
        self.assertEqual(r["ladder"], "career.lead-ladder")
        refs = [i["ref"] for i in r["items"]]
        self.assertEqual(len(refs), len(set(refs)))
        for i in r["items"]:
            self.assertTrue(i["key"] and i["cite"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", i["date"]), i)
        self.assertTrue({"NOI-002", "DEC-004", "REV-01/3", "2026-S16-retro/A2", "LED-132",
                         "system:payment-intents-api", "milestone:payment-intents-api"} <= set(refs))

    def test_engineer_ladder(self):
        r = gathered("bella-cruz")
        self.assertEqual((r["kind"], r["ladder"], r["level"]), ("engineer", "career.engineer-ladder", "E4"))
        self.assertEqual([d["name"] for d in r["dimensions"]],
                         ["Craft", "Scope", "Impact through others", "Collaboration & communication"])

    def test_adr_matched_by_name_and_older_items(self):
        r = gathered("tomas-guerrero", "--since", "2026-06-01")
        older = {i["ref"] for i in r["items"] if not i["in_period"]}
        self.assertEqual(older, {"DEC-001", "NOI-003"})
        self.assertIn("ADR-017", {i["ref"] for i in r["items"]})
        self.assertEqual(r["facts"]["evidence.tomas-guerrero.2026-06-01.older"], 2)

    def test_unknown_person(self):
        code, _, err = pack("nobody-here")
        self.assertEqual(code, 1)
        self.assertIn("not a lead", err)


class TestBrokenPacks(unittest.TestCase):
    def broken(self, old, new):
        text = SAMPLE.read_text(encoding="utf-8")
        self.assertIn(old, text)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, "p.md")
            p.write_text(text.replace(old, new, 1), encoding="utf-8")
            code, out, err = pack("--check", p, "--json")
        return code, json.loads(out)["problems"]

    def assertProblem(self, old, new, fragment):
        code, problems = self.broken(old, new)
        self.assertEqual(code, 1, problems)
        self.assertTrue(any(fragment in p for p in problems), problems)

    def test_a_rating_fails(self):
        self.assertProblem("- **Decisions asked for:** none", "- **Rating:** strong\n- **Decisions asked for:** none",
                           "a rating")

    def test_a_promotion_call_fails(self):
        self.assertProblem("- **Decisions asked for:** none", "- **Decisions asked for:** ready now for TL3",
                           "promotion call")

    def test_a_private_note_field_fails(self):
        self.assertProblem("## Not placed", "From performance_notes: second missed hand-off.\n\n## Not placed",
                           "performance_notes")

    def test_invented_evidence_fails(self):
        self.assertProblem("| LED-132 | `work.tickets` LED-132 |", "| LED-999 | `work.tickets` LED-999 |",
                           "'LED-999' is not an item")

    def test_wrong_date_fails(self):
        self.assertProblem("| 2026-08-24 | Ownership", "| 2026-06-24 | Ownership", "is dated 2026-08-24")

    def test_gap_left_out_fails(self):
        self.assertProblem("| Stakeholder influence | no evidence in the period |", "| Craft | x |",
                           "Stakeholder influence has no evidence in the period, but Gaps doesn't list it")

    def test_missing_dimension_fails(self):
        self.assertProblem("### Organisational impact", "### Org stuff", "no `### Organisational impact` section")

    def test_dropped_item_fails(self):
        text = SAMPLE.read_text(encoding="utf-8")
        row = next(l for l in text.splitlines() if "Leave cover" in l)
        self.assertProblem(row, "", "neither placed nor listed under Not placed")

    def test_edited_ladder_line_fails(self):
        self.assertProblem("Ladder (TL2): Proactive, clear", "Ladder (TL2): Clear", "ladder line for Stakeholder influence")


if __name__ == "__main__":
    unittest.main()
