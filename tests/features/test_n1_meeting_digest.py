"""N1, meeting-digest (new skill).

Done when (plans/todo-list-features.md): on a fixture transcript, every extracted
fact cites a line; nothing is written outside the report. Planted
(mock-data/README.md): the 2026-08-31 sync has a decision at line 12, actions at
lines 14 and 16, and line 18 contradicts T-004's due date in commitments.todo.
"""

import re
import unittest

from helm_test_support import REPO, load_script, run_script

td = load_script("transcript-digest")
EXAMPLE = str(REPO / "helm.config.example.toml")
TRANSCRIPT = REPO / "mock-data" / "transcripts" / "2026-08-31-product-eng-sync.md"
REPORT = REPO / "tests" / "baseline" / "meeting-digest-2026-08-31.md"


def section_rows(text, heading):
    body = text.split(f"## {heading}", 1)[1].split("\n## ", 1)[0]
    rows = [l for l in body.splitlines() if l.startswith("|")]
    return [[c.strip() for c in r.strip("|").split("|")] for r in rows[2:]]  # skip header and ---


class TestScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = td.digest(TRANSCRIPT, EXAMPLE)

    def test_planted_decision_and_actions(self):
        self.assertEqual([d["line"] for d in self.res["decisions"]], [12])
        self.assertEqual([(a["line"], a["owner"], a["by"]) for a in self.res["actions"]],
                         [(14, "tomas-guerrero", None), (16, "priya-raman", "2026-09-04")])

    def test_planted_contradiction_with_the_todo_list(self):
        self.assertEqual([(d["todo_id"], d["ref"], d["transcript_date"], d["todo_due"]) for d in self.res["disagreements"]],
                         [("T-004", 18, "2026-09-23", "2026-09-30")])

    def test_facts_only_transcript_has_no_decision_or_action(self):
        res = td.digest(REPO / "mock-data" / "transcripts" / "2026-08-27-leads-standup.md", EXAMPLE)
        self.assertEqual((res["decisions"], res["actions"], res["disagreements"]), ([], [], []))
        self.assertEqual([f["ref"] for f in res["header_facts"]], [4, 6, 8])

    def test_line_cli(self):
        code, out, err = run_script("transcript-digest", "--transcript", "2026-08-31", "--line", "18")
        self.assertEqual(code, 0, err)
        self.assertIn("2026-09-23", out)

    def test_nothing_is_written(self):
        src = (REPO / "scripts" / "transcript-digest.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"write_text|write_bytes|open\([^)]*['\"][wax]|\.unlink\(|shutil", src))
        before = {p: p.stat().st_mtime_ns for p in REPO.glob("mock-data/**/*") if p.is_file()}
        code, _out, err = run_script("transcript-digest", "--transcript", "2026-08-31", "--json")
        self.assertEqual(code, 0, err)
        after = {p: p.stat().st_mtime_ns for p in REPO.glob("mock-data/**/*") if p.is_file()}
        self.assertEqual(before, after)


class TestBaselineDigest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = REPORT.read_text(encoding="utf-8")
        cls.lines = {l["line"]: l for l in td.digest(TRANSCRIPT, EXAMPLE)["lines"]}

    def cited(self, cell):
        n = int(cell)
        self.assertIn(n, self.lines, f"line {cell} is not in the transcript")
        return self.lines[n]

    def test_every_fact_cites_a_line_that_says_it(self):
        rows = section_rows(self.text, "Facts")
        self.assertGreaterEqual(len(rows), 3)
        for line, time, fact in rows:
            src = self.cited(line)
            self.assertEqual(time, src["time"], line)
            shared = td.words(fact) & td.words(src["text"])
            self.assertGreaterEqual(len(shared), 2, f"line {line}: '{fact}' vs '{src['text']}'")

    def test_decisions_and_actions_cite_their_lines(self):
        self.assertEqual([r[0] for r in section_rows(self.text, "Decisions")], ["012"])
        actions = section_rows(self.text, "Actions")
        self.assertEqual([(r[0], r[1]) for r in actions], [("014", "tomas-guerrero"), ("016", "priya-raman")])
        for row in actions:
            self.assertGreaterEqual(len(td.words(row[2]) & td.words(self.cited(row[0])["text"])), 2)

    def test_contradiction_is_flagged(self):
        rows = section_rows(self.text, "Dates that disagree with the TODO list")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "018")
        self.assertIn("T-004", rows[0][2])
        self.assertIn("2026-09-23", rows[0][1])
        self.assertIn("2026-09-30", rows[0][3])

    def test_proposed_edits_name_target_section_line_and_reason(self):
        rows = section_rows(self.text, "Proposed edits")
        self.assertTrue(rows)
        for num, target, section, line, because in rows:
            self.assertTrue(target and section and line, num)
            self.cited(because)
        self.assertTrue(any("T-004" in r[1] and "2026-09-23" in r[3] for r in rows))
        self.assertIn("the digest changes nothing", self.text)

    def test_private_and_checks_pass(self):
        self.assertIn("Tier: private", self.text)
        for script, args in (("claims-check", ()), ("drift-check", ("--dir", REPO / "tests" / "baseline"))):
            code, out, err = run_script(script, REPORT, *args)
            self.assertEqual(code, 0, out + err)
        code, out, _ = run_script("share-check", REPORT, "--share", "leads")
        self.assertEqual(code, 1, out)

    def test_skill_writes_only_the_report(self):
        skill = (REPO / ".claude" / "skills" / "meeting-digest" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Nothing is written outside the report", skill)
        self.assertIn("templates/meeting-digest.md", skill)
        self.assertTrue((REPO / "templates" / "meeting-digest.md").is_file())


if __name__ == "__main__":
    unittest.main()
