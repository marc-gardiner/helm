"""E18 vendor-renewals: AI tool adoption — seats vs evidence of use, SDLC-stage map.

Done when (plans/riva-todo-features.md): the report states which tools have no usage
data instead of guessing. The planted TestForge has no usage block.
"""

import json
import re
import tempfile
import unittest

from helm_test_support import REPO, run_script, write_config

BASELINE = REPO / "tests" / "baseline" / "vendor-renewals-ai.md"


def result(*extra):
    code, out, err = run_script("ai-adoption", "--json", *extra)
    assert code == 0, out + err
    return json.loads(out)


class TestScript(unittest.TestCase):
    def test_testforge_is_no_usage_data_and_out_of_the_totals(self):
        res = result()
        f = res["facts"]
        self.assertEqual(f["ai.no-usage-data"], "TestForge")
        self.assertEqual(f["ai.testforge.use-pct"], "no usage data")
        self.assertEqual(f["ai.testforge.idle-seats"], "no usage data")
        self.assertEqual(f["ai.seats-with-data"], 27 + 12 + 5)
        self.assertEqual(f["ai.idle-seats"], (27 - 21) + (12 - 4) + 0)

    def test_stage_map(self):
        stages = {s["stage"]: s["coverage"] for s in result()["stages"]}
        self.assertEqual(stages["testing"], "seats, no usage data")
        self.assertEqual(stages["coding"], "evidence of use")
        self.assertEqual(stages["release"], "no tool")

    def test_none_source_says_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"tools.ai-adoption": '{ kind = "none" }'})
            code, out, err = run_script("ai-adoption", "--config", cfg, "--fact", "ai.no-usage-data")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.strip(), "no data for tools.ai-adoption")


class TestSampleReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BASELINE.read_text(encoding="utf-8")

    def test_states_no_usage_data_and_does_not_guess(self):
        row = next(l for l in self.text.splitlines() if l.startswith("| TestForge |"))
        self.assertIn("no usage data", row)
        self.assertNotRegex(row, r"\|\s*\d+\s*%?\s*\|\s*\d+\s*\|\s*(well used|under-used)")
        cells = [c.strip() for c in row.strip("|").split("|")]
        self.assertFalse(any(re.fullmatch(r"\d+", c) for c in cells[2:5]), cells)  # no active / use % / idle figure
        self.assertNotRegex(self.text, r"TestForge[^\n|;]*\d+%")  # no use % stated for it

    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("OK         ai.no-usage-data = TestForge", out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", BASELINE, "--dir", BASELINE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
