"""E14 okr-review: scorecard numbers trace to a source line; OKR-retro prep.

Done when (plans/todo-list-features.md): scorecard numbers trace to a source line.
Each scorecard row in the sample report cites file:line, and that line holds the KR's
current value; every score passes claims-check.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, run_script, toml_path, write_config

BASELINE = REPO / "tests" / "baseline" / "okr-review-retro.md"


def result(*extra):
    code, out, err = run_script("okr-scorecard", "--json", *extra)
    assert code == 0, out + err
    return json.loads(out)


class TestScorecard(unittest.TestCase):
    def test_scores_follow_the_skill_rules(self):
        f = result()["facts"]
        self.assertEqual(f["okr.hold-krs"], "O2-KR1, O2-KR2, O2-KR3, O3-KR2")
        self.assertEqual(f["okr.O1-KR1.score"], 60)
        self.assertEqual(f["okr.O3-KR1.score"], 50)   # lower-is-better progress
        self.assertEqual(f["okr.O3-KR3.score"], -20)  # moved the wrong way
        self.assertEqual(f["okr.O2-KR2.score"], "breached")
        self.assertEqual(f["okr.O2-KR2.gap"], 3)

    def test_each_source_line_holds_the_current_value(self):
        for kr in result()["krs"]:
            path, line = kr["source"].rsplit(":", 1)
            text = (REPO / path).read_text(encoding="utf-8-sig").splitlines()[int(line) - 1]
            self.assertRegex(text, r'"current"\s*:\s*' + re.escape(str(kr["current"])), kr["id"])

    def test_a_record_source_field_wins(self):
        okrs = json.loads((REPO / "mock-data/okrs/okrs.json").read_text(encoding="utf-8-sig"))
        okrs["objectives"][0]["key_results"][0]["source"] = "okr-page:42"
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "okrs.json"
            p.write_text(json.dumps(okrs), encoding="utf-8")
            cfg = write_config(t, {"okrs": f"{{ kind = \"file\", path = {toml_path(p)} }}"})
            res = result("--config", cfg)
        self.assertEqual(res["facts"]["okr.O1-KR1.source"], "okr-page:42")


class TestSampleReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BASELINE.read_text(encoding="utf-8")

    def test_every_scorecard_row_cites_a_source_line(self):
        section = self.text.split("## Scorecard", 1)[1].split("\n## ", 1)[0]
        rows = [l for l in section.splitlines() if re.match(r"\| O\d-KR\d ", l)]
        self.assertEqual(len(rows), 8)
        for row in rows:
            self.assertRegex(row, r"\| [\w./-]+\.json:\d+ \|$", row[:12])

    def test_claims_check_passes_and_covers_every_source(self):
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)
        for kr in ("O1-KR1", "O1-KR2", "O2-KR1", "O2-KR2", "O2-KR3", "O3-KR1", "O3-KR2", "O3-KR3"):
            self.assertIn(f"OK         okr.{kr}.source", out)
            self.assertIn(f"OK         okr.{kr}.score", out)

    def test_retro_prep_section(self):
        self.assertIn("## OKR-retro prep", self.text)
        self.assertIn("Questions the retro must answer", self.text)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", BASELINE, "--dir", BASELINE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
