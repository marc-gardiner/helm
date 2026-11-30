"""E5, one-on-one-kit: manager, skip-level, peer and meeting-prep modes.

Done when (plans/todo-list-features.md): each mode produces an agenda whose every
topic cites a source line; private sources keep the output private. Open topics
come from the 1:1 files, not the whole logs, and performance / framework notes
never appear (mock-data/README.md "Planted for tests").
"""

import json
import re
import unittest

from helm_test_support import REPO, load_script, run_script

ai = load_script("agenda-items")
EXAMPLE = str(REPO / "helm.config.example.toml")
BASE = REPO / "tests" / "baseline"
REPORTS = {  # mode -> (report, how the script is asked)
    "manager": ("one-on-one-kit-manager.md", {"person": "vp-morgan"}),
    "skip-level": ("one-on-one-kit-skip-level.md", {"person": "bella-cruz"}),
    "peer": ("one-on-one-kit-peer.md", {"person": "pm-lee"}),
    "meeting-prep": ("one-on-one-kit-meeting-prep.md", {"meeting": "Platform sync"}),
}
REF = re.compile(r"(one-on-ones/[a-z-]+\.md:\d+|todo\.md:\d+|calendar-export:EVT-\d+)")


def private_notes():
    """Every performance / framework note's text and source line, from the raw fixtures."""
    out = []
    for p in (REPO / "mock-data" / "one-on-ones").glob("*.json"):
        rec = json.loads(p.read_text(encoding="utf-8-sig"))
        for key in ("performance_notes", "framework_notes", "log"):
            for n in rec.get(key) or []:
                out.append((key, n.get("text") or n.get("title"), n["source"]))
    return out


def script_result(ask):
    return ai.for_person(ask["person"], EXAMPLE) if "person" in ask else ai.for_meeting(ask["meeting"], EXAMPLE)


def agenda_lines(text):
    """Topic lines: bullets and table rows outside the Summary and Figures sections."""
    out, section = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        if section in (None, "summary", "figures", "their agenda first"):
            continue
        s = line.strip()
        if s.startswith("- ") or (s.startswith("|") and not re.match(r"^\|[\s|:-]+\|$", s)
                                  and not re.match(r"^\| *(#|I owe|They owe|Who owes) *\|", s)):
            out.append(s)
    return out


class TestScript(unittest.TestCase):
    def test_modes_come_from_the_relationship(self):
        self.assertEqual({p: ai.for_person(p, EXAMPLE)["mode"] for p in ("vp-morgan", "bella-cruz", "pm-lee", "priya-raman")},
                         {"vp-morgan": "manager", "bella-cruz": "skip-level", "pm-lee": "peer", "priya-raman": "lead"})

    def test_every_topic_has_a_source_and_no_private_notes_or_log(self):
        notes = private_notes()
        for pid in ("vp-morgan", "bella-cruz", "pm-lee", "priya-raman", "tomas-guerrero", "devi-menon"):
            res = ai.for_person(pid, EXAMPLE)
            self.assertEqual(res["unsourced"], [], pid)
            dumped = json.dumps(res, ensure_ascii=False)
            for key, text, src in notes:
                self.assertNotIn(text, dumped, f"{pid}: {key} leaked")
                self.assertNotIn(f'"{src}"', dumped, f"{pid}: {key} source leaked")

    def test_meeting_prep_finds_the_planted_items(self):
        # mock-data/README.md: group meetings named in open item titles
        want = {"Platform sync": {"T-007", "T-008"}, "Product / Eng weekly sync": {"T-009", "T-030"},
                "Architecture forum": {"T-006"}, "Incident review": {"T-014"},
                "Department leads standup": {"T-021"}}
        for meeting, ids in want.items():
            res = ai.for_meeting(meeting, EXAMPLE)
            self.assertEqual({t["id"] for t in res["topics"]}, ids, meeting)
        self.assertEqual(ai.for_meeting("Platform sync", EXAMPLE)["next"]["source"], "calendar-export:EVT-014")

    def test_done_items_are_not_agenda_topics(self):
        res = ai.for_person("vp-morgan", EXAMPLE)  # T-026 / T-027 (Done) name vp-morgan
        self.assertNotIn("T-027", {t.get("id") for t in res["topics"]})

    def test_fact_cli(self):
        code, out, err = run_script("agenda-items", "--meeting", "Platform sync", "--fact",
                                    "agenda.meeting.platform-sync.items")
        self.assertEqual((code, out.strip()), (0, "2"), err)


class TestBaselineAgendas(unittest.TestCase):
    def test_every_topic_cites_a_source_the_script_returned(self):
        for mode, (name, ask) in REPORTS.items():
            text = (BASE / name).read_text(encoding="utf-8")
            res = script_result(ask)
            allowed = {t["source"] for t in res["topics"] + res.get("interests", [])}
            if res.get("next"):
                allowed.add(res["next"]["source"])
            lines = agenda_lines(text)
            self.assertTrue(lines, mode)
            for line in lines:
                refs = REF.findall(line)
                self.assertTrue(refs, f"{mode}: topic with no source line: {line}")
                for r in refs:
                    self.assertIn(r, allowed, f"{mode}: {r} is not a source the script returned")

    def test_private_sources_keep_the_output_private(self):
        notes = private_notes()
        for mode, (name, _ask) in REPORTS.items():
            path = BASE / name
            text = path.read_text(encoding="utf-8")
            self.assertIn("Tier: private", text, mode)
            for _key, note, src in notes:
                self.assertNotIn(note, text, mode)
                self.assertNotIn(src, text, mode)
            code, out, err = run_script("share-check", path, "--share", "manager")
            self.assertEqual(code, 1, f"{mode}: a private agenda must not pass the share step\n{out}")
            self.assertIn("is private", out)

    def test_claims_and_drift_checks_pass(self):
        for name, _ask in REPORTS.values():
            code, out, err = run_script("claims-check", BASE / name)
            self.assertEqual(code, 0, out + err)
            code, out, err = run_script("drift-check", BASE / name, "--dir", BASE)
            self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
