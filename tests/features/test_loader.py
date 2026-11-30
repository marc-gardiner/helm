"""The source loader (scripts/load-source.py): `fields` renames and `Drop fields` drops.

Proves: a fields map renames at any depth; `performance` is dropped from
career.engineers at any depth; a JSON file with a byte-order mark loads; `none`
prints {"none": true}; a command with a write word is refused.
"""

import json
import tempfile
import unittest
from pathlib import Path

from helm_test_support import FIXTURES, REPO, load_script, run_script, toml_path, write_config

ls = load_script("load-source")


class TestRenameAndDrop(unittest.TestCase):
    def test_apply_fields_renames_at_any_depth(self):
        data = {"system": "a", "teams": [{"system": "b", "deep": {"system": "c", "other": 1}}]}
        out = ls.apply_fields(data, {"id": "system"})
        self.assertEqual(out, {"id": "a", "teams": [{"id": "b", "deep": {"id": "c", "other": 1}}]})

    def test_drop_removes_at_any_depth(self):
        data = {"performance": 1, "a": [{"performance": 2, "b": {"performance": 3, "keep": 4}}]}
        self.assertEqual(ls.drop(data, ["performance"]), {"a": [{"b": {"keep": 4}}]})

    def test_fields_map_config_reads_other_names(self):
        data = ls.load("knowledge.ownership", str(REPO / "tests" / "configs" / "fields-map.toml"))
        first = data["systems"][0]
        self.assertEqual(first["id"], "payment-intents-api")
        self.assertEqual(first["squad"], "ledger")
        self.assertEqual(first["primary"], ["priya-raman"])
        self.assertNotIn("system", first)
        self.assertNotIn("holders", first)

    def test_performance_is_dropped_from_engineers(self):
        fixture = FIXTURES / "engineers-with-performance.json"
        self.assertIn('"performance"', fixture.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"career.engineers": f'{{ kind = "file", path = {toml_path(fixture)} }}'})
            code, out, err = run_script("load-source", "career.engineers", "--config", cfg)
        self.assertEqual(code, 0, err)
        self.assertNotIn('"performance"', out)
        data = json.loads(out)
        self.assertEqual(data["engineers"][0]["history"][0]["level"], "E3")

    def test_a_rename_cannot_smuggle_a_dropped_field(self):
        data = {"engineers": [{"id": "x", "performance": "top"}]}
        self.assertEqual(ls.clean(data, {"rating": "performance"}, ["performance"]),
                         {"engineers": [{"id": "x"}]})

    def test_real_engineers_never_carry_performance(self):
        data = ls.load("career.engineers", str(REPO / "helm.config.example.toml"))
        for e in data["engineers"]:
            self.assertNotIn("performance", e, e["id"])
        self.assertNotIn('"performance":', json.dumps(data))


class TestKinds(unittest.TestCase):
    def test_bom_prefixed_json_loads(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "org.json"
            f.write_bytes(b"\xef\xbb\xbf" + json.dumps({"department": "Test"}).encode("utf-8"))
            cfg = write_config(t, {"org": f'{{ kind = "file", path = {toml_path(f)} }}'})
            code, out, err = run_script("load-source", "org", "--config", cfg, "--get", "department")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.strip(), "Test")

    def test_none_prints_none(self):
        code, out, err = run_script("load-source", "career.retention-signals",
                                    "--config", REPO / "tests" / "configs" / "partial.toml")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out), {"none": True})

    def test_command_with_write_word_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"hiring.pipeline": '{ kind = "command", run = "gh issue create --title x", notes = "n" }'})
            code, out, err = run_script("load-source", "hiring.pipeline", "--config", cfg)
            with self.assertRaises(ls.SourceError):
                ls.load("hiring.pipeline", str(cfg))
        self.assertEqual(code, 1)
        self.assertIn("refused: command contains a write word 'create'", err)
        self.assertEqual(out, "")

    def test_read_only_command_json_is_renamed_and_dropped(self):
        entry = ('{ kind = "command", run = "python tests/fixtures/emit-engineers.py", notes = "n", '
                 'fields = { id = "person" } }')
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"career.engineers": entry})
            data = ls.load("career.engineers", str(cfg))
        self.assertEqual(data, {"engineers": [{"id": "devi-menon", "squad": "ledger"}]})

    def test_markdown_glob_lists_files_and_drops(self):
        data = ls.load("leads.profiles", str(REPO / "helm.config.example.toml"))
        self.assertTrue(data["files"])
        self.assertEqual(data["drop_fields"], [])
        self.assertIn("note", data)

    def test_missing_key_is_none(self):
        self.assertEqual(ls.load("no.such-key", {"sources": {}})["none"], True)


if __name__ == "__main__":
    unittest.main()
