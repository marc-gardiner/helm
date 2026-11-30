"""ROADMAP item 9, manager README template: sections and prompts, plus a fictional example.

Done when: templates/manager-readme.md has the eight sections leads calibrate
against, each with prompts, and names no mock-data path (check-config E5);
docs/manager-readme-example.md fills the same sections for the mock department's
director, says it is fictional, and names no person or customer.
"""

import json
import re
import unittest

from helm_test_support import REPO, run_script

TEMPLATE = REPO / "templates" / "manager-readme.md"
EXAMPLE = REPO / "docs" / "manager-readme-example.md"
FEATURES = REPO / "docs" / "FEATURES.md"
SECTIONS = ["How I work", "What I expect from leads", "How decisions get made and escalated",
            "1:1s and feedback", "What to bring me, and when", "How I measure the department",
            "What I'm working on", "How to disagree with me"]
NAMES = json.loads((REPO / "mock-data" / "people" / "names.json").read_text(encoding="utf-8-sig"))


def heads(text):
    return re.findall(r"^## (.+)$", text, re.M)


class TestManagerReadme(unittest.TestCase):
    def test_template_sections_and_prompts(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertEqual(heads(text), SECTIONS)
        for part in text.split("\n## ")[1:]:
            self.assertIn("{", part, part[:40])  # every section has prompts or placeholders

    def test_template_passes_the_mock_path_check(self):
        self.assertIsNone(re.search(r"mock-data[/\\]", TEMPLATE.read_text(encoding="utf-8")))
        code, out, err = run_script("check-config", "--strict", "--quiet")
        self.assertEqual(code, 0, out + err)

    def test_example_is_filled_fictional_and_nameless(self):
        text = EXAMPLE.read_text(encoding="utf-8")
        self.assertEqual(heads(text), SECTIONS)
        self.assertIn("Fictional", text)
        self.assertNotIn("{", text)
        for name in list(NAMES.get("people", {}).values()) + list(NAMES.get("customers", [])):
            self.assertIsNone(re.search(rf"\b{re.escape(name.split()[0])}\b", text), name)

    def test_features_lists_it(self):
        self.assertIn("templates/manager-readme.md", FEATURES.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
