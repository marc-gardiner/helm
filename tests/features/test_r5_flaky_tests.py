"""ROADMAP item 5: a flaky-test source key.

Done when: `quality.flaky-tests` is a defined key with a fictional fixture;
`quality-review` reports the flake rate per team and repo, the worst tests and the
quarantined count; `tech-debt` prices flaky tests as interest on its 1-5 scale with
the rule written down; every figure comes from scripts/flaky-tests.py. The numbers
here are recomputed from the fixture independently of the script.
"""

import json
import tempfile
import unittest
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from helm_test_support import REPO, load_script, run_script, toml_path, write_config

fl = load_script("flaky-tests")
kit = load_script("script_kit")
EXAMPLE = REPO / "helm.config.example.toml"
DATA = json.loads((REPO / "mock-data" / "quality" / "flaky-tests.json").read_text(encoding="utf-8"))
SAMPLE = REPO / "tests" / "baseline" / "quality-review-flaky.md"
DEBT_SAMPLE = REPO / "tests" / "baseline" / "tech-debt-paydown.md"


def pct(f, r):
    return float((Decimal(100 * f) / Decimal(r)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


class TestScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = fl.analyse(kit.config(str(EXAMPLE)))
        cls.f = fl.facts(cls.a)

    def test_totals_and_team_rates_match_the_fixture(self):
        tests = DATA["tests"]
        runs, fails = sum(t["runs"] for t in tests), sum(t["flaky_failures"] for t in tests)
        self.assertEqual((self.f["flaky.tests"], self.f["flaky.runs"], self.f["flaky.failures"]),
                         (len(tests), runs, fails))
        self.assertEqual(self.f["flaky.rate-pct"], pct(fails, runs))
        for team in {t["team"] for t in tests}:
            mine = [t for t in tests if t["team"] == team]
            r, fa = sum(t["runs"] for t in mine), sum(t["flaky_failures"] for t in mine)
            self.assertEqual(self.f[f"flaky.team.{team}.rate-pct"], pct(fa, r), team)
            self.assertEqual(self.f[f"flaky.team.{team}.quarantined"], sum(t["quarantined"] for t in mine), team)
        for repo in {t["repo"] for t in tests}:
            mine = [t for t in tests if t["repo"] == repo]
            self.assertEqual(self.f[f"flaky.repo.{repo}.rate-pct"],
                             pct(sum(t["flaky_failures"] for t in mine), sum(t["runs"] for t in mine)), repo)

    def test_planted_results(self):
        f = self.f
        self.assertEqual(f["flaky.rate-pct"], 3.8)
        self.assertEqual({t: f[f"flaky.team.{t}.rate-pct"] for t in ("growth", "ledger", "mobile", "platform")},
                         {"growth": 5.6, "ledger": 2.9, "mobile": 2.5, "platform": 1.2})
        self.assertEqual(f["flaky.worst-ids"], ["FT-01", "FT-02", "FT-07", "FT-03", "FT-11"])
        self.assertEqual(f["flaky.quarantined-ids"], ["FT-02", "FT-05", "FT-08", "FT-11"])
        self.assertEqual(f["flaky.chronic-ids"], ["FT-01", "FT-02", "FT-05", "FT-11"])
        self.assertEqual(f["flaky.no-owner-ids"], ["FT-05"])
        self.assertEqual(f["flaky.owner-elsewhere-ids"], ["FT-06", "FT-13"])

    def test_interest_rule(self):
        D = Decimal
        self.assertEqual([fl.interest(x) for x in (None, D(0), D("0.1"), D("1.99"), D(2), D(5), D("5.01"), D(40))],
                         [1, 1, 2, 2, 3, 3, 4, 4])
        self.assertEqual({t: self.f[f"flaky.team.{t}.interest"] for t in ("growth", "ledger", "mobile", "platform")},
                         {"growth": 4, "ledger": 3, "mobile": 3, "platform": 2})

    def test_teams_rank_as_in_quality_signals(self):
        qs = json.loads((REPO / "mock-data" / "quality" / "quality-signals.json").read_text(encoding="utf-8"))["squads"]
        theirs = sorted(qs, key=lambda s: -qs[s][-1]["flaky_test_rate_pct"])
        mine = sorted(self.a["teams"], key=lambda t: -self.a["teams"][t]["failures"] / self.a["teams"][t]["runs"])
        self.assertEqual(mine, theirs)

    def test_no_data_is_never_zero(self):
        with tempfile.TemporaryDirectory() as d:
            for entry in ('{ kind = "none" }', '{ kind = "mcp", server = "ci", notes = "flaky test list" }'):
                cfg = write_config(d, {"quality.flaky-tests": entry})
                for fid in ("flaky.rate-pct", "flaky.team.growth.interest", "flaky.quarantined"):
                    code, out, err = run_script("flaky-tests", "--config", cfg, "--fact", fid)
                    self.assertEqual((code, out.strip()), (0, "no data for quality.flaky-tests"), entry + err)

    def test_bad_record_stops_the_run(self):
        with tempfile.TemporaryDirectory() as d:
            data = json.loads(json.dumps(DATA))
            data["tests"][0]["flaky_failures"] = data["tests"][0]["runs"] + 1
            p = Path(d) / "flaky.json"
            p.write_text(json.dumps(data), encoding="utf-8")
            cfg = write_config(d, {"quality.flaky-tests": '{ kind = "file", path = ' + toml_path(p) + " }"})
            code, out, err = run_script("flaky-tests", "--config", cfg, "--fact", "flaky.rate-pct")
            self.assertEqual(code, 1)
            self.assertIn("more flaky failures", err)
            self.assertNotIn("Traceback", err)

    def test_fact_cli(self):
        code, out, err = run_script("flaky-tests", "--config", EXAMPLE, "--fact", "flaky.worst-ids")
        self.assertEqual((code, out.strip()), (0, "FT-01, FT-02, FT-07, FT-03, FT-11"), err)


class TestKeyAndSkills(unittest.TestCase):
    def test_key_is_defined_internal_and_in_the_group(self):
        src = (REPO / "docs" / "SOURCES.md").read_text(encoding="utf-8")
        section = src.split("### `quality.flaky-tests`", 1)[1].split("\n### ", 1)[0]
        self.assertIn("Tier: internal", section)
        self.assertIn("Drop fields: none", section)
        self.assertIn("`quality.flaky-tests`", src.split("## Groups", 1)[1].split("## Item", 1)[0])

    def test_skills_name_the_key(self):
        for skill in ("quality-review", "tech-debt"):
            text = (REPO / ".claude" / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            data = text.split("## Data it reads", 1)[1].split("\n## ", 1)[0]
            self.assertIn("`quality.flaky-tests`", data, skill)
            self.assertIn("python scripts/flaky-tests.py", text, skill)
            self.assertNotIn("`quality.*`", text, skill)  # named, not a widened group
        debt = (REPO / ".claude" / "skills" / "tech-debt" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("**Flaky tests as interest.**", debt)
        self.assertIn("### `flaky` mode", (REPO / ".claude" / "skills" / "quality-review" / "SKILL.md").read_text(
            encoding="utf-8"))

    def test_sample_reports(self):
        for report, tier in ((SAMPLE, "internal"), (DEBT_SAMPLE, "private")):
            text = report.read_text(encoding="utf-8")
            self.assertIn(f"Tier: {tier}", text)
            self.assertIn("`quality.flaky-tests`", text.splitlines()[3])
            code, out, err = run_script("claims-check", report, "--config", EXAMPLE)
            self.assertEqual(code, 0, out + err)
            self.assertNotIn("UNCHECKED", out)
            code, out, err = run_script("drift-check", report, "--dir", REPO / "tests" / "baseline")
            self.assertEqual(code, 0, out + err)
        code, out, err = run_script("share-check", SAMPLE, "--share", "leads", "--config", EXAMPLE)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
