"""Bug-hunt repros, lane C batch 2: repo and CI (repo-standards.py, ci-usage.py, sonar-baseline.py).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-c.md, Batch 2.
Every temp config and fixture copy lives in a TemporaryDirectory; nothing is written in the repo.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)
NONE = '{ kind = "none" }'
DOCS = '{ kind = "docs", path = "README.md", notes = "the export, as a page" }'


def config(folder, sources=None):
    text = EXAMPLE.replace('output_dir = ".untracked/"', f"output_dir = '{(Path(folder) / 'out').as_posix()}'")
    for key, entry in (sources or {}).items():
        text, n = re.subn(r'^"' + re.escape(key) + r'"\s*=.*$', lambda _m: f'"{key}" = {entry}', text, flags=re.M)
        assert n == 1, key
    p = Path(folder) / "c.toml"
    p.write_text(text, encoding="utf-8")
    return p


def file_source(path):
    return "{ kind = \"file\", path = '" + Path(path).as_posix() + "' }"


def fixture_copy(folder, rel, change):
    data = json.loads((REPO / "mock-data" / rel).read_text(encoding="utf-8-sig"))
    change(data)
    p = Path(folder) / Path(rel).name
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout, r.stderr


def fact(script, cfg, fact_id):
    code, out, err = run(script, "--config", cfg, "--fact", fact_id)
    return code, out.strip(), err


class TestHB315(unittest.TestCase):
    @bughunt
    def test_repos_settings_none_is_not_zero_gaps(self):  # HB-315: repos.settings none -> "0 repos, 0 fails"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"repos.settings": NONE})
            code, value, err = fact("repo-standards", cfg, "repo-standards.fails")
        self.assertEqual(code, 0, err)
        self.assertIn("no data for repos.settings", value)

    @bughunt
    def test_sonar_none_is_not_no_sonar_project(self):  # HB-315: quality.sonar none -> the dead gate condition vanishes
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"quality.sonar": NONE})
            code, value, err = fact("repo-standards", cfg, "repo-standards.gate-can-fail.fails")
            _c, o, _e = run("repo-standards", "--config", cfg, "--json")
        self.assertEqual(code, 0, err)
        self.assertIn("no data for quality.sonar", value)
        detail = json.loads(o)["repos"]["growth-web"]["checks"]["gate-can-fail"]["detail"]
        self.assertNotEqual(detail, "no Sonar project", "growth-web has a Sonar project; the key has no data")


class TestHB316(unittest.TestCase):
    @bughunt
    def test_a_glob_branch_filter_scans_the_release_line(self):  # HB-316: `release/**` is read as "release/* not scanned"
        with tempfile.TemporaryDirectory() as t:
            def widen(d):
                for r in d["repos"]:
                    if r["repo"] == "mobile-app":
                        for w in r["workflows"]:
                            if "sonar" in w["file"]:
                                w["branches"] = ["main", "release/**"]  # GitHub's filter for every branch under release/
            settings = fixture_copy(t, "repos/settings.json", widen)
            cfg = config(t, {"repos.settings": file_source(settings)})
            code, value, err = fact("repo-standards", cfg, "repo-standards.release-scanned.failing")
        self.assertEqual(code, 0, err)
        self.assertEqual(value, "settlement-engine", "mobile-app's release/* is on the sonar workflow's release/** filter")


class TestHB317(unittest.TestCase):
    @bughunt
    def test_no_usage_rows_is_not_a_traceback(self):  # HB-317: an empty usage list crashes the table (IndexError)
        with tempfile.TemporaryDirectory() as t:
            usage = Path(t) / "usage.json"
            usage.write_text(json.dumps({"as_of": "2026-09-01", "usage": [], "rates": {"linux-2core": 0.008},
                                         "runs": []}), encoding="utf-8")
            cfg = config(t, {"ci.usage": file_source(usage)})
            code, out, err = run("ci-usage", "--config", cfg)
        self.assertNotIn("Traceback", err)
        self.assertEqual(code, 0, err)


class TestHB318(unittest.TestCase):
    @bughunt
    def test_ci_usage_none_fact_says_no_data(self):  # HB-318: ci.usage none -> --fact prints nothing, exit 1
        with tempfile.TemporaryDirectory() as t:
            code, value, err = fact("ci-usage", config(t, {"ci.usage": NONE}), "ci.waste-minutes")
        self.assertEqual((code, value), (0, "no data for ci.usage"), err)

    @bughunt
    def test_ci_usage_docs_is_not_zero_waste(self):  # HB-318: ci.usage as a docs source -> "0 waste minutes"
        with tempfile.TemporaryDirectory() as t:
            code, value, err = fact("ci-usage", config(t, {"ci.usage": DOCS}), "ci.waste-minutes")
        self.assertEqual((code, value), (0, "no data for ci.usage"), err)

    @bughunt
    def test_ci_settings_none_is_not_a_smaller_saving(self):  # HB-318: repos.settings none -> minutes saved 100 becomes 44
        with tempfile.TemporaryDirectory() as t:
            code, value, err = fact("ci-usage", config(t, {"repos.settings": NONE}), "ci.minutes-saved")
        self.assertEqual(code, 0, err)
        self.assertIn("no data for repos.settings", value)

    @bughunt
    def test_sonar_baseline_none_fact_says_no_data(self):  # HB-318: quality.sonar none -> --fact prints nothing, exit 1
        with tempfile.TemporaryDirectory() as t:
            code, value, err = fact("sonar-baseline", config(t, {"quality.sonar": NONE}), "sonar.new-code-below")
        self.assertEqual((code, value), (0, "no data for quality.sonar"), err)

    @bughunt
    def test_sonar_baseline_docs_is_not_zero(self):  # HB-318: quality.sonar as a docs source -> "0 below the bar"
        with tempfile.TemporaryDirectory() as t:
            code, value, err = fact("sonar-baseline", config(t, {"quality.sonar": DOCS}), "sonar.new-code-below")
        self.assertEqual((code, value), (0, "no data for quality.sonar"), err)


class TestHB319(unittest.TestCase):
    @bughunt
    def test_a_run_that_is_superseded_and_a_duplicate_is_wasted_once(self):  # HB-319: its minutes count twice
        with tempfile.TemporaryDirectory() as t:
            def both(d):
                for r in d["runs"]:
                    if r.get("duplicate_of"):  # a duplicate pr-checks run (11 min) that a newer push also overtook
                        r["cancelled_superseded"] = True
                        break
            usage = fixture_copy(t, "ci/usage.json", both)
            cfg = config(t, {"ci.usage": file_source(usage)})
            _c, waste, err = fact("ci-usage", cfg, "ci.waste-minutes")
            _c, left, _e = fact("ci-usage", cfg, "ci.waste-left-after-fixes")
        # the same 11 minutes were already waste (a duplicate); being overtaken too wastes nothing more
        self.assertEqual((waste, left), ("106", "6"), err)


if __name__ == "__main__":
    unittest.main()
