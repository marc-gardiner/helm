"""E7 knowledge-map: bus-factor data through the loader, teaching pairs as the transfer plan.

Done when (plans/todo-list-features.md): the pilot finds the same at-risk systems
as the hand-run report, or explains each difference. The real-data pilot runs from
the department's own workspace; here the mode is tested on mock data:
scripts/bus-factor.py reproduces the hand-run report's effective bus factors
(tests/baseline/knowledge-map-all.md), reads a real-shaped export through a
`fields` map (tests/configs/fields-map.toml), gives every at-risk system a
teaching pair, checks owners against the claims or a snapshot, and its --compare
finds a difference when there is one. The sample run
(tests/baseline/knowledge-map-teaching-pairs.md) passes the trust checks.
"""

import json
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, clean_config, run_script, write_config

HAND_RUN = REPO / "tests" / "baseline" / "knowledge-map-all.md"
SAMPLE = REPO / "tests" / "baseline" / "knowledge-map-teaching-pairs.md"
FIELDS_MAP = REPO / "tests" / "configs" / "fields-map.toml"


def bus_factor(*args):
    if "--config" not in args:  # HB-209: never the real output_dir, which may hold a snapshot
        args = ("--config", clean_config(), *args)
    code, out, err = run_script("bus-factor", "--json", *args)
    assert code == 0, out + err
    return json.loads(out)


def engineers():
    return {e["id"]: e for e in json.loads((REPO / "mock-data/career/engineers.json")
                                           .read_text(encoding="utf-8-sig"))["engineers"]}


class TestEffectiveBusFactor(unittest.TestCase):
    def test_matches_the_hand_run_report(self):
        f = bus_factor()["facts"]
        expected = {"payment-intents-api": 0.5, "ci-cd-pipeline": 0.5, "data-warehouse-and-pipelines": 0.5,
                    "auth-service": 1.5, "settlement-engine": 1.5, "experimentation-platform": 1.5,
                    "mobile-release-pipeline": 1.5}
        for sid, eff in expected.items():
            self.assertEqual(f[f"knowledge.effective.{sid}"], eff, sid)
        self.assertEqual((f["knowledge.hard-bf1"], f["knowledge.one-away"]), (3, 4))

    def test_no_retention_data_skips_the_flight_risk_adjustment(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"career.retention-signals": '{ kind = "none" }'})
            out = bus_factor("--config", cfg)
        self.assertIn("no data for career.retention-signals: flight-risk adjustment skipped", out["notes"])
        self.assertEqual(out["facts"]["knowledge.effective.experimentation-platform"], 2)


class TestFieldsMap(unittest.TestCase):
    def test_a_real_shaped_export_reads_through_the_loader(self):
        out = bus_factor("--config", FIELDS_MAP)
        ids = [s["id"] for s in out["systems"]]
        self.assertEqual(sorted(ids), ["ci-cd-pipeline", "mobile-release-pipeline", "payment-intents-api"])
        f = out["facts"]
        self.assertEqual(f["knowledge.effective.payment-intents-api"], 0.5)
        self.assertEqual(f["knowledge.effective.ci-cd-pipeline"], 0.5)
        self.assertEqual(f["knowledge.effective.mobile-release-pipeline"], 1.5)
        squads = {s["id"]: s["squad"] for s in out["systems"]}
        self.assertEqual(squads["ci-cd-pipeline"], "platform")  # `owning_teams` renamed to `squad`
        self.assertEqual(f["knowledge.teacher.ci-cd-pipeline"], "tomas-guerrero")  # `holders` -> `primary`


class TestTeachingPairs(unittest.TestCase):
    def test_every_at_risk_system_has_a_pair(self):
        eng = engineers()
        out = bus_factor()
        for s in out["systems"]:
            if s["tier"] == "ok":
                continue
            self.assertIn(s["teacher"], s["primary"], s["id"])
            self.assertTrue(s["learner"], s["id"])
            self.assertNotEqual(s["learner"], s["teacher"], s["id"])
            self.assertNotEqual(eng.get(s["learner"], {}).get("flight_risk"), "high", s["id"])

    def test_no_secondary_picks_a_squad_engineer(self):
        f = bus_factor()["facts"]
        learner = f["knowledge.learner.data-warehouse-and-pipelines"]
        e = engineers()[learner]
        self.assertEqual(e["squad"], "growth")
        self.assertIn(e["level"], ("E3", "E4", "E5"))

    def test_high_risk_primary_teaches(self):
        self.assertEqual(bus_factor()["facts"]["knowledge.teacher.experimentation-platform"], "bella-cruz")


class TestOwnerCheck(unittest.TestCase):
    def test_conflict_from_the_claims(self):
        out = bus_factor()
        self.assertEqual(out["ownership_basis"], "claims")
        self.assertIn("no snapshot: owner team checked against org.ownership-claims", out["notes"])
        claims = {s["id"]: s["owner_claims"] for s in out["systems"]}
        self.assertEqual(claims["experimentation-platform"], "conflict (growth vs platform)")
        self.assertEqual(claims["payment-intents-api"], "agreed")

    def test_a_snapshot_in_output_dir_is_used(self):
        # A snapshot check-snapshot.py passes, with the unit id written the way world-model.py writes it
        # (`system:<id>`); team_data reads only a valid one (HB-218, HB-219).
        snap = {"as_of": "2026-09-01", "sources": [], "people": [], "repos": [], "workstreams": [],
                "teams": [{"id": "growth", "name": "Growth", "alias": "", "type": "stream-aligned", "lead_id": ""}],
                "units": [{"id": "system:experimentation-platform", "kind": "system", "repo": "", "path": "",
                           "workstream": "", "owner_team": "growth",
                           "claims": [{"source": "x", "owner_team": "growth"}]}], "conflicts": []}
        with tempfile.TemporaryDirectory() as t:
            Path(t, "world-model-2026-09-01.json").write_text(json.dumps(snap), encoding="utf-8")
            cfg = write_config(t, output_dir=Path(t).as_posix())
            out = bus_factor("--config", cfg)
        self.assertEqual(out["ownership_basis"], "snapshot")
        claims = {s["id"]: s["owner_claims"] for s in out["systems"]}
        self.assertEqual(claims["experimentation-platform"], "agreed")
        self.assertEqual(claims["payment-intents-api"], "unclaimed")


class TestCompare(unittest.TestCase):
    def test_same_systems_as_the_hand_run_report(self):
        out = bus_factor("--compare", HAND_RUN)
        self.assertEqual((out["compare"]["missing"], out["compare"]["extra"]), ([], []))
        self.assertEqual(len(out["compare"]["same"]), 7)

    def test_a_difference_is_found(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, "hand.md")
            p.write_text(HAND_RUN.read_text(encoding="utf-8").replace("mobile-release-pipeline", "mrp"),
                         encoding="utf-8")
            out = bus_factor("--compare", p)
        self.assertEqual(out["compare"]["missing"], ["mobile-release-pipeline"])
        self.assertEqual(out["facts"]["knowledge.compare.missing"], 1)


class TestSampleRun(unittest.TestCase):
    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", SAMPLE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unchecked", out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", SAMPLE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_every_at_risk_system_is_in_the_transfer_plan(self):
        text = SAMPLE.read_text(encoding="utf-8")
        plan = text[text.index("## Transfer plan"):text.index("## Differences")]
        for s in bus_factor()["systems"]:
            if s["tier"] != "ok":
                self.assertIn(f"| {s['id']} | {s['teacher']} |", plan, s["id"])

    def test_differences_are_explained(self):
        text = SAMPLE.read_text(encoding="utf-8")
        self.assertIn("## Differences from the hand-run report", text)


if __name__ == "__main__":
    unittest.main()
