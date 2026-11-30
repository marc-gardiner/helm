"""Bug-hunt repros: scripts/check-config.py privacy and read-only gates (batch 1).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION.md.
Everything is built under a temporary folder; nothing is written inside the repo.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "check-config.py"
# Output outside the repo: these configs read commands or paths outside mock-data/, which
# makes them "real" for check-config E9 (change A), and E9 is not what they test.
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8").replace(
    'output_dir = ".untracked/"', 'output_dir = "~/.helm-test-output/"')
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)


def check(*args, cwd=REPO, script=SCRIPT):
    r = subprocess.run([sys.executable, str(script), "--quiet", *args], cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout + r.stderr


def example_with(key, entry):
    """The example config with one source line replaced."""
    pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
    out, n = pat.subn(lambda _m: f'"{key}" = {entry}', EXAMPLE)
    assert n == 1, key
    return out


class TestHB001(unittest.TestCase):
    def test_tracked_local_config_fails_e7(self):  # HB-001: E7 passes a local config that git already tracks
        if shutil.which("git") is None:
            self.skipTest("git not installed")
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            # A minimal Helm repo: the real checker plus one key, one skill, one data file.
            (t / "scripts").mkdir()
            shutil.copy(SCRIPT, t / "scripts" / "check-config.py")
            (t / "docs").mkdir()
            (t / "docs" / "SOURCES.md").write_text("# Sources\n\n### `org`\n\nTeams.\n", encoding="utf-8")
            (t / ".claude" / "skills" / "s").mkdir(parents=True)
            (t / ".claude" / "skills" / "s" / "SKILL.md").write_text(
                "# S\n\n## Data it reads\n\n- `org` — teams\n", encoding="utf-8")
            (t / "templates").mkdir()
            (t / "org.json").write_text("{}", encoding="utf-8")
            (t / ".gitignore").write_text(".untracked/\nhelm.config.local.toml\n", encoding="utf-8")
            cfg = 'output_dir = ".untracked/"\n[sources]\n"org" = { kind = "file", path = "org.json" }\n'
            (t / "helm.config.example.toml").write_text(cfg, encoding="utf-8")
            (t / "helm.config.local.toml").write_text(cfg, encoding="utf-8")

            def git(*a):
                return subprocess.run(["git", "-c", "user.email=t@example.com", "-c", "user.name=t", *a],
                                      cwd=t, capture_output=True, text=True)

            git("init", "-q")
            git("add", "-A")
            # The .gitignore rule is there, but the file was force-added (or committed before
            # the rule existed): git now tracks it and every edit to it gets committed.
            self.assertEqual(git("add", "-f", "helm.config.local.toml").returncode, 0)
            git("commit", "-qm", "init")
            self.assertIn("helm.config.local.toml", git("ls-files").stdout)

            code, out = check(cwd=t, script=t / "scripts" / "check-config.py")
            self.assertIn("(local)", out)
            self.assertIn("ERROR [E7]", out, out)
            self.assertEqual(code, 1, out)


class TestHB002(unittest.TestCase):
    def test_write_word_inside_an_identifier_warns_w1(self):  # HB-002: W1 misses create/update inside snake_case or camelCase names
        for cmd in ("python jira.py create_issue --summary x", "trello-cli updateCard --id 1 --list Done"):
            with self.subTest(cmd=cmd), tempfile.TemporaryDirectory() as t:
                p = Path(t) / "c.toml"
                p.write_text(example_with("hiring.pipeline", f'{{ kind = "command", run = "{cmd}", notes = "n" }}'),
                             encoding="utf-8")
                code, out = check("--strict", "--config", str(p))
                self.assertIn("WARN  [W1] source 'hiring.pipeline'", out, out)
                self.assertEqual(code, 1, out)


class TestHB003(unittest.TestCase):
    def test_common_write_commands_warn_w1(self):  # HB-003: W1 verb list misses commands that obviously write
        cmds = (
            "curl -X POST https://tickets.example.com/api/cards",
            "gh pr merge 12 --auto",
            "rm -rf ~/helm-data",
            "git commit -am sync",
            "kubectl apply -f deploy.yaml",
            "gh issue close 4",
        )
        for cmd in cmds:
            with self.subTest(cmd=cmd), tempfile.TemporaryDirectory() as t:
                p = Path(t) / "c.toml"
                p.write_text(example_with("hiring.pipeline", f'{{ kind = "command", run = "{cmd}", notes = "n" }}'),
                             encoding="utf-8")
                code, out = check("--strict", "--config", str(p))
                self.assertIn("WARN  [W1] source 'hiring.pipeline'", out, out)
                self.assertEqual(code, 1, out)


class TestHB004(unittest.TestCase):
    def test_mcp_source_that_says_to_write_warns_w1(self):  # HB-004: mcp sources get no read-only check at all
        entry = ('{ kind = "mcp", server = "trello", '
                 'notes = "list the cards on the Hiring board, then update each card and delete the old comment" }')
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "c.toml"
            p.write_text(example_with("hiring.pipeline", entry), encoding="utf-8")
            code, out = check("--strict", "--config", str(p))
            self.assertIn("WARN  [W1] source 'hiring.pipeline'", out, out)
            self.assertEqual(code, 1, out)



class TestW1QuietOnReadOnly(unittest.TestCase):
    def test_plainly_read_only_sources_stay_quiet(self):  # HB-002..HB-004: the wider W1 scan must not flag plain reads
        entries = (
            '{ kind = "command", run = "gh pr list --state=closed --json number,mergedAt", notes = "n" }',
            '{ kind = "command", run = "git log --since=2026-06-01 --pretty=%H", notes = "n" }',
            '{ kind = "command", run = "curl -s --write-out %{http_code} https://api.example.com/reqs", notes = "n" }',
            '{ kind = "command", run = "aws ce get-cost-and-usage --granularity MONTHLY", notes = "n" }',
            '{ kind = "mcp", server = "confluence", notes = "read the post-mortem pages and each closed ticket" }',
            '{ kind = "mcp", server = "trello", notes = "list the cards on the Hiring board; read the last comment" }',
        )
        for entry in entries:
            with self.subTest(entry=entry), tempfile.TemporaryDirectory() as t:
                p = Path(t) / "c.toml"
                p.write_text(example_with("hiring.pipeline", entry), encoding="utf-8")
                code, out = check("--strict", "--config", str(p))
                self.assertNotIn("[W1]", out, out)
                self.assertEqual(code, 0, out)

if __name__ == "__main__":
    unittest.main()
