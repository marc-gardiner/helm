"""Bug-hunt repros, lane A batch 3: check-config (E1 `fields`, E8, E9, E7) and the SOURCES.md it reads.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-a.md.
Every config, SOURCES.md copy and data file is built in a temporary folder; nothing is
written inside the repo (HB-122 checks a config path inside the repo without creating it).
"""

import json
import os
import re
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from helm_test_support import REPO, config_text, load_script, run_script, toml_path, write_config  # noqa: E402

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

ls = load_script("load-source")
cc = ls.cc
SOURCES = (REPO / "docs" / "SOURCES.md").read_text(encoding="utf-8")


def make_link(link, target):
    """A folder link (symlink, or on Windows a junction, which needs no admin right). False if neither works."""
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        try:
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
            return True
        except (ImportError, OSError):
            pass
    return False


class TestHB118(unittest.TestCase):
    @bughunt
    def test_a_key_defined_twice_in_sources_md_is_an_error_not_the_last_copy(self):  # HB-118: load_source_meta lets a later section overwrite
        section = re.search(r"### `career\.engineers`\n.*?(?=\n### )", SOURCES, re.S).group(0)
        # a copy-paste of the section whose Tier and Drop fields were edited for a new key, heading not renamed
        copy = section.replace("Tier: private", "Tier: internal").replace("Drop fields: `performance`", "Drop fields: none")
        with tempfile.TemporaryDirectory() as d:
            doc = Path(d) / "SOURCES.md"
            doc.write_text(SOURCES.replace(section, section + "\n\n" + copy), encoding="utf-8")
            code, out, err = run_script("check-config", "--sources", doc, "--strict", "--quiet")
            self.assertEqual(code, 1, f"check-config passed a SOURCES.md that defines career.engineers twice\n{out}{err}")
            self.assertIn("career.engineers", out)
            try:
                data = ls.load("career.engineers", str(REPO / "helm.config.example.toml"), sources_doc=doc)
            except ls.SourceError:
                return  # refusing is correct too
            self.assertNotIn("performance", json.dumps(data), "the loader passed performance on the copy's 'Drop fields: none'")


class TestHB119(unittest.TestCase):
    @bughunt
    def test_two_helm_names_for_one_source_field_both_arrive(self):  # HB-119: apply_fields' reverse map keeps only the last Helm name
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            f = d / "ownership.json"
            f.write_text(json.dumps({"systems": [{"system": "ledger-core", "team": "ledger", "criticality": "critical",
                                                  "holders": ["priya-raman"], "secondary": [], "bus_factor": 1}]}),
                         encoding="utf-8")
            fields = '{ id = "system", squad = "team", owning_team = "team", primary = "holders" }'
            cfg = write_config(d, {"knowledge.ownership": f'{{ kind = "file", path = {toml_path(f)}, fields = {fields} }}'},
                               output_dir=d.as_posix())
            code, out, err = run_script("check-config", "--config", cfg, "--strict", "--quiet")
            self.assertEqual(code, 0, out + err)  # a valid config: check-config accepts it
            system = ls.load("knowledge.ownership", str(cfg))["systems"][0]
            self.assertEqual(system.get("squad"), "ledger", f"Helm's 'squad' is missing: {system}")
            self.assertEqual(system.get("owning_team"), "ledger", system)


class TestHB120(unittest.TestCase):
    @bughunt
    def test_a_link_inside_mock_data_to_real_data_is_not_test_data(self):  # HB-120: is_test_path compares paths without following links
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            base, real = d / "helm", d / "riva-workspace" / "exports"
            (base / "mock-data").mkdir(parents=True)
            real.mkdir(parents=True)
            (real / "tickets.json").write_text('{"tickets": []}', encoding="utf-8")
            if not make_link(base / "mock-data" / "riva", real):
                self.skipTest("can't make a folder link here")
            self.assertTrue((base / "mock-data" / "riva" / "tickets.json").is_file())
            self.assertFalse(cc.is_test_path("mock-data/riva/tickets.json", base=base),
                             "a path through a link to a folder outside the repo counted as mock data, so E9 is quiet")


class TestHB121(unittest.TestCase):
    @bughunt
    def test_a_context_file_outside_the_repo_makes_the_config_real(self):  # HB-121: real_data_reasons never looks at `context`
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            ctx = d / "riva-team-context.md"
            ctx.write_text("# Riva teams\n\nPayments: Rosa Real (lead), Sam Real.\n", encoding="utf-8")
            text = config_text()
            self.assertIn("context = []", text)
            cfg = d / "config.toml"
            cfg.write_text(text.replace("context = []", f"context = [{toml_path(ctx)}]"), encoding="utf-8")
            code, out, err = run_script("check-config", "--config", cfg, "--quiet")
            self.assertEqual(code, 1, f"a config that reads a real context file may write reports into .untracked/\n{out}{err}")
            self.assertIn("[E9]", out)


class TestHB122(unittest.TestCase):
    @bughunt
    def test_a_real_config_inside_the_repo_that_git_does_not_ignore_fails(self):  # HB-122: E7 checks only helm.config.local.toml
        with tempfile.TemporaryDirectory() as d:
            text = config_text({"work.tickets": '{ kind = "command", run = "riva-jira tickets --json", '
                                                'notes = "Read-only Jira export" }'},
                               output_dir=Path(d).as_posix())
            inside = REPO / "riva.config.toml"  # never created: the checker is handed the parsed text
            self.assertFalse(inside.exists())
            self.assertIs(cc.git_ignored(inside), False, "the test needs a path git does not ignore")

            def errors_for(path):
                ch = cc.Checker(path)
                ch.load = lambda: setattr(ch, "config", tomllib.loads(text)) or True
                ch.run()
                return ch.errors

            self.assertEqual(errors_for(Path(d) / "riva.config.toml"), [])  # control: the same config outside the repo
            errors = errors_for(inside)
            self.assertTrue(errors, "a config that reads real data sits in the repo where `git add .` commits it, "
                                    "and check-config says nothing")


if __name__ == "__main__":
    unittest.main()
