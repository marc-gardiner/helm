"""Bug-hunt repros, lane A batch 1: the sharing gate (share-check.py, leak-check.py, report_parts.py).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-a.md.
Every report, names file and config is built in a temporary folder; nothing is
written inside the repo.
"""

import json
import os
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from helm_test_support import FIXTURES, run_script, toml_path, write_config  # noqa: E402

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

NAMES = FIXTURES / "people-names.json"  # test-only people.names: Priya Raman, Tomás Guerrero, ...
LEAK = {
    "people.names": f'{{ kind = "file", path = {toml_path(NAMES)} }}',
    "checks.leak": '{ kind = "command", run = "python scripts/leak-check.py", notes = "names" }',
}
HEADER = "# Leads note\n\nConfig: example · As of: 2026-09-01 · Tier: internal\n"


class GateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.cfg = write_config(self.tmp, LEAK)

    def tearDown(self):
        self._tmp.cleanup()

    def report(self, text, name="r.md", encoding="utf-8"):
        p = self.tmp / name
        p.write_bytes(text.encode(encoding))
        return p

    def names_config(self, data, name):
        p = self.tmp / f"{name}.json"
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return write_config(self.tmp, {**LEAK, "people.names": f'{{ kind = "file", path = {toml_path(p)} }}'},
                            name=f"{name}.toml")

    def share(self, report, cfg=None):
        cfg = cfg or self.cfg
        # The report names the config it is checked with, so it fails only for the
        # fault under test, not because its config differs (HB-114).
        text = Path(report).read_text(encoding="utf-8")
        Path(report).write_text(text.replace("Config: example", f"Config: {Path(cfg).as_posix()}"), encoding="utf-8")
        return run_script("share-check", report, "--share", "leads", "--config", cfg)

    def leak(self, report, cfg=None):
        return run_script("leak-check", report, "--config", cfg or self.cfg)


class TestHB100(GateTest):
    def test_private_key_on_a_wrapped_sources_line_fails_the_share(self):  # HB-100: keys after the first Sources line are never read
        text = HEADER + "Sources: `okrs`, `metrics.dora`,\n  `people.one-on-ones`\n\n## Summary\n- The squad is steady.\n"
        code, out, err = self.share(self.report(text))
        self.assertEqual(code, 1, out + err)
        self.assertIn("people.one-on-ones", out)

    def test_private_key_on_a_second_sources_line_fails_the_share(self):  # HB-100: a second Sources: line is ignored
        text = HEADER + "Sources: `okrs`\nSources: `people.one-on-ones`\n\n## Summary\n- The squad is steady.\n"
        code, out, err = self.share(self.report(text))
        self.assertEqual(code, 1, out + err)
        self.assertIn("people.one-on-ones", out)


class TestHB101(GateTest):
    def test_name_split_across_a_line_break_is_caught(self):  # HB-101: leak-check matches one line at a time
        text = HEADER + "Sources: `okrs`\n\n## Summary\n- The contract freeze is with Priya\n  Raman, due Friday.\n"
        r = self.report(text)
        code, out, err = self.leak(r)
        self.assertEqual(code, 1, out + err)
        self.assertIn("person priya-raman", out)
        code, out, err = self.share(r)
        self.assertEqual(code, 1, out + err)


class TestHB102(GateTest):
    def test_decomposed_accent_is_caught(self):  # HB-102: NFD "Tomás" is not the NFC "Tomás" in people.names
        text = HEADER + "Sources: `okrs`\n\n## Summary\n- " + unicodedata.normalize("NFD", "Tomás Guerrero") + " owns it.\n"
        code, out, err = self.leak(self.report(text))
        self.assertEqual(code, 1, out + err)
        self.assertIn("person tomas-guerrero", out)

    def test_name_without_its_accent_is_caught(self):  # HB-102: "Tomas Guerrero" spells the same person
        text = HEADER + "Sources: `okrs`\n\n## Summary\n- Tomas Guerrero owns it.\n"
        code, out, err = self.leak(self.report(text))
        self.assertEqual(code, 1, out + err)
        self.assertIn("person tomas-guerrero", out)

    def test_curly_apostrophe_is_caught(self):  # HB-102: O’Neill (typographic apostrophe) vs O'Neill in people.names
        cfg = self.names_config({"people": {"sean-oneill": "Sean O'Neill"}, "customers": []}, "apos")
        text = HEADER + "Sources: `okrs`\n\n## Summary\n- Sean O’Neill owns it.\n"
        code, out, err = self.leak(self.report(text), cfg)
        self.assertEqual(code, 1, out + err)
        self.assertIn("person sean-oneill", out)


class TestHB103(GateTest):
    TEXT = HEADER + "Sources: `okrs`\n\n## Summary\n- Priya Raman (priya-raman) owns it.\n"

    def test_names_it_cannot_read_never_pass(self):  # HB-103: person records with no readable name are skipped silently
        for label, data in (
            ("records", {"people": {"priya-raman": {"name": "Priya Raman"}}, "customers": ["Northwind Traders"]}),
            ("otherkey", {"people": [{"id": "priya-raman", "display_name": "Priya Raman"}], "customers": ["Northwind Traders"]}),
        ):
            with self.subTest(label):
                code, out, err = self.leak(self.report(self.TEXT), self.names_config(data, label))
                self.assertNotEqual(code, 0, f"{label}: leak-check passed a report naming Priya Raman\n{out}{err}")
                self.assertNotIn("Traceback", out + err)

    def test_a_list_of_names_is_a_message_not_a_traceback(self):  # HB-103: a top-level JSON list crashes on names.get
        cfg = self.names_config([{"id": "priya-raman", "name": "Priya Raman"}], "toplist")
        code, out, err = self.leak(self.report(self.TEXT), cfg)
        self.assertNotIn("Traceback", out + err)
        self.assertIn(code, (1, 2), out + err)
        self.assertTrue(out.strip(), "leak-check printed nothing on stdout")


class TestHB104(GateTest):
    def test_private_key_in_the_figures_source_column_fails_the_share(self):  # HB-104: only the header Sources line is read
        text = (HEADER + "Sources: `okrs`\n\n## Summary\n- 4 open topics.\n\n## Figures\n\n"
                "| Fact id | Figure | Value | Source | Check |\n|---|---|---|---|---|\n"
                "| oneonone.topics | open 1:1 topics | 4 | `people.one-on-ones` | |\n")
        code, out, err = self.share(self.report(text))
        self.assertEqual(code, 1, out + err)
        self.assertIn("people.one-on-ones", out)


class TestHB105(GateTest):
    def test_non_utf8_report_is_a_message_not_a_traceback(self):  # HB-105: read_report raises UnicodeDecodeError
        r = self.report(HEADER + "Sources: `okrs`\n\n## Summary\n- café\n", encoding="cp1252")
        for script, args in (("share-check", ("--share", "leads", "--config", self.cfg)),
                             ("claims-check", ("--config", self.cfg)),
                             ("drift-check", ("--dir", self.tmp))):
            with self.subTest(script):
                code, out, err = run_script(script, r, *args)
                self.assertNotIn("Traceback", out + err)
                self.assertEqual(code, 1, out + err)
                self.assertIn("UTF-8", out + err)


FIGURES_ROW_CHECK = "`python scripts/load-source.py career.engineers --count engineers`"


class TestHB116(GateTest):
    @bughunt
    def test_a_figures_table_without_a_source_column_fails_the_share(self):  # HB-116: only a column headed exactly 'Source' is read
        tables = {
            "Source column headed 'Sources'": (
                "| Fact id | Figure | Value | Sources | Check |\n|---|---|---|---|---|\n"
                f"| eng.count | engineers | 23 | `career.engineers` | {FIGURES_ROW_CHECK} |\n"),
            "no Source column; the Check reads career.engineers": (
                "| Fact id | Figure | Value | Check |\n|---|---|---|---|\n"
                f"| eng.count | engineers | 23 | {FIGURES_ROW_CHECK} |\n"),
        }
        for name, table in tables.items():
            with self.subTest(name):
                text = HEADER + "Sources: `okrs`\n\n## Summary\n- 23 engineers.\n\n## Figures\n\n" + table
                code, out, err = self.share(self.report(text, name="hb116.md"))
                self.assertEqual(code, 1, f"a figure from private career.engineers passed the share\n{out}{err}")


class TestHB117(GateTest):
    @bughunt
    def test_a_key_without_backticks_on_the_sources_line_still_counts(self):  # HB-117: BACKTICK.findall drops bare keys
        for line in ("Sources: `okrs`, people.one-on-ones",
                     "Sources: `okrs`, people.one-on-ones, `metrics.dora`",
                     "Sources: `okrs` and people.one-on-ones"):
            with self.subTest(line):
                text = HEADER + line + "\n\n## Summary\n- The squad is steady.\n"
                code, out, err = self.share(self.report(text, name="hb117.md"))
                self.assertEqual(code, 1, f"a private key without backticks passed the share\n{out}{err}")
                self.assertIn("people.one-on-ones", out)


if __name__ == "__main__":
    unittest.main()
