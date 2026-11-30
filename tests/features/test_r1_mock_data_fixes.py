"""Roadmap item 1: the eight mock-data fixes, each guarded by scripts/check-fixtures.py.

Done when: check-fixtures passes on mock-data/ with no warnings, and breaking any of
the eight fixes on a copy of mock-data/ makes it fail with a message naming the rule.
Every test edits a throwaway copy (`--data`); nothing is written inside the repo.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helm_test_support import ENV, REPO

SCRIPT = REPO / "scripts" / "check-fixtures.py"


def check_fixtures(data_dir=None, strict=False):
    args = [sys.executable, str(SCRIPT)] + (["--data", str(data_dir)] if data_dir else []) + (["--strict"] if strict else [])
    r = subprocess.run(args, cwd=REPO, capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")


class Copy:
    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "mock-data"
        shutil.copytree(REPO / "mock-data", self.root)
        return self

    def __exit__(self, *exc):
        self._tmp.cleanup()

    def edit(self, rel, fn):
        p = self.root / rel
        data = json.loads(p.read_text(encoding="utf-8"))
        fn(data)
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def fails_with(test, rel, fn, text):
    with Copy() as c:
        c.edit(rel, fn)
        code, out = check_fixtures(c.root)
    test.assertEqual(code, 1, out)
    test.assertIn(text, out)


class TestCleanRun(unittest.TestCase):
    def test_passes_strict_with_no_warnings(self):
        code, out = check_fixtures(strict=True)
        self.assertEqual(code, 0, out)
        self.assertIn("0 failed, 0 warnings", out)


class TestLeadReadiness(unittest.TestCase):
    def test_label_against_the_rule_fails(self):
        def f(d):
            d["leads"]["kai-nakamura"]["promotion_readiness"] = "not yet"
        fails_with(self, "career/lead-levels.json", f, "kai-nakamura promotion_readiness follows the ladder rule")

    def test_override_needs_a_reason(self):
        def f(d):
            d["leads"]["dana-whitfield"]["readiness_override"]["reason"] = ""
        fails_with(self, "career/lead-levels.json", f, "dana-whitfield readiness_override has a reason")

    def test_tomas_not_yet_rests_on_the_current_level_clause(self):
        def f(d):
            d["leads"]["tomas-guerrero"]["current_level_solid"] = True
        fails_with(self, "career/lead-levels.json", f, "tomas-guerrero promotion_readiness follows the ladder rule")


class TestWatchList(unittest.TestCase):
    def test_kai_off_the_list_warns(self):
        with Copy() as c:
            c.edit("career/retention-signals.json",
                   lambda d: d.update(watch_list=[w for w in d["watch_list"] if w["person"] != "kai-nakamura"]))
            code, out = check_fixtures(c.root, strict=True)
        self.assertEqual(code, 1, out)
        self.assertIn("lead kai-nakamura has retention_risk 'medium'", out)


class TestDatawatch(unittest.TestCase):
    def test_pricing_must_make_the_contract_cost(self):
        def f(d):
            next(v for v in d["vendors"] if v["id"] == "datawatch")["pricing"]["per_seat_usd"] = 470
        fails_with(self, "vendors/vendors.json", f, "datawatch annual_cost_usd = platform fee + seats x seat price")

    def test_stated_saving_must_match_the_pricing(self):
        def f(d):
            next(v for v in d["vendors"] if v["id"] == "datawatch")["right_size"]["to_seats"] = 100
        fails_with(self, "vendors/vendors.json", f, "datawatch right_size.annual_cost_usd at 100 seats")

    def test_passthrough_line_names_the_vendor_back(self):
        fails_with(self, "finops/cloud-spend.json", lambda d: d.pop("passthrough_lines"),
                   "datawatch billed via cloud line 'observability_passthrough' names it back")


class TestSavingsPlan(unittest.TestCase):
    def test_run_rate_saving_is_derived_from_the_discount(self):
        def f(d):
            d["commitments"][0]["saving_vs_run_rate_monthly_usd"] = 15000
        fails_with(self, "finops/commitments.json", f, "saving_vs_run_rate_monthly_usd = extra coverage x eligible x d")

    def test_waste_note_gap_is_checked(self):
        def f(d):
            d["note"] = d["note"].replace("leaves ~$6.4k/month (~3%)", "leaves ~$0.0k/month (~0%)")
        fails_with(self, "finops/waste.json", f, "gap left after waste + Savings Plan + search RI ($k/month)")


class TestPlatformShaped(unittest.TestCase):
    def test_count_in_org_notes_is_checked(self):
        def f(d):
            d["notes"] = [n.replace("Three platform-shaped", "Two platform-shaped") for n in d["notes"]]
        fails_with(self, "org.json", f, "org.json notes: platform-shaped capabilities in stream teams")


class TestDemand(unittest.TestCase):
    def test_squad_split_must_sum_to_size(self):
        def f(d):
            d["candidates"][1]["squad_split"]["platform"] = 6
        fails_with(self, "planning/roadmap-candidates.json", f, "pricing-revamp squad_split sums to size_sprints")

    def test_multi_squad_candidate_needs_a_split(self):
        fails_with(self, "planning/roadmap-candidates.json", lambda d: d["candidates"][2].pop("squad_split"),
                   "soc2-type2 has a squad_split")

    def test_paydown_counted_once(self):
        def f(d):
            d["demand_summary"]["feature_demand_sprints"] = 81
        fails_with(self, "planning/roadmap-candidates.json", f, "feature_demand_sprints = total - debt paydown")

    def test_old_ratio_claim_is_rejected(self):
        def f(d):
            d["fy27_headcount_ask"]["rationale"] += " Demand is ~1.2x debt-adjusted capacity."
        fails_with(self, "hiring/pipeline.json", f, "fy27_headcount_ask.rationale: no demand / capacity ratio")


if __name__ == "__main__":
    unittest.main()
