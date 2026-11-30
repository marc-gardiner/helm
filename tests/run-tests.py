#!/usr/bin/env python3
"""Run Helm's mechanical tests and print pass/fail for each.

    python tests/run-tests.py

1. scripts/check-fixtures.py passes on mock-data/
2. scripts/check-config.py passes on helm.config.example.toml
3. Each test config in tests/configs/ gives the expected result: the negative
   ones fail with the expected error code and message and no other error, the
   positive ones pass, and a warning case passes without --strict and fails with it
4. tests/test_equivalence.py: every skill reads the same files as before the
   config change
5. tests/bughunt/ regression tests, and tests/features/ (one file per feature
   of plans/todo-list-features.md: the loader, sharing, the trust layer, ...)
6. tests/ui/: the local UI (security, inventory, reports, checks, figures, Home,
   and `python ui/server.py --smoke`)
7. tests/e2e/: browser journeys: the real UI server and a headless Chrome or Edge,
   driven over the DevTools protocol (stdlib only); skipped, and named so, with no browser

The skill-run tests (baseline vs after, `none`, `docs`, output_dir) need a model
to run the skills; see tests/README.md. Exit code 0 only if everything passes.
Standard library only.
"""

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PY = sys.executable

# config file -> (extra args, expected exit code, text that must appear in the output)
CONFIG_CASES = {
    "bad-kind.toml": ([], 1, "ERROR [E1] source 'knowledge.ownership': unknown kind 'spreadsheet'"),
    "missing-field.toml": ([], 1, "ERROR [E1] source 'knowledge.ownership': kind 'file' needs field 'path'"),
    "bad-today.toml": ([], 1, "ERROR [E1] 'today' is not an ISO date"),
    "missing-path.toml": ([], 1, "ERROR [E2] source 'knowledge.ownership': path mock-data/knowledge/no-such-file.json does not exist"),
    "unknown-key.toml": ([], 1, "ERROR [E3] source 'payroll.salaries' is set in the config but not defined in docs/SOURCES.md"),
    "missing-key.toml": ([], 1, "ERROR [E4] key 'career.retention-signals' (docs/SOURCES.md) is missing from the config"),
    "outdir-not-ignored.toml": ([], 1, "ERROR [E6] output_dir reports/ is inside the repo but not git-ignored"),
    "command-confirm.toml": (["--strict"], 1, "WARN  [W1] source 'hiring.pipeline': command contains a write word '--confirm'"),
    "fields-not-strings.toml": ([], 1, "ERROR [E1] source 'knowledge.ownership': 'fields' must be a table of non-empty strings"),
    "fields-onto-dropped.toml": ([], 1, "ERROR [E1] source 'career.engineers': 'fields' renames 'rating' onto 'performance'"),
    "real-outdir-command.toml": ([], 1, "ERROR [E9] output_dir .untracked/ is inside the repo, but this config reads real data (source 'hiring.pipeline' is a command)"),
    "real-outdir-path.toml": ([], 1, "ERROR [E9] output_dir .untracked/ is inside the repo, but this config reads real data (source 'knowledge.ownership' reads README.md"),
    "partial.toml": ([], 0, "0 error(s)"),
    "docs-sample.toml": ([], 0, "0 error(s)"),
    "outdir.toml": ([], 0, "0 error(s)"),
    "fields-map.toml": ([], 0, "0 error(s)"),
}


def run(args):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    env.pop("HELM_CONFIG", None)  # every check names its config; the active one must not leak in
    r = subprocess.run([PY, *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8", env=env)
    return r.returncode, r.stdout + r.stderr


def main():
    results = []

    code, out = run(["scripts/check-fixtures.py"])
    results.append(("check-fixtures.py on mock-data/", code == 0, out))

    code, out = run(["scripts/check-config.py", "--quiet", "--config", "helm.config.example.toml", "--strict"])
    results.append(("check-config.py on the example config (strict)", code == 0, out))

    on_disk = sorted(p.name for p in (REPO / "tests" / "configs").glob("*.toml"))
    for name in on_disk:
        if name not in CONFIG_CASES:
            results.append((f"tests/configs/{name}", False, "no expected result listed in run-tests.py"))
            continue
        extra, want_code, want_text = CONFIG_CASES[name]
        code, out = run(["scripts/check-config.py", "--quiet", "--config", f"tests/configs/{name}", *extra])
        errors = [l for l in out.splitlines() if l.startswith("ERROR")]
        ok = code == want_code and want_text in out
        # The one planted fault, nothing else: one ERROR for an error case, none otherwise.
        ok = ok and len(errors) == (1 if want_text.startswith("ERROR") else 0)
        if want_text.startswith("WARN") and "--strict" in extra:
            # A warning must not fail on its own: without --strict the config passes.
            plain = [a for a in extra if a != "--strict"]
            code2, out2 = run(["scripts/check-config.py", "--quiet", "--config", f"tests/configs/{name}", *plain])
            errors2 = [l for l in out2.splitlines() if l.startswith("ERROR")]
            ok = ok and code2 == 0 and want_text in out2 and not errors2
            out += "\n(without --strict)\n" + out2
        results.append((f"tests/configs/{name} -> exit {want_code}", ok, out))
    for name in sorted(set(CONFIG_CASES) - set(on_disk)):
        results.append((f"tests/configs/{name}", False, "listed in run-tests.py but missing on disk"))

    # Broken skill files: each must be caught once, and nothing else reported.
    code, out = run(["scripts/check-config.py", "--quiet", "--config", "helm.config.example.toml",
                     "--skills", "tests/skills-bad"])
    errors = [l for l in out.splitlines() if l.startswith("ERROR")]
    want = [
        "ERROR [E3] skill 'bad-key': source key 'knowledge.owners' is not defined",
        "ERROR [E3] skill 'no-keys': names no source keys",
        "ERROR [E3] skill 'star-bullet': source key 'okrs.*' is not defined",
        "ERROR [E5] tests/skills-bad/mock-path/SKILL.md:14 still names a mock-data/ path",
    ]
    ok = code == 1 and len(errors) == len(want) and all(w in out for w in want)
    results.append(("tests/skills-bad/ -> 4 expected skill errors (E3 x3, E5)", ok, out))

    code, out = run(["tests/test_equivalence.py"])
    results.append(("test_equivalence.py (all skills)", code == 0, out))

    # Regression tests from bug hunts. Unfixed repros are gated off (HELM_BUGHUNT=1
    # runs them), so here they show as skipped and only fixed bugs must pass.
    if list((REPO / "tests" / "bughunt").glob("test_*.py")):
        code, out = run(["-m", "unittest", "discover", "-s", "tests/bughunt", "-p", "test_*.py"])
        results.append(("tests/bughunt/ regression tests", code == 0, out))

    # Feature tests: one file per feature id (tests/features/test_<id>.py), stdlib unittest.
    if list((REPO / "tests" / "features").glob("test_*.py")):
        code, out = run(["-m", "unittest", "discover", "-s", "tests/features", "-p", "test_*.py"])
        results.append(("tests/features/ feature tests", code == 0, out))

    # The local UI (ui/server.py): security, inventory, reports, checks, figures, runs, and its --smoke mode.
    if list((REPO / "tests" / "ui").glob("test_*.py")):
        code, out = run(["-m", "unittest", "discover", "-s", "tests/ui", "-p", "test_*.py"])
        results.append(("tests/ui/ UI tests (with --smoke)", code == 0, out))

    # End to end: the real server process and a headless Chrome/Edge clicking through the journeys.
    # With no browser installed the step still passes, but its name says it was skipped.
    if list((REPO / "tests" / "e2e").glob("test_*.py")):
        code, out = run(["-m", "unittest", "discover", "-s", "tests/e2e", "-p", "test_*.py"])
        name = "tests/e2e/ browser journeys"
        if "skipped=" in out and code == 0:
            name += " (SKIPPED: no Chrome or Edge; set HELM_E2E_BROWSER)"
        results.append((name, code == 0, out))

    width = max(len(n) for n, _, _ in results)
    for name, ok, out in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            for line in out.strip().splitlines()[-12:]:
                print(f"      {line}")
    failed = sum(1 for _, ok, _ in results if not ok)
    print()
    print(f"{len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
