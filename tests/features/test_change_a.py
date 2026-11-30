"""Change A (plans/todo-list-features.md): reports from real data go outside the repo.

check-config.py fails with E9 when a config that reads real data has its output_dir
inside the repo, even when that folder is git-ignored. Real = the file is named
helm.config.local.toml, or a command/mcp source (other than Helm's own
`python scripts/...` checks), or a file/glob/docs path outside mock-data/ and tests/.
Configs are written to a temporary folder; nothing is written inside the repo.
"""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "check-config.py"
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)
OUTSIDE = 'output_dir = "~/.helm-test-output/"'


def check(path):
    r = subprocess.run([sys.executable, str(SCRIPT), "--quiet", "--config", str(path)],
                       cwd=REPO, capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout + r.stderr


def config(key=None, entry=None, outside=False):
    s = EXAMPLE
    if key:
        pat = re.compile(r'^("' + re.escape(key) + r'"\s*=\s*).*$', re.MULTILINE)
        s, n = pat.subn(lambda m: m.group(1) + entry, s)
        assert n == 1, key
    if outside:
        s = s.replace('output_dir = ".untracked/"', OUTSIDE)
    return s


class TestRealOutputDir(unittest.TestCase):
    def run_config(self, text, name="c.toml"):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / name
            p.write_text(text, encoding="utf-8")
            return check(p)

    def test_example_config_is_not_real(self):
        code, out = check(REPO / "helm.config.example.toml")
        self.assertNotIn("[E9]", out, out)
        self.assertEqual(code, 0, out)

    def test_local_config_name_is_real(self):
        code, out = self.run_config(config(), name="helm.config.local.toml")
        self.assertIn("ERROR [E9] output_dir .untracked/ is inside the repo", out, out)
        self.assertIn("it is helm.config.local.toml", out, out)
        self.assertEqual(code, 1, out)

    def test_local_config_with_output_outside_passes(self):
        code, out = self.run_config(config(outside=True), name="helm.config.local.toml")
        self.assertNotIn("[E9]", out, out)

    def test_git_ignored_folder_is_still_refused(self):
        # .untracked/ is git-ignored (E6 is quiet), but a real config may not use it.
        cc_ignored = subprocess.run(["git", "check-ignore", "-q", "--no-index", ".untracked/x.md"],
                                    cwd=REPO).returncode == 0
        self.assertTrue(cc_ignored, ".untracked/ should be git-ignored for this test to mean anything")
        code, out = self.run_config(config("hiring.pipeline",
                                           '{ kind = "command", run = "ats-report reqs", notes = "n" }'))
        self.assertNotIn("[E6]", out, out)
        self.assertIn("ERROR [E9]", out, out)
        self.assertIn("source 'hiring.pipeline' is a command", out, out)

    def test_mcp_source_is_real(self):
        code, out = self.run_config(config("meetings", '{ kind = "mcp", server = "calendar", notes = "read events" }'))
        self.assertIn("source 'meetings' is an mcp service", out, out)
        self.assertEqual(code, 1, out)

    def test_path_outside_test_folders_is_real(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.md").write_text("# A\n", encoding="utf-8")
            entry = f"{{ kind = \"glob\", path = '{Path(d).as_posix()}/*.md' }}"
            code, out = self.run_config(config("runbooks", entry))
        self.assertIn("ERROR [E9]", out, out)
        self.assertIn("source 'runbooks' reads", out, out)

    def test_tests_folder_and_helm_scripts_are_not_real(self):
        text = config("knowledge.ownership",
                      '{ kind = "docs", path = "tests/docs-sample/system-ownership.md", notes = "n" }')
        text = re.sub(r'^("hiring\.pipeline"\s*=\s*).*$',
                      lambda m: m.group(1) + '{ kind = "command", run = "python scripts/load-source.py org", notes = "n" }',
                      text, flags=re.MULTILINE)
        code, out = self.run_config(text)
        self.assertNotIn("[E9]", out, out)


if __name__ == "__main__":
    unittest.main()
