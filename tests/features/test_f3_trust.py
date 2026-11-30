"""F3, the report trust layer: claims-check.py and drift-check.py.

Done when (plans/todo-list-features.md): a test report with one wrong figure and
one contradicted fact fails both checks. tests/fixtures/reports/trust-bad.md is that
report; trust-ok.md is the same report with every figure right; history/ holds the
earlier reports drift-check compares against.
"""

import shutil
import tempfile
import unittest
from pathlib import Path

from helm_test_support import FIXTURES, REPO, load_script, run_script, toml_path, write_config

REPORTS = FIXTURES / "reports"
HISTORY = REPORTS / "history"
rp = load_script("report_parts")


class TestReportParts(unittest.TestCase):
    def test_header_and_figures_parse(self):
        parsed = rp.read_report(REPORTS / "trust-ok.md")
        self.assertEqual(parsed["config"], "example")
        self.assertEqual(parsed["as_of"], "2026-09-01")
        self.assertEqual(parsed["tier"], "internal")
        self.assertEqual(parsed["sources"][0], "org")
        self.assertEqual([f["fact_id"] for f in parsed["figures"]][:2],
                         ["org.engineering-headcount", "knowledge.bus-factor-1"])
        self.assertTrue(parsed["figures"][0]["check"].startswith("python scripts/"))

    def test_values_compare_numerically_or_as_text(self):
        self.assertTrue(rp.same_value("12", "12.0"))
        self.assertTrue(rp.same_value(" 32,000 ", "32000"))
        self.assertFalse(rp.same_value("12", "13"))
        self.assertTrue(rp.same_value("on-track", "on-track "))
        self.assertFalse(rp.same_value("on-track", "at-risk"))


class TestClaimsCheck(unittest.TestCase):
    def test_good_report_passes(self):
        code, out, err = run_script("claims-check", REPORTS / "trust-ok.md")
        self.assertEqual(code, 0, out + err)
        self.assertIn("3 ok, 0 wrong", out)
        self.assertIn("1 unchecked", out)

    def test_one_wrong_figure_fails(self):
        code, out, err = run_script("claims-check", REPORTS / "trust-bad.md")
        self.assertEqual(code, 1, out + err)
        self.assertIn("WRONG      org.engineering-headcount", out)
        self.assertIn("report says 28, the Check prints 27", out)
        self.assertIn("1 wrong", out)

    def test_check_outside_scripts_is_refused(self):
        bad = ["rm -rf ~/x", "python -c print(27)", "python scripts/../tests/fixtures/emit-engineers.py",
               "python scripts/no-such-script.py"]
        rows = "\n".join(f"| t.{i} | x | 27 | `org` | `{c}` |" for i, c in enumerate(bad))
        text = ("# T\n\nConfig: example · As of: 2026-09-01 · Tier: internal\nSources: `org`\n\n"
                "## Figures\n\n| Fact id | Figure | Value | Source | Check |\n|---|---|---|---|---|\n" + rows + "\n")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "r.md"
            p.write_text(text, encoding="utf-8")
            code, out, err = run_script("claims-check", p)
        self.assertEqual(code, 1, out + err)
        self.assertEqual(out.count("REFUSED"), len(bad), out)

    def test_checks_use_the_given_config(self):
        # Same report, but `org` now comes from a copy whose headcount is 28: the "wrong" figure is right.
        with tempfile.TemporaryDirectory() as t:
            org = Path(t) / "org.json"
            text = (REPO / "mock-data" / "org.json").read_text(encoding="utf-8")
            org.write_text(text.replace('"engineering_headcount": 27', '"engineering_headcount": 28'), encoding="utf-8")
            self.assertIn('"engineering_headcount": 28', org.read_text(encoding="utf-8"))
            cfg = write_config(t, {"org": f'{{ kind = "file", path = {toml_path(org)} }}'})
            code, out, err = run_script("claims-check", REPORTS / "trust-bad.md", "--config", cfg)
        self.assertEqual(code, 0, out + err)


class TestDriftCheck(unittest.TestCase):
    def test_good_report_has_no_contradiction(self):
        code, out, err = run_script("drift-check", REPORTS / "trust-ok.md", "--dir", HISTORY)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 contradiction(s), 1 change(s)", out)  # waste moved since the 2026-08-01 report
        self.assertIn("CHANGED        finops.monthly-waste", out)

    def test_contradicted_fact_fails(self):
        code, out, err = run_script("drift-check", REPORTS / "trust-bad.md", "--dir", HISTORY)
        self.assertEqual(code, 1, out + err)
        self.assertIn("CONTRADICTION  incidents.sev1-count: this report says 3", out)
        self.assertIn("2026-09-01-exec-brief.md says 2", out)
        self.assertIn("1 contradiction(s)", out)

    def test_strict_fails_on_a_change(self):
        code, out, err = run_script("drift-check", REPORTS / "trust-ok.md", "--dir", HISTORY, "--strict")
        self.assertEqual(code, 1, out + err)

    def test_default_folder_is_the_config_output_dir(self):
        with tempfile.TemporaryDirectory() as t:
            out_dir = Path(t) / "reports"
            shutil.copytree(HISTORY, out_dir)
            shutil.copy(REPORTS / "trust-bad.md", out_dir / "today.md")  # the report itself is skipped
            cfg = write_config(t, output_dir=out_dir.as_posix())
            code, out, err = run_script("drift-check", out_dir / "today.md", "--config", cfg)
        self.assertEqual(code, 1, out + err)
        self.assertIn("1 contradiction(s)", out)

    def test_a_later_report_is_not_compared(self):
        with tempfile.TemporaryDirectory() as t:
            later = (HISTORY / "2026-09-01-exec-brief.md").read_text(encoding="utf-8").replace(
                "As of: 2026-09-01", "As of: 2026-10-01")
            (Path(t) / "later.md").write_text(later, encoding="utf-8")
            code, out, err = run_script("drift-check", REPORTS / "trust-bad.md", "--dir", t)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
