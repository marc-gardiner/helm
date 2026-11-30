"""N4 repo-standards: the per-repo scorecard (plans/todo-list-features.md, N4).

Done when: on fixture settings every planted gap is found; a second run shows what
changed since the last one. Planted gaps are listed in mock-data/README.md
("Planted for tests", repos.settings and quality.sonar rows) and the duplicate
checks come from ci.usage. Proposes only: the script writes nothing but its own
scorecard into output_dir.
"""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script, toml_path, write_config

rs = load_script("repo-standards")
kit = load_script("script_kit")
EXAMPLE = REPO / "helm.config.example.toml"
SETTINGS = REPO / "mock-data" / "repos" / "settings.json"
BASELINE = REPO / "tests" / "baseline" / "repo-standards-scorecard.md"

# check -> the repos that must fail it (and no others)
PLANTED = {
    "gate-required": ["auth-service"],
    "release-scanned": ["settlement-engine"],
    "gate-can-fail": ["growth-web"],
    "scanner-current": ["data-pipelines", "experimentation"],
    "dependabot": ["data-pipelines"],
    "codeowners": ["ci-pipeline"],
    "pr-template": ["experimentation"],
    "branch-count": ["growth-web"],
    "cancel-in-progress": ["growth-web"],
    "shallow-checkout": ["payments-api"],
    "linux-runners": ["ci-pipeline"],
    "no-duplicate-checks": ["payments-api"],
}


class TestScorecard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.card = rs.score(kit.config(str(EXAMPLE)))

    def failing(self, check):
        return sorted(r for r, v in self.card["repos"].items() if v["checks"][check]["status"] == "fail")

    def test_every_planted_gap_found_and_nothing_else(self):
        for check, repos in PLANTED.items():
            self.assertEqual(self.failing(check), sorted(repos), check)
        self.assertEqual(len(rs.gaps(self.card)), sum(len(v) for v in PLANTED.values()))

    def test_all_nine_repos_scored_on_every_check(self):
        self.assertEqual(len(self.card["repos"]), 9)
        for repo, v in self.card["repos"].items():
            self.assertEqual(set(v["checks"]), set(PLANTED), repo)

    def test_na_is_not_pass(self):
        ci = self.card["repos"]["ci-pipeline"]["checks"]["scanner-current"]
        self.assertEqual(ci["status"], "n.a.")
        self.assertIn("not reported", ci["detail"])
        self.assertEqual(self.card["repos"]["mobile-app"]["checks"]["release-scanned"]["status"], "pass")
        self.assertEqual(self.card["repos"]["payments-api"]["checks"]["release-scanned"]["status"], "n.a.")

    def test_every_gap_has_a_proposal_and_owner(self):
        for g in rs.gaps(self.card):
            self.assertTrue(g["proposal"] and g["team"] in ("ledger", "platform", "growth", "mobile"), g)

    def test_merged_stale_branches_stated_as_no_data(self):
        self.assertTrue(any("stale" in x for x in self.card["no_data"]))


class TestSecondRun(unittest.TestCase):
    def test_second_run_shows_what_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reports"
            # Last month: ci-pipeline had CODEOWNERS and auth-service required the gate.
            data = json.loads(SETTINGS.read_text(encoding="utf-8-sig"))
            last = copy.deepcopy(data)
            for r in last["repos"]:
                if r["repo"] == "ci-pipeline":
                    r["codeowners"] = True
                if r["repo"] == "auth-service":
                    r["protected"][0]["required_checks"].append("sonar/quality-gate")
            old = Path(tmp) / "settings-last-month.json"
            old.write_text(json.dumps(last), encoding="utf-8")
            cfg_old = write_config(tmp, {"repos.settings": f'{{ kind = "file", path = {toml_path(old)} }}'},
                                   output_dir=out.as_posix(), name="old.toml")
            cfg_now = write_config(tmp, output_dir=out.as_posix(), name="now.toml")

            code, stdout, err = run_script("repo-standards", "--config", cfg_old, "--save")
            self.assertEqual(code, 0, stdout + err)
            self.assertIn("first run", stdout)
            saved = out / "repo-standards-2026-09-01.json"
            self.assertTrue(saved.is_file())

            code, stdout, err = run_script("repo-standards", "--config", cfg_now, "--json")
            self.assertEqual(code, 0, stdout + err)
            changes = json.loads(stdout)["changes"]
            got = sorted((c["repo"], c["check"], c["before"], c["after"]) for c in changes)
            self.assertEqual(got, [("auth-service", "gate-required", "pass", "fail"),
                                   ("ci-pipeline", "codeowners", "pass", "fail")])
            code, stdout, err = run_script("repo-standards", "--config", cfg_now, "--fact", "repo-standards.changes")
            self.assertEqual(stdout.strip(), "2", err)
            # nothing but the scorecard was written
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["repo-standards-2026-09-01.json"])

    def test_no_previous_means_first_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = write_config(tmp, output_dir=(Path(tmp) / "empty").as_posix())
            code, stdout, err = run_script("repo-standards", "--config", cfg, "--fact", "repo-standards.changes")
            self.assertEqual((code, stdout.strip()), (0, "n/a"), err)


class TestSampleReport(unittest.TestCase):
    def test_baseline_report_lists_every_gap(self):
        text = BASELINE.read_text(encoding="utf-8")
        gaps = [l for l in text.split("## Gaps by owning team", 1)[1].split("## ", 1)[0].splitlines()
                if l.startswith("| ") and not l.startswith("| Team")]
        found = {(cells[2].strip(), cells[3].strip()) for cells in (l.split("|") for l in gaps)}
        for check, repos in PLANTED.items():
            for repo in repos:
                self.assertIn((repo, check), found)

    def test_baseline_checks_pass(self):
        code, out, err = run_script("claims-check", BASELINE, "--config", EXAMPLE)
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("drift-check", BASELINE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("leak-check", BASELINE)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
