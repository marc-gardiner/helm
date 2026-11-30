"""Bug-hunt repros, lane A batch 3: check-fixtures.py's new-key checks and the mock-data/README.md they back.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-a.md.
Fixture edits are made on a copy of mock-data/ in a temporary folder; nothing is
written inside the repo.
"""

import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from helm_test_support import REPO, run_script  # noqa: E402

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

MOCK = REPO / "mock-data"
README = (MOCK / "README.md").read_text(encoding="utf-8")


class TestHB123(unittest.TestCase):
    @bughunt
    def test_a_performance_field_in_a_markdown_fixture_fails(self):  # HB-123: check_drop_fields reads only *.json
        with tempfile.TemporaryDirectory() as d:
            data = Path(d) / "mock-data"
            shutil.copytree(MOCK, data)
            code, out, err = run_script("check-fixtures", "--data", data)
            self.assertEqual(code, 0, out + err)  # control: the copy passes as it is
            lead = data / "leads" / "priya-raman.md"
            text = lead.read_text(encoding="utf-8")
            lead.write_text(text.replace("last_review_rating:", "performance: on a plan\nlast_review_rating:", 1),
                            encoding="utf-8")
            code, out, err = run_script("check-fixtures", "--data", data)
            self.assertEqual(code, 1, f"a `performance` field in leads/priya-raman.md passed the fixture check\n{out[-400:]}{err}")
            self.assertIn("performance", out)


class TestHB124(unittest.TestCase):
    @bughunt
    def test_readme_counts_match_the_fixtures(self):  # HB-124: README says 30 person ids and 4 releases
        people = json.loads((MOCK / "people" / "names.json").read_text(encoding="utf-8"))["people"]
        releases = json.loads((MOCK / "release" / "checklists.json").read_text(encoding="utf-8"))["releases"]
        stated_people = re.search(r"\| `people\.names` \| (\d+) person ids", README)
        stated_releases = re.search(r"\| `release/checklists\.json` \| .*? and (\d+) releases", README)
        self.assertIsNotNone(stated_people)
        self.assertIsNotNone(stated_releases)
        with self.subTest("people.names"):
            self.assertEqual(int(stated_people.group(1)), len(people), sorted(people))
        with self.subTest("release.checklists releases"):
            self.assertEqual(int(stated_releases.group(1)), len(releases), [r["version"] for r in releases])


if __name__ == "__main__":
    unittest.main()
