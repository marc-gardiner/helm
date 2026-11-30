"""Bug-hunt repros: tests/test_equivalence.py and tests/run-tests.py false passes and false fails (batch 2).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION.md.
Everything is built under a temporary folder; nothing is written inside the repo.
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
BASE = "49b3387"
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)
ENV.pop("HELM_BUGHUNT", None)  # a child run-tests.py must not re-run these repros


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_te():
    """A fresh copy of tests/test_equivalence.py (so monkeypatching one copy can't leak)."""
    return load("te_bughunt", REPO / "tests" / "test_equivalence.py")


def run_py(args, cwd, env):
    r = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, env=env)
    return r.returncode, r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")


class TestHB013(unittest.TestCase):
    def test_old_okr_review_capacity_read_is_in_the_before_set(self):  # HB-013: before_paths misses a short path on a line with no "mock-data/", so a dropped input passes
        te = load_te()
        path = ".claude/skills/okr-review/SKILL.md"
        old = te.git_show(BASE, path)
        self.assertIsNotNone(old, f"git can't show {BASE}:{path}")
        self.assertIn("`planning/capacity.json`", old)  # the old draft mode named this file
        before = te.expand_before(te.before_paths(old) + te.BEFORE_EXTRA.get("okr-review", []))
        cap = (REPO / "mock-data" / "planning" / "capacity.json").resolve()
        self.assertIn(cap, before,
                      "okr-review's old text read planning/capacity.json, but the equivalence "
                      "test's 'before' set leaves it out, so dropping it can't be seen")


class TestHB014(unittest.TestCase):
    def test_every_key_a_skill_uses_is_declared_in_data_it_reads(self):  # HB-014: okr-review draft mode uses planning.capacity but doesn't declare it
        cc = load("cc_bughunt", REPO / "scripts" / "check-config.py")
        keys = cc.load_source_keys()
        undeclared = {}
        for f in cc.skill_files():
            text = f.read_text(encoding="utf-8")
            refs, _ = cc.skill_refs(text)
            declared = {k for r in refs for k in cc.expand_ref(r, keys)}
            section = cc.data_section(text)
            body = "\n".join(l for l in text.splitlines() if l not in section)
            used = {k for tok in cc.BACKTICK.findall(body) for k in cc.expand_ref(tok, keys)}
            if used - declared:
                undeclared[f.parent.name] = sorted(used - declared)
        self.assertEqual(undeclared, {}, "skills whose phases use a source key their 'Data it reads' doesn't list")


class TestHB015(unittest.TestCase):
    def test_suite_result_does_not_depend_on_the_active_config(self):  # HB-015: the skills-bad case checks against HELM_CONFIG / helm.config.local.toml
        # Drive the real run-tests.py main() with HELM_CONFIG set, running its real
        # check-config cases but stubbing the other steps: running the whole suite here
        # would re-run this test inside itself, without end, now that it is ungated.
        rt = load("rt_hb015", REPO / "tests" / "run-tests.py")
        real_run = rt.run
        rt.run = lambda args: real_run(args) if args[0] == "scripts/check-config.py" else (0, "stubbed")
        saved = os.environ.get("HELM_CONFIG")
        os.environ["HELM_CONFIG"] = "tests/configs/missing-key.toml"
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = rt.main()
        finally:
            if saved is None:
                os.environ.pop("HELM_CONFIG", None)
            else:
                os.environ["HELM_CONFIG"] = saved
        out = buf.getvalue()
        self.assertIn("PASS  tests/skills-bad/", out,
                      "with HELM_CONFIG set (as the skill-run tests tell a session to do), the "
                      "skills-bad case picks up that config's own error")
        self.assertEqual(code, 0, out)


# A stand-in check-config.py for a throwaway copy of run-tests.py. It prints the output
# the real checker gives for each case run-tests.py knows, except that in mode "bad"
# command-confirm.toml also has an ERROR (so it fails even without --strict).
STUB_CHECK_CONFIG = r'''
import json, os, sys
from pathlib import Path
cases = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))
args = sys.argv[1:]
strict = "--strict" in args
print("Config: stub")
print()
if "--skills" in args:
    print("ERROR [E3] skill 'bad-key': source key 'knowledge.owners' is not defined in docs/SOURCES.md")
    print("ERROR [E3] skill 'no-keys': names no source keys (no '## Data it reads' section, or no bullets with keys)")
    print("ERROR [E3] skill 'star-bullet': source key 'okrs.*' is not defined in docs/SOURCES.md")
    print("ERROR [E5] tests/skills-bad/mock-path/SKILL.md:14 still names a mock-data/ path - use a source key")
    print("4 error(s), 0 warning(s)")
    sys.exit(1)
name = Path(args[args.index("--config") + 1]).name
if name == "command-confirm.toml":
    w1 = "WARN  [W1] source 'hiring.pipeline': command contains a write word '--confirm' - sources must be read-only: x --confirm"
    if os.environ.get("STUB_MODE") == "bad":
        print("ERROR [E2] source 'org': path mock-data/org.json does not exist")
        print(w1)
        print("1 error(s), 1 warning(s)")
        sys.exit(1)
    print(w1)
    print("0 error(s), 1 warning(s)")
    sys.exit(1 if strict else 0)
if name in cases:
    code, text = cases[name]
    print(text)
    print(("1" if code else "0") + " error(s), 0 warning(s)")
    sys.exit(code)
print("0 error(s), 0 warning(s)")
sys.exit(0)
'''


class TestHB016(unittest.TestCase):
    def fake_repo(self, root):
        rt = load("rt_bughunt", REPO / "tests" / "run-tests.py")
        (root / "tests" / "configs").mkdir(parents=True)
        (root / "scripts").mkdir()
        shutil.copy(REPO / "tests" / "run-tests.py", root / "tests" / "run-tests.py")
        for name in rt.CONFIG_CASES:
            (root / "tests" / "configs" / name).write_text("", encoding="utf-8")
        cases = {n: [code, text] for n, (_extra, code, text) in rt.CONFIG_CASES.items()}
        (root / "scripts" / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        (root / "scripts" / "check-config.py").write_text(STUB_CHECK_CONFIG, encoding="utf-8")
        (root / "scripts" / "check-fixtures.py").write_text("print('0 failed')\n", encoding="utf-8")
        (root / "tests" / "test_equivalence.py").write_text("print('22/22 skills match')\n", encoding="utf-8")

    @bughunt
    def test_command_confirm_case_fails_when_the_config_has_an_error(self):  # HB-016: command-confirm only checks "fails with --strict", not "warns only"
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.fake_repo(root)
            # Control: a checker that behaves correctly passes the copied suite.
            code, out = run_py(["tests/run-tests.py"], root, {**ENV, "STUB_MODE": "good"})
            self.assertEqual(code, 0, "harness problem — the correct stub should pass:\n" + out)
            # Broken: command-confirm.toml now also has an error, so it fails without --strict.
            code, out = run_py(["tests/run-tests.py"], root, {**ENV, "STUB_MODE": "bad"})
            self.assertIn("FAIL  tests/configs/command-confirm.toml", out,
                          "a config that should only WARN (W1) also has an ERROR, and run-tests still passes it")
            self.assertEqual(code, 1, out)


class TestHB017(unittest.TestCase):
    def run_equivalence(self, extra_files):
        """Run test_equivalence.main() against a copy of mock-data/ and the skills,
        with `extra_files` (relative path -> source file to copy) added to the copy."""
        te = load_te()
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            shutil.copytree(REPO / "mock-data", root / "mock-data")
            shutil.copytree(REPO / ".claude" / "skills", root / ".claude" / "skills")
            for rel, src in extra_files.items():
                shutil.copy(REPO / src, root / rel)
            cfg = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
            cfg = cfg.replace('path = "mock-data/', f'path = "{root.as_posix()}/mock-data/')
            (root / "config.toml").write_text(cfg, encoding="utf-8")

            def git_show(ref, path):
                r = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=REPO,
                                   capture_output=True, text=True, encoding="utf-8")
                return r.stdout if r.returncode == 0 else None

            def base_skills(ref):
                r = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, ".claude/skills"],
                                   cwd=REPO, capture_output=True, text=True)
                return sorted(p for p in r.stdout.split() if p.endswith("/SKILL.md"))

            te.REPO, te.git_show, te.base_skills = root, git_show, base_skills
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = te.main(["--config", str(root / "config.toml")])
            return code, buf.getvalue()

    @bughunt
    def test_adding_a_fixture_file_is_not_a_skill_widening(self):  # HB-017: ALLOWED_WIDENING lists today's fixture files, so a new fixture fails the suite
        code, out = self.run_equivalence({})
        self.assertEqual(code, 0, "harness problem — the unchanged copy should match:\n" + out)
        for label, extra in (("a fourth post-mortem", {"mock-data/incidents/INC-260.md": "mock-data/incidents/INC-241.md"}),
                             ("a second initiative", {"mock-data/initiatives/pricing-revamp.json": "mock-data/initiatives/unified-checkout.json"})):
            with self.subTest(label):
                code, out = self.run_equivalence(extra)
                self.assertEqual(code, 0, f"no skill changed, only {label} was added to mock-data/:\n{out}")


if __name__ == "__main__":
    unittest.main()
