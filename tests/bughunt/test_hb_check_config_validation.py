"""Bug-hunt repros: scripts/check-config.py validation false passes and crashes (batch 1).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION.md.
Everything is built under a temporary folder; nothing is written inside the repo.
"""

import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "check-config.py"
# Output outside the repo: these configs read commands or paths outside mock-data/, which
# makes them "real" for check-config E9 (change A), and E9 is not what they test.
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8").replace(
    'output_dir = ".untracked/"', 'output_dir = "~/.helm-test-output/"')
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)


def check(*args, env=ENV):
    r = subprocess.run([sys.executable, str(SCRIPT), "--quiet", *args], cwd=REPO,
                       capture_output=True, env=env)
    enc = env.get("PYTHONIOENCODING", "utf-8")
    return r.returncode, r.stdout.decode(enc, "replace") + r.stderr.decode(enc, "replace")


def example_with(key, entry):
    """The example config with one source line replaced."""
    pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
    out, n = pat.subn(lambda _m: f'"{key}" = {entry}', EXAMPLE)
    assert n == 1, key
    return out


def toml_str(path):
    """A TOML literal string for a path (no escaping needed for backslashes)."""
    return "'" + Path(path).as_posix() + "'"


def skill(folder, name, body, encoding="utf-8"):
    d = Path(folder) / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_bytes(body.encode(encoding))


GOOD_SKILL = "---\nname: s\n---\n# S\n\n## Data it reads\n\n- `org` — teams (café)\n"


class TestHB005(unittest.TestCase):
    def test_list_kind_is_e1_not_crash(self):  # HB-005: kind = ["file"] crashes with TypeError: unhashable type
        for entry in ('{ kind = ["file"], path = "mock-data/org.json" }',
                      '{ kind = { name = "file" }, path = "mock-data/org.json" }'):
            with self.subTest(entry=entry), tempfile.TemporaryDirectory() as t:
                p = Path(t) / "c.toml"
                p.write_text(example_with("org", entry), encoding="utf-8")
                code, out = check("--config", str(p))
                self.assertNotIn("Traceback", out, out)
                self.assertIn("ERROR [E1] source 'org': unknown kind", out, out)
                self.assertEqual(code, 1, out)


class TestHB006(unittest.TestCase):
    def test_non_utf8_config_is_e1_not_crash(self):  # HB-006: a cp1252 config crashes with UnicodeDecodeError
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "c.toml"
            # What PowerShell 5.1's Set-Content writes by default (the ANSI code page).
            p.write_bytes(EXAMPLE.replace('name = "mock"', 'name = "Café — test"').encode("cp1252"))
            code, out = check("--config", str(p))
            self.assertNotIn("Traceback", out, out)
            self.assertIn("ERROR [E1]", out, out)
            self.assertEqual(code, 1, out)

    def test_non_utf8_skill_is_an_error_not_crash(self):  # HB-006: a cp1252 SKILL.md crashes with UnicodeDecodeError
        with tempfile.TemporaryDirectory() as t:
            skill(t, "s", GOOD_SKILL.replace("teams", "teams — squads"), encoding="cp1252")
            code, out = check("--skills", t)
            self.assertNotIn("Traceback", out, out)
            self.assertTrue(any(l.startswith("ERROR [E") and "SKILL.md" in l for l in out.splitlines()), out)
            self.assertEqual(code, 1, out)


class TestHB007(unittest.TestCase):
    def test_utf8_bom_config_passes(self):  # HB-007: a valid config saved with a UTF-8 BOM is rejected as "does not parse"
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "c.toml"
            # What PowerShell 5.1's Out-File -Encoding utf8 writes.
            p.write_bytes(b"\xef\xbb\xbf" + EXAMPLE.encode("utf-8"))
            code, out = check("--strict", "--config", str(p))
            self.assertIn("0 error(s), 0 warning(s)", out, out)
            self.assertEqual(code, 0, out)


class TestHB008(unittest.TestCase):
    def test_config_path_that_is_a_folder_is_e1_not_crash(self):  # HB-008: --config/HELM_CONFIG naming a folder crashes
        with tempfile.TemporaryDirectory() as t:
            code, out = check("--config", t)
            self.assertNotIn("Traceback", out, out)
            self.assertIn("ERROR [E1]", out, out)
            self.assertEqual(code, 1, out)


class TestHB009(unittest.TestCase):
    def test_valid_config_at_non_ascii_path_prints_on_a_cp1252_pipe(self):  # HB-009: printing crashes on a cp1252 stdout
        # On Windows, Python writes to a pipe (CI, Claude Code's shell, `| more`) in the ANSI code
        # page, cp1252. Pin that here so the test means the same thing on every platform.
        env = {**ENV, "PYTHONIOENCODING": "cp1252"}
        env.pop("PYTHONUTF8", None)
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "Отчёт ✓"
            d.mkdir()
            p = d / "c.toml"
            p.write_text(EXAMPLE, encoding="utf-8")
            code, out = check("--strict", "--config", str(p), env=env)
            self.assertNotIn("Traceback", out, out)
            self.assertIn("0 error(s), 0 warning(s)", out, out)
            self.assertEqual(code, 0, out)

    def test_warning_text_with_arrow_prints_on_a_cp1252_pipe(self):  # HB-009: a W1 line with "→" crashes instead of warning
        env = {**ENV, "PYTHONIOENCODING": "cp1252"}
        env.pop("PYTHONUTF8", None)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "c.toml"
            p.write_text(example_with("hiring.pipeline",
                                      '{ kind = "command", run = "hire list → hire create", notes = "n" }'),
                         encoding="utf-8")
            code, out = check("--config", str(p), env=env)
            self.assertNotIn("Traceback", out, out)
            self.assertIn("WARN  [W1] source 'hiring.pipeline'", out, out)
            self.assertIn("0 error(s), 1 warning(s)", out, out)
            self.assertEqual(code, 0, out)

    def test_e5_message_for_skill_in_non_cp1252_folder_prints_on_a_cp1252_pipe(self):  # HB-009 + HB-011: shown() path in an E5 line
        env = {**ENV, "PYTHONIOENCODING": "cp1252"}
        env.pop("PYTHONUTF8", None)
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "Отчёт ✓"
            skill(d, "m", "---\nname: m\n---\n# M\n\n## Data it reads\n\n- `org` — teams\n\n"
                          "Read mock-data/org.json first.\n")
            code, out = check("--skills", str(d), env=env)
            self.assertNotIn("Traceback", out, out)
            self.assertIn("ERROR [E5]", out, out)
            self.assertEqual(code, 1, out)


class TestHB010(unittest.TestCase):
    def test_file_and_docs_paths_with_brackets_exist(self):  # HB-010: a real path containing "[" is treated as a glob and fails E2
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "Org data [2026]"
            d.mkdir()
            (d / "org.json").write_text("{}", encoding="utf-8")
            (d / "ownership.md").write_text("# Ownership\n", encoding="utf-8")
            cases = {
                "file": example_with("org", f'{{ kind = "file", path = {toml_str(d / "org.json")} }}'),
                "docs folder": example_with("knowledge.ownership",
                                            f'{{ kind = "docs", path = {toml_str(d)}, notes = "n" }}'),
            }
            for label, cfg in cases.items():
                with self.subTest(label):
                    p = Path(t) / "c.toml"
                    p.write_text(cfg, encoding="utf-8")
                    code, out = check("--strict", "--config", str(p))
                    self.assertNotIn("[E2]", out, out)
                    self.assertNotIn("[E1]", out, out)
                    self.assertEqual(code, 0, out)


class TestHB011(unittest.TestCase):
    def test_mock_path_in_skill_outside_repo_is_e5_not_crash(self):  # HB-011: E5 crashes (ValueError) for --skills outside the repo
        with tempfile.TemporaryDirectory() as t:
            skill(t, "m", "---\nname: m\n---\n# M\n\n## Data it reads\n\n- `org` — teams\n\n"
                          "Read mock-data/org.json first.\n")
            code, out = check("--skills", t)
            self.assertNotIn("Traceback", out, out)
            self.assertIn("ERROR [E5]", out, out)
            self.assertIn("SKILL.md:10", out, out)
            self.assertEqual(code, 1, out)


class TestHB012(unittest.TestCase):
    def test_docs_folder_check_stops_at_the_first_file(self):  # HB-012: E2 walks a whole docs tree to learn it isn't empty
        spec = importlib.util.spec_from_file_location("check_config_hb012", SCRIPT)
        cc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cc)
        with tempfile.TemporaryDirectory() as t:
            notes = Path(t) / "notes"
            notes.mkdir()
            (notes / "a.md").write_text("# A\n", encoding="utf-8")
            # Stands in for a large synced drive: folders the check has no need to open.
            deep = notes / "archive"
            for i in range(20):
                sub = deep / f"y{i}"
                sub.mkdir(parents=True)
                (sub / "x.md").write_text("x", encoding="utf-8")
            p = Path(t) / "c.toml"
            p.write_text(example_with("knowledge.ownership",
                                      f'{{ kind = "docs", path = {toml_str(notes)}, notes = "n" }}'),
                         encoding="utf-8")

            opened = []
            real_scandir, real_listdir = os.scandir, os.listdir

            def scandir(path="."):
                opened.append(Path(os.fsdecode(path)).resolve())
                return real_scandir(path)

            def listdir(path="."):
                opened.append(Path(os.fsdecode(path)).resolve())
                return real_listdir(path)

            with mock.patch("os.scandir", scandir), mock.patch("os.listdir", listdir):
                c = cc.Checker(p)
                c.run()
            self.assertFalse([e for e in c.errors if "knowledge.ownership" in e], c.errors)
            inside_archive = [d for d in opened if d == deep.resolve() or deep.resolve() in d.parents]
            self.assertEqual(inside_archive, [], f"opened {len(inside_archive)} archive folders")


if __name__ == "__main__":
    unittest.main()
