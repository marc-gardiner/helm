"""E21 tech-debt: the paydown plan check — lead, reviewer, cover, or "gap", and the seniority rule.

Done when (plans/riva-todo-features.md): each package shows lead, reviewer, cover,
or "gap". scripts/paydown-check.py reads the paydown plan in quality.tech-debt;
this test checks every package has all three cells, the planted gaps are found
(PD-05 no reviewer; PD-01 and PD-05 no cover; PD-01 led by Ledger's most senior
engineer with no cover), the seniority rule uses career.engineers levels, the
domain owner comes from org.ownership-claims (the payments-api conflict) or a
snapshot when one is in output_dir, and the sample report passes the trust checks.
"""

import json
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, clean_config, run_script, write_config

SAMPLE = REPO / "tests" / "baseline" / "tech-debt-paydown.md"


def check(*args):
    if "--config" not in args:  # HB-209: never the real output_dir, which may hold a snapshot
        args = ("--config", clean_config(), *args)
    code, out, err = run_script("paydown-check", "--json", *args)
    assert code == 0, out + err
    return json.loads(out)


def by_id(out):
    return {p["id"]: p for p in out["packages"]}


class TestEveryPackage(unittest.TestCase):
    def test_lead_reviewer_cover_or_gap(self):
        out = check()
        self.assertEqual(len(out["packages"]), 4)
        for p in out["packages"]:
            for role in ("lead", "reviewer", "cover"):
                self.assertTrue(p[role], f"{p['id']} {role} is empty")

    def test_planted_gaps(self):
        p = by_id(check())
        self.assertEqual(p["PD-05"]["reviewer"], "gap")
        self.assertEqual((p["PD-01"]["cover"], p["PD-05"]["cover"]), ("gap", "gap"))
        self.assertEqual(p["PD-03"]["cover"], "nadia-rahman")
        f = check()["facts"]
        self.assertEqual((f["paydown.reviewer-gaps"], f["paydown.cover-gaps"], f["paydown.cover-gaps-needed"]),
                         (1, 2, 1))

    def test_reviewer_who_is_the_lead_is_a_gap(self):
        src = json.loads((REPO / "mock-data/quality/tech-debt.json").read_text(encoding="utf-8-sig"))
        src["paydown"]["packages"][1]["reviewer_id"] = src["paydown"]["packages"][1]["lead_id"]
        with tempfile.TemporaryDirectory() as t:
            f = Path(t, "td.json")
            f.write_text(json.dumps(src), encoding="utf-8")
            cfg = write_config(t, {"quality.tech-debt": f"{{ kind = \"file\", path = '{f.as_posix()}' }}"})
            p = by_id(check("--config", cfg))
        self.assertEqual(p["PD-03"]["reviewer"], "gap")


class TestSeniority(unittest.TestCase):
    def test_most_senior_uses_engineer_levels(self):
        p = by_id(check())
        self.assertEqual(p["PD-01"]["most_senior"], "yes")   # sam-okafor, Ledger's only E4
        self.assertEqual(p["PD-06"]["most_senior"], "yes")   # bella-cruz, Growth's only E4
        self.assertEqual(p["PD-03"]["most_senior"], "no")    # owen-blake E3; lee-park is E4
        self.assertEqual(p["PD-05"]["most_senior"], "no")
        self.assertIn("most senior leads it and nobody covers their escalations", p["PD-01"]["flags"])
        self.assertEqual(p["PD-06"]["flags"], [])  # most senior, but a cover is named

    def test_dropped_performance_field_is_not_read(self):
        code, out, err = run_script("paydown-check", "--json")
        self.assertNotIn("performance", out)


class TestDomainOwner(unittest.TestCase):
    def test_from_claims_with_the_conflict_named(self):
        out = check()
        self.assertEqual(out["ownership_basis"], "claims")
        p = by_id(out)
        self.assertEqual(p["PD-01"]["domain_status"], "conflict (ledger vs platform)")
        self.assertEqual(p["PD-01"]["owner"], "ledger")  # the debt item's squad
        self.assertEqual(p["PD-03"]["domain_status"], "agreed")

    def test_snapshot_wins_when_present(self):
        # A snapshot check-snapshot.py passes, named and with unit ids the way world-model.py writes
        # them (`world-model-<date>.json`, `repo:<id>`); team_data reads only that (HB-218, HB-219).
        snap = {"as_of": "2026-09-01", "sources": [], "people": [], "repos": [], "workstreams": [],
                "teams": [{"id": "platform", "name": "Platform", "alias": "", "type": "platform", "lead_id": ""}],
                "units": [{"id": "repo:payments-api", "kind": "repo", "repo": "payments-api", "path": "",
                           "workstream": "", "owner_team": "platform",
                           "claims": [{"source": "a", "owner_team": "platform"}]}], "conflicts": []}
        with tempfile.TemporaryDirectory() as t:
            Path(t, "world-model-2026-09-01.json").write_text(json.dumps(snap), encoding="utf-8")
            cfg = write_config(t, output_dir=Path(t).as_posix())
            out = check("--config", cfg)
        self.assertEqual(out["ownership_basis"], "snapshot")
        p = by_id(out)
        self.assertEqual(p["PD-01"]["owner"], "platform")
        self.assertEqual(p["PD-01"]["most_senior"], "no")  # lee-park is Platform's E4
        self.assertIn("lead is on ledger, not the owning team", p["PD-01"]["flags"])

    def test_no_plan_is_said(self):
        src = json.loads((REPO / "mock-data/quality/tech-debt.json").read_text(encoding="utf-8-sig"))
        src.pop("paydown")
        with tempfile.TemporaryDirectory() as t:
            f = Path(t, "td.json")
            f.write_text(json.dumps(src), encoding="utf-8")
            cfg = write_config(t, {"quality.tech-debt": f"{{ kind = \"file\", path = '{f.as_posix()}' }}"})
            out = check("--config", cfg)
        self.assertEqual(out["packages"], [])
        self.assertTrue(any("no paydown plan" in n for n in out["notes"]))


class TestSampleReport(unittest.TestCase):
    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", SAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unchecked", out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", SAMPLE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_every_package_row_shows_three_roles(self):
        rows = [l for l in SAMPLE.read_text(encoding="utf-8").splitlines() if l.startswith("| PD-")]
        self.assertEqual(len(rows), 4)
        for row in rows:
            cells = [c.strip().strip("*") for c in row.strip("|").split("|")]
            for cell in cells[4:7]:
                self.assertTrue(cell, row)


if __name__ == "__main__":
    unittest.main()
