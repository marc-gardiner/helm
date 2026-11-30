"""tests/test_equivalence.py allows widening by keys the plan adds (PLAN_KEYS).

Keys defined in docs/SOURCES.md that did not exist at commit 57efcc6 come from
plans/riva-todo-features.md, so a skill that starts reading one is a deliberate
widening. Dropping an input, or widening by an old key, must still fail. Runs the
equivalence test on a copy of the skills and mock data in a temporary folder.
"""

import contextlib
import importlib.util
import io
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO

NEW_KEY = """
### `zz.plan-test`

Mock: `mock-data/zz/plan-test.json`
Tier: internal
Drop fields: none

A key that did not exist at 57efcc6 (test only).
"""


def git_show(ref, path):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else None


def base_skills(ref):
    r = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, ".claude/skills"],
                       cwd=REPO, capture_output=True, text=True)
    return sorted(p for p in r.stdout.split() if p.endswith("/SKILL.md"))


class TestPlanKeys(unittest.TestCase):
    def run_equivalence(self, edit_skill=None, extra_key=True):
        spec = importlib.util.spec_from_file_location("te_plan_keys", REPO / "tests" / "test_equivalence.py")
        te = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(te)
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            shutil.copytree(REPO / "mock-data", root / "mock-data")
            shutil.copytree(REPO / ".claude" / "skills", root / ".claude" / "skills")
            (root / "mock-data" / "zz").mkdir()
            (root / "mock-data" / "zz" / "plan-test.json").write_text("{}", encoding="utf-8")
            sources = (REPO / "docs" / "SOURCES.md").read_text(encoding="utf-8")
            (root / "SOURCES.md").write_text(sources + (NEW_KEY if extra_key else ""), encoding="utf-8")
            cfg = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
            cfg = cfg.replace('path = "mock-data/', f'path = "{root.as_posix()}/mock-data/')
            cfg += f'"zz.plan-test" = {{ kind = "file", path = "{root.as_posix()}/mock-data/zz/plan-test.json" }}\n'
            (root / "config.toml").write_text(cfg, encoding="utf-8")
            if edit_skill:
                f = root / ".claude" / "skills" / "knowledge-map" / "SKILL.md"
                f.write_text(edit_skill(f.read_text(encoding="utf-8")), encoding="utf-8")
            te.REPO, te.git_show, te.base_skills = root, git_show, base_skills
            te.cc.SOURCES_DOC = root / "SOURCES.md"
            te.cc.SKILLS_DIR = root / ".claude" / "skills"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = te.main(["--config", str(root / "config.toml")])
            return code, buf.getvalue()

    @staticmethod
    def add_bullet(key):
        def edit(text):
            marker = "## Data it reads\n"
            assert marker in text
            return text.replace(marker, marker + f"\n- `{key}` — test input\n", 1)
        return edit

    def test_unchanged_copy_matches(self):
        code, out = self.run_equivalence()
        self.assertEqual(code, 0, out)

    def test_reading_a_plan_key_is_allowed(self):
        code, out = self.run_equivalence(self.add_bullet("zz.plan-test"))
        self.assertEqual(code, 0, out)
        # knowledge-map may read other plan keys too (E7 reads org.ownership-claims).
        self.assertRegex(out, r"knowledge-map .*\(\+ plan keys: [^)]*zz\.plan-test")

    def test_reading_an_old_key_is_still_a_widening(self):
        code, out = self.run_equivalence(self.add_bullet("vendors.vendors"))
        self.assertEqual(code, 1, out)
        self.assertIn("widened: mock-data/vendors/vendors.json", out)

    def test_dropping_an_input_still_fails(self):
        def drop_engineers(text):
            lines = [l for l in text.splitlines(keepends=True) if not l.startswith("- `career.engineers`")]
            self.assertEqual(len(lines), len(text.splitlines(keepends=True)) - 1)
            return "".join(lines)
        code, out = self.run_equivalence(drop_engineers)
        self.assertEqual(code, 1, out)
        self.assertIn("dropped: mock-data/career/engineers.json", out)


if __name__ == "__main__":
    unittest.main()
