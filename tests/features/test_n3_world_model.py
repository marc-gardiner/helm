"""N3 world-model: the ownership snapshot (plans/todo-list-features.md, N3 and Formats C).

Done when: on fixtures with three planted conflicts, all three are listed with their
sources; the snapshot is written to output_dir, never the repo. Also: checkout-flow is
unowned, roster drift is jo-reyes / sam-okafor, ids only, answers carry forward, and
the sample report's figures pass claims-check.
"""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script, write_config

wm = load_script("world-model")
cs = load_script("check-snapshot")
kit = load_script("script_kit")
BASELINE = REPO / "tests" / "baseline" / "world-model-build.md"

PLANTED = {
    "repo:payments-api": ({"ledger", "platform"}, ["CODEOWNERS:payments-api:1", "team-topology.yaml:11"]),
    "path:mobile-app/sdk/analytics/": ({"growth", "mobile"}, ["CODEOWNERS:mobile-app:7", "team-topology.yaml:21"]),
    "system:experimentation-platform": ({"growth", "platform"},
                                        ["repo-page:experimentation-platform", "data-flow-diagram:v4"]),
}


def build(out_dir=None):
    cfg = kit.config(str(REPO / "helm.config.example.toml"))
    return wm.build(cfg)


class TestSnapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = build()

    def test_passes_check_snapshot(self):
        self.assertEqual(cs.check(json.loads(json.dumps(self.snap))), [])

    def test_three_planted_conflicts_with_sources(self):
        got = {c["unit"]: c for c in self.snap["conflicts"]}
        self.assertEqual(set(got), set(PLANTED))
        for unit, (teams, refs) in PLANTED.items():
            self.assertEqual(set(got[unit]["teams"]), teams)
            text = " | ".join(got[unit]["claims"])
            for ref in refs:
                self.assertIn(ref, text, unit)
            self.assertTrue(got[unit]["ask"].strip(), unit)
            u = next(x for x in self.snap["units"] if x["id"] == unit)
            self.assertIsNone(u["owner_team"])

    def test_who_to_ask_names_the_leads(self):
        got = {c["unit"]: c["ask"] for c in self.snap["conflicts"]}
        self.assertIn("priya-raman", got["repo:payments-api"])
        self.assertIn("tomas-guerrero", got["repo:payments-api"])
        self.assertIn("kai-nakamura", got["path:mobile-app/sdk/analytics/"])

    def test_checkout_flow_is_unowned(self):
        self.assertEqual([u["unit"] for u in self.snap["unowned"]], ["system:checkout-flow"])
        u = next(x for x in self.snap["units"] if x["id"] == "system:checkout-flow")
        self.assertIsNone(u["owner_team"])
        self.assertEqual(u["claims"], [])

    def test_roster_drift(self):
        d = self.snap["roster_drift"]
        self.assertEqual([x["id"] for x in d["in_claims_not_on_roster"]], ["jo-reyes"])
        self.assertEqual([x["id"] for x in d["on_roster_not_in_claims"]], ["sam-okafor"])
        self.assertEqual(d["team_mismatch"], [])
        self.assertNotIn("jo-reyes", {p["id"] for p in self.snap["people"]})

    def test_stale_repo_claim(self):
        self.assertEqual([s["repo"] for s in self.snap["stale_claims"]], ["legacy-billing"])

    def test_ids_only_no_display_names(self):
        names = json.loads((REPO / "mock-data" / "people" / "names.json").read_text(encoding="utf-8-sig"))
        text = json.dumps(self.snap, ensure_ascii=False).lower()
        for name in names["people"].values():
            self.assertNotIn(name.lower(), text)
        self.assertNotIn("marc gardiner", text)

    def test_agreed_units_get_their_owner(self):
        u = {x["id"]: x for x in self.snap["units"]}
        self.assertEqual(u["system:payment-intents-api"]["owner_team"], "ledger")
        self.assertEqual(u["repo:auth-service"]["owner_team"], "platform")


class TestWrite(unittest.TestCase):
    def test_written_to_output_dir_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reports"
            cfg = write_config(tmp, output_dir=out.as_posix())
            code, stdout, err = run_script("world-model", "--config", cfg, "--write")
            self.assertEqual(code, 0, stdout + err)
            files = list(out.glob("world-model-*.json"))
            self.assertEqual([f.name for f in files], ["world-model-2026-09-01.json"])
            code, stdout, err = run_script("check-snapshot", files[0])
            self.assertEqual(code, 0, stdout + err)
            self.assertIn("3 conflict(s)", stdout)
        tracked = subprocess.run(["git", "ls-files", "*world-model-*.json"], cwd=REPO,
                                 capture_output=True, text=True).stdout.split()
        self.assertEqual([t for t in tracked if not t.startswith("tests/fixtures/")], [])

    def test_answer_is_carried_forward(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reports"
            cfg = write_config(tmp, output_dir=out.as_posix())
            run_script("world-model", "--config", cfg, "--write")
            path = out / "world-model-2026-09-01.json"
            snap = json.loads(path.read_text(encoding="utf-8"))
            unit = next(u for u in snap["units"] if u["id"] == "repo:payments-api")
            unit["answer"] = {"owner_team": "ledger", "source": "1:1 with both leads (test)", "date": "2026-09-01"}
            path.write_text(json.dumps(snap), encoding="utf-8")
            code, stdout, err = run_script("world-model", "--config", cfg, "--write")
            self.assertEqual(code, 0, stdout + err)
            snap = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(cs.check(snap), [])
            unit = next(u for u in snap["units"] if u["id"] == "repo:payments-api")
            self.assertEqual(unit["owner_team"], "ledger")
            self.assertNotIn("repo:payments-api", [c["unit"] for c in snap["conflicts"]])
            code, stdout, _ = run_script("world-model", "--config", cfg, "--fact", "world-model.answers")
            self.assertEqual(stdout.strip(), "1")


class TestFacts(unittest.TestCase):
    def test_fact_values(self):
        want = {"world-model.conflicts": "3", "world-model.unowned": "1",
                "world-model.claims-not-on-roster": "jo-reyes", "world-model.roster-not-in-claims": "sam-okafor"}
        with tempfile.TemporaryDirectory() as tmp:
            cfg = write_config(tmp, output_dir=(Path(tmp) / "out").as_posix())
            for fact, value in want.items():
                code, out, err = run_script("world-model", "--config", cfg, "--fact", fact)
                self.assertEqual((code, out.strip()), (0, value), err)


class TestSampleReport(unittest.TestCase):
    def test_baseline_report(self):
        self.assertTrue(BASELINE.is_file())
        text = BASELINE.read_text(encoding="utf-8")
        self.assertIn("Tier: private", text)
        for unit, (_teams, refs) in PLANTED.items():
            label = unit.split(":", 1)[1]
            row = next((l for l in text.splitlines() if l.startswith("|") and label in l), "")
            for ref in refs:
                self.assertIn(ref, row, unit)
        self.assertIn("checkout-flow", text)
        self.assertIn("jo-reyes", text)
        self.assertIn("sam-okafor", text)

    def test_baseline_claims_and_drift(self):
        code, out, err = run_script("claims-check", BASELINE, "--config", REPO / "helm.config.example.toml")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("UNCHECKED", out)
        code, out, err = run_script("drift-check", BASELINE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
