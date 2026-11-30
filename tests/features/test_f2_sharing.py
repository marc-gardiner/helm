"""F2, sharing tiers: share-check.py and leak-check.py.

Done when (plans/todo-list-features.md): a report built from a private source fails
the share step; a test fixture with a planted name is caught. Names come from a
test-only people.names (tests/fixtures/people-names.json) through a test config.
"""

import tempfile
import unittest
from pathlib import Path

from helm_test_support import FIXTURES, load_script, run_script, toml_path, write_config

REPORTS = FIXTURES / "reports"
LEAK_SOURCES = {
    "people.names": f'{{ kind = "file", path = {toml_path(FIXTURES / "people-names.json")} }}',
    "checks.leak": '{ kind = "command", run = "python scripts/leak-check.py", notes = "names of people and customers" }',
}
lc = load_script("leak-check")


class SharingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = write_config(self.tmp.name, LEAK_SOURCES)

    def tearDown(self):
        self.tmp.cleanup()

    def share(self, report, audience="leads", cfg=None):
        """share-check with a temp config; the report (copied when it is a fixture) names
        that config, as a report built with it would (a mismatch fails, HB-114)."""
        cfg = cfg or self.cfg
        report = Path(report)
        if report.parent != Path(self.tmp.name):
            report = self.report(report.read_text(encoding="utf-8"), name=report.name)
        report.write_text(report.read_text(encoding="utf-8").replace(
            "Config: example", f"Config: {Path(cfg).as_posix()}"), encoding="utf-8")
        return run_script("share-check", report, "--share", audience, "--config", cfg)

    def report(self, text, name="r.md"):
        p = Path(self.tmp.name) / name
        p.write_text(text, encoding="utf-8")
        return p


class TestLeakCheck(SharingTest):
    def test_planted_names_are_caught(self):
        code, out, err = run_script("leak-check", REPORTS / "leak-planted.md", "--config", self.cfg)
        self.assertEqual(code, 1, out + err)
        self.assertIn("PRIYA RAMAN (person priya-raman)", out)  # case-insensitive
        self.assertIn("Rosa Iglesias (person rosa-iglesias)", out)  # first + last of a three-part name
        self.assertIn("Northwind Traders (customer)", out)
        self.assertIn("devi-menon (person devi-menon)", out)  # an id spells the name
        self.assertIn("4 name(s) found", out)
        self.assertNotIn("Priyanka", out)

    def test_clean_report_passes(self):
        code, out, err = run_script("leak-check", REPORTS / "share-ok.md", "--config", self.cfg)
        self.assertEqual(code, 0, out + err)

    def test_hits_carry_line_numbers(self):
        names = {"people": {"bella-cruz": "Bella Cruz"}, "customers": []}
        self.assertEqual(lc.find_leaks("x\nask bella  cruz\n", names), [(2, "bella  cruz", "person bella-cruz")])

    def test_no_names_data_fails_closed(self):
        cfg = write_config(self.tmp.name, {**LEAK_SOURCES, "people.names": '{ kind = "none" }'}, name="none.toml")
        code, out, err = run_script("leak-check", REPORTS / "share-ok.md", "--config", cfg)
        self.assertEqual(code, 2, out + err)
        self.assertIn("no data for people.names", out)


class TestShareCheck(SharingTest):
    def test_clean_internal_report_is_safe_for_both_audiences(self):
        for audience in ("leads", "manager"):
            code, out, err = self.share(REPORTS / "share-ok.md", audience)
            self.assertEqual(code, 0, out + err)
            self.assertIn(f"safe to share with the {audience}", out)

    def test_report_from_a_private_source_fails(self):
        code, out, err = self.share(REPORTS / "share-private.md")
        self.assertEqual(code, 1, out + err)
        self.assertIn("FAIL  the header tier is private", out)
        self.assertIn("FAIL  source `career.retention-signals` is private", out)

    def test_private_source_fails_even_when_the_header_understates_it(self):
        text = (REPORTS / "share-private.md").read_text(encoding="utf-8").replace("Tier: private", "Tier: internal")
        code, out, err = self.share(self.report(text))
        self.assertEqual(code, 1, out + err)
        self.assertIn("source `career.retention-signals` is private", out)
        self.assertIn("the header says internal, but its sources are private", out)

    def test_header_tier_below_its_sources_fails(self):
        text = (REPORTS / "share-ok.md").read_text(encoding="utf-8").replace("Tier: internal", "Tier: shareable")
        code, out, err = self.share(self.report(text))
        self.assertEqual(code, 1, out + err)
        self.assertIn("the header says shareable, but its sources are internal", out)

    def test_planted_name_fails_the_share(self):
        code, out, err = self.share(REPORTS / "leak-planted.md")
        self.assertEqual(code, 1, out + err)
        self.assertIn("FAIL  leak check", out)
        self.assertIn("Northwind Traders (customer)", out)

    def test_missing_tier_or_sources_fails(self):
        code, out, err = self.share(self.report("# T\n\nConfig: example · As of: 2026-09-01\n\n## Summary\n- x\n"))
        self.assertEqual(code, 1, out + err)
        self.assertIn("no 'Tier:'", out)
        self.assertIn("no 'Sources:' keys", out)

    def test_report_built_with_another_config_fails(self):
        for header in ("Config: example", "Config: local", "Config: elsewhere/real.toml", ""):
            with self.subTest(header=header or "no Config line"):
                text = (REPORTS / "share-ok.md").read_text(encoding="utf-8").replace("Config: example", header)
                p = self.report(text, name="other.md")
                code, out, err = run_script("share-check", p, "--share", "leads", "--config", self.cfg)
                self.assertEqual(code, 1, out + err)
                self.assertIn("Config:" if not header else "the report was built with config", out)

    def test_no_leak_check_configured_fails(self):
        cfg = write_config(self.tmp.name, {"people.names": LEAK_SOURCES["people.names"]}, name="noleak.toml")
        text = cfg.read_text(encoding="utf-8")
        kept = [l for l in text.splitlines() if not l.startswith('"checks.leak"')]
        cfg.write_text("\n".join(kept) + "\n", encoding="utf-8")
        code, out, err = self.share(REPORTS / "share-ok.md", cfg=cfg)
        self.assertEqual(code, 1, out + err)
        self.assertIn("checks.leak is missing from the config", out)

    def test_leak_command_with_a_write_word_is_refused(self):
        cfg = write_config(self.tmp.name, {**LEAK_SOURCES, "checks.leak": '{ kind = "command", run = "leakbot scan --delete-after" }'},
                           name="write.toml")
        code, out, err = self.share(REPORTS / "share-ok.md", cfg=cfg)
        self.assertEqual(code, 1, out + err)
        self.assertIn("refused: command contains a write word 'delete'", out)


if __name__ == "__main__":
    unittest.main()
