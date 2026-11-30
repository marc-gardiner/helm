"""Bug-hunt repros, lane A batch 1: the loader (load-source.py).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-a.md.
Every data file and config is built in a temporary folder; nothing is written
inside the repo.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from helm_test_support import load_script, run_script, toml_path, write_config  # noqa: E402

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

ls = load_script("load-source")


class TestHB106(unittest.TestCase):
    @bughunt
    def test_file_source_matching_two_files_is_refused_not_first_file(self):  # HB-106: load() reads files[0] silently
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "names-2026-08.json").write_text(json.dumps(
                {"people": {"old-hand": "Old Hand"}, "customers": []}), encoding="utf-8")
            (d / "names-2026-09.json").write_text(json.dumps(
                {"people": {"new-hire": "New Hire"}, "customers": []}), encoding="utf-8")
            cfg = write_config(d, {"people.names": f'{{ kind = "file", path = {toml_path(d / "names-*.json")} }}'})
            code, out, err = run_script("load-source", "people.names", "--config", cfg)
            self.assertEqual(code, 1, f"the loader read one of two files and said nothing\n{out}{err}")
            self.assertNotIn("Old Hand", out)
            self.assertIn("2", err)  # says how many files the pattern matched

            report = d / "r.md"
            report.write_text("# T\n\n- New Hire starts Monday.\n", encoding="utf-8")
            code, out, err = run_script("leak-check", report, "--config", cfg)
            self.assertNotEqual(code, 0, f"leak-check passed a report naming a person from the second file\n{out}{err}")


class TestHB107(unittest.TestCase):
    @bughunt
    def test_rename_wins_over_a_field_already_called_the_helm_name(self):  # HB-107: result depends on key order
        fields = {"team": "team_id"}  # Helm's `team` is the squad id; the real file also has a display-name `team`
        with tempfile.TemporaryDirectory() as d:
            for label, record in (("id first", {"team_id": "ledger", "team": "Ledger squad"}),
                                  ("name first", {"team": "Ledger squad", "team_id": "ledger"})):
                with self.subTest(label):
                    p = Path(d) / "org.json"
                    p.write_text(json.dumps({"squads": [record]}), encoding="utf-8")
                    cfg = {"sources": {"org": {"kind": "file", "path": str(p), "fields": fields}}}
                    data = ls.load("org", cfg)
                    self.assertEqual(data["squads"][0]["team"], "ledger", data)


if __name__ == "__main__":
    unittest.main()
