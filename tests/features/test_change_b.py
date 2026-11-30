"""Change B (plans/riva-todo-features.md): every source key has a sharing tier and a drop list.

docs/SOURCES.md gives each key a `Tier:` line (private / internal / shareable) and a
`Drop fields:` line. check-config.py reads them with load_source_meta() and fails with
E8 when one is missing or malformed. Also covers the `fields` map rule that a rename
may not move a dropped field out of the drop's way (E1).
Altered copies of SOURCES.md are written to a temporary folder only.
"""

import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "check-config.py"
SOURCES = (REPO / "docs" / "SOURCES.md").read_text(encoding="utf-8")
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)

spec = importlib.util.spec_from_file_location("check_config_b", SCRIPT)
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)


def check(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), "--quiet", "--config", "helm.config.example.toml", *args],
                       cwd=REPO, capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout + r.stderr


class TestSourceMeta(unittest.TestCase):
    def test_every_key_has_a_tier_and_a_drop_list(self):
        meta = cc.load_source_meta()
        self.assertEqual(set(meta), set(cc.load_source_keys()))
        for key, entry in meta.items():
            self.assertEqual(entry["errors"], [], key)
            self.assertIn(entry["tier"], cc.TIERS, key)
            self.assertIsInstance(entry["drop_fields"], list, key)

    def test_engineers_drop_performance(self):
        meta = cc.load_source_meta()
        self.assertEqual(meta["career.engineers"]["drop_fields"], ["performance"])
        self.assertEqual(meta["career.engineers"]["tier"], "private")

    def test_strictest_tier(self):
        self.assertEqual(cc.strictest_tier(["shareable", "internal"]), "internal")
        self.assertEqual(cc.strictest_tier(["internal", "private", "shareable"]), "private")
        self.assertIsNone(cc.strictest_tier([]))


class TestE8(unittest.TestCase):
    def run_with(self, sources_text):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "SOURCES.md"
            p.write_text(sources_text, encoding="utf-8")
            return check("--sources", str(p))

    def edit_okrs(self, old, new):
        # Change one line of the `okrs` section only.
        head, rest = SOURCES.split("### `okrs`", 1)
        section, tail = rest.split("\n### ", 1)
        self.assertIn(old, section)
        return head + "### `okrs`" + section.replace(old, new, 1) + "\n### " + tail

    def assert_one_e8(self, code, out, text):
        errors = [l for l in out.splitlines() if l.startswith("ERROR")]
        self.assertEqual(len(errors), 1, out)
        self.assertIn(f"ERROR [E8] docs/SOURCES.md key 'okrs': {text}", out)
        self.assertEqual(code, 1, out)

    def test_bad_tier(self):
        self.assert_one_e8(*self.run_with(self.edit_okrs("Tier: shareable", "Tier: public")),
                           "'Tier: public' is not one of")

    def test_missing_tier(self):
        self.assert_one_e8(*self.run_with(self.edit_okrs("Tier: shareable\n", "")), "no 'Tier:' line")

    def test_malformed_drop_fields(self):
        self.assert_one_e8(*self.run_with(self.edit_okrs("Drop fields: none", "Drop fields: owner_confidence")),
                           "'Drop fields: owner_confidence' is not `none`")

    def test_missing_drop_fields(self):
        self.assert_one_e8(*self.run_with(self.edit_okrs("Drop fields: none\n", "")), "no 'Drop fields:' line")

    def test_drop_list_parses(self):
        text = self.edit_okrs("Drop fields: none", "Drop fields: `owner_confidence`, `note`")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "SOURCES.md"
            p.write_text(text, encoding="utf-8")
            meta = cc.load_source_meta(p)
        self.assertEqual(meta["okrs"]["drop_fields"], ["owner_confidence", "note"])


class TestFieldsAwayFromDrop(unittest.TestCase):
    def test_renaming_a_dropped_field_away_is_e1(self):
        entry = '{ kind = "file", path = "mock-data/career/engineers.json", fields = { rating = "performance" } }'
        text, n = re.subn(r'^("career\.engineers"\s*=\s*).*$', lambda m: m.group(1) + entry, EXAMPLE,
                          flags=re.MULTILINE)
        self.assertEqual(n, 1)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "c.toml"
            p.write_text(text, encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), "--quiet", "--config", str(p)], cwd=REPO,
                               capture_output=True, text=True, encoding="utf-8", env=ENV)
        out = r.stdout + r.stderr
        self.assertIn("ERROR [E1] source 'career.engineers': 'fields' renames 'performance', a field "
                      "docs/SOURCES.md drops, to 'rating'", out)
        self.assertEqual(r.returncode, 1, out)


if __name__ == "__main__":
    unittest.main()
