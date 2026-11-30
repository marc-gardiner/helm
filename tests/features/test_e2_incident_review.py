"""E2, incident-review: escalations treated as incidents (scripts/escalation-stats.py).

Done when (plans/todo-list-features.md): on fixtures, the done / open / stale counts
match a script; one planted unrouted alert and one planted pickup breach are
reported. The expected values are the ones mock-data/README.md "Planted for tests"
states. tests/baseline/incident-review-escalations.md is a skill run of
`incident-review escalations` on the example config; the tests check that it names
the planted items and that its figures pass claims-check and drift-check.
"""

import datetime as dt
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from helm_test_support import FIXTURES, REPO, clean_config, load_script, run_script, write_config

REPORT = REPO / "tests" / "baseline" / "incident-review-escalations.md"
README = (REPO / "mock-data" / "README.md").read_text(encoding="utf-8")
es = load_script("escalation-stats")
rp = load_script("report_parts")
cc = load_script("check-config")


def facts(*args):
    code, out, err = run_script("escalation-stats", "--facts", *args)
    assert code == 0, out + err
    return dict(line.split("\t", 1) for line in out.splitlines())


class TestPlantedFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = facts()

    def test_policy_breaches(self):
        self.assertIn("exactly 1: **ESC-107** (P1, 2.25 h vs 1 h)", README)
        self.assertEqual(self.f["escalations.pickup-breaches"], "1")
        self.assertEqual(self.f["escalations.p1-pickup-breaches"], "1")
        self.assertEqual(self.f["escalations.pickup-breach-keys"], "ESC-107")
        self.assertEqual(self.f["escalations.ESC-107.pickup-hours"], "2.25")
        self.assertEqual(self.f["escalations.update-gap-keys"], "ESC-105")
        self.assertEqual(self.f["escalations.ESC-105.longest-update-gap-hours"], "40.0")
        self.assertEqual(self.f["escalations.no-channel-keys"], "ESC-110")

    def test_counts_and_cuts(self):
        self.assertEqual(self.f["escalations.count"], "13")
        self.assertEqual(self.f["escalations.open"], "1")
        self.assertEqual((self.f["escalations.by-priority.P1"], self.f["escalations.by-priority.P2"]), ("5", "8"))
        want = {"bug": "6", "integration": "3", "performance": "2", "data": "1", "outage": "1"}
        self.assertEqual({t: self.f[f"escalations.by-type.{t}"] for t in want}, want)
        self.assertEqual({t: self.f[f"escalations.by-team.{t}"] for t in ("ledger", "platform", "mobile")},
                         {"ledger": "5", "platform": "4", "mobile": "4"})

    def test_action_follow_through_matches_readme(self):
        self.assertIn("**done 4** (LED-110, LED-111, LED-104, PLT-202), **open 3** (LED-112, PLT-205, MOB-402), "
                      "**stale 3** (LED-103, PLT-206, MOB-403), **never tracked 3**", README)
        self.assertEqual(self.f["reviews.actions"], "13")
        for status, n, keys in (("done", "4", "LED-110, LED-111, LED-104, PLT-202"),
                                ("open", "3", "LED-112, PLT-205, MOB-402"),
                                ("stale", "3", "LED-103, PLT-206, MOB-403"),
                                ("never-tracked", "3", "REV-02#2, REV-03#3, REV-04#2")):
            self.assertEqual(self.f[f"reviews.actions-{status}"], n, status)
            self.assertEqual(self.f[f"reviews.actions-{status}-list"], keys, status)

    def test_follow_through_recomputed_independently(self):
        # The same rule, written again here from the fixtures, gives the script's counts.
        tickets = {t["key"]: t for t in json.loads((REPO / "mock-data/work/tickets.json").read_text(encoding="utf-8-sig"))["tickets"]}
        reviews = json.loads((REPO / "mock-data/incidents/reviews.json").read_text(encoding="utf-8-sig"))["reviews"]
        today = dt.date(2026, 9, 1)
        counts = {"done": 0, "open": 0, "stale": 0, "never-tracked": 0}
        for r in reviews:
            for a in r["actions"]:
                t = tickets.get(a.get("ticket"))
                if t is None:
                    counts["never-tracked"] += 1
                elif t["status_category"] == "done":
                    counts["done"] += 1
                elif (today - dt.date.fromisoformat(t["updated"])).days >= 30:
                    counts["stale"] += 1
                else:
                    counts["open"] += 1
        self.assertEqual(counts, {k: int(self.f[f"reviews.actions-{k}"]) for k in counts})

    def test_alerts(self):
        self.assertEqual((self.f["alerts.unrouted"], self.f["alerts.unrouted-ids"]), ("1", "AL-07"))
        self.assertEqual((self.f["alerts.noisy"], self.f["alerts.noisy-ids"]), ("1", "AL-06"))
        # experimentation-platform is one of the three planted ownership conflicts
        self.assertEqual(self.f["alerts.owner-conflict-ids"], "AL-06, AL-08")

    def test_oncall_cover_vs_leave(self):
        self.assertEqual(self.f["oncall.leave-clashes"], "1")
        self.assertEqual(self.f["oncall.leave-clash-weeks"], "2026-09-08 platform primary")
        self.assertEqual(self.f["oncall.unassigned-weeks"], "2026-09-15")

    def test_escalation_path(self):
        self.assertEqual(self.f["escalations.trigger-miss-keys"], "ESC-107")
        self.assertEqual([self.f[f"escalations.severity.SEV-{n}"] for n in (1, 2, 3)], ["1", "4", "8"])

    def test_fact_prints_only_the_value(self):
        code, out, err = run_script("escalation-stats", "--fact", "escalations.pickup-breach-keys")
        self.assertEqual((code, out.strip()), (0, "ESC-107"), err)
        code, out, err = run_script("escalation-stats", "--fact", "no.such.fact")
        self.assertEqual(code, 1)

    def test_never_prints_display_names_or_customer_fields(self):
        names = json.loads((REPO / "mock-data/people/names.json").read_text(encoding="utf-8-sig"))
        for args in ((), ("--json",)):
            code, out, err = run_script("escalation-stats", *args)
            self.assertEqual(code, 0, err)
            for n in [*names["people"].values(), *names["customers"]]:
                if " " in n:
                    self.assertNotIn(n, out, (args, n))
            self.assertNotIn("customer_impact", out)


class TestNoDataAndSnapshot(unittest.TestCase):
    def test_none_key_is_reported_not_guessed(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"alerts.rules": '{ kind = "none" }'})
            code, out, err = run_script("escalation-stats", "--config", cfg)
            self.assertEqual(code, 0, err)
            self.assertIn("no data for alerts.rules", out)
            self.assertNotIn("AL-07", out)
            code, out, err = run_script("escalation-stats", "--config", cfg, "--fact", "alerts.unrouted")
            self.assertEqual(code, 1)
            self.assertIn("no data for alerts.rules", err)

    def test_routing_reads_a_snapshot_when_one_is_in_output_dir(self):
        code, out, _ = run_script("escalation-stats", "--config", clean_config())  # HB-209: not the real output_dir
        self.assertIn("snapshot: no snapshot", out)
        with tempfile.TemporaryDirectory() as t:
            shutil.copy(FIXTURES / "snapshot" / "world-model.json", Path(t) / "world-model-2026-09-01.json")
            cfg = write_config(t, output_dir=Path(t).as_posix())
            code, out, err = run_script("escalation-stats", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            rows = {r["id"]: r for r in json.loads(out)["alerts"]}
        self.assertTrue(rows["AL-06"]["snapshot"]["conflict"])
        self.assertTrue(rows["AL-07"]["snapshot"].get("missing"))


class TestBaselineReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = REPORT.read_text(encoding="utf-8")
        cls.parsed = rp.read_report(REPORT)
        cls.body = cls.text.split("## Figures")[0]

    def test_planted_items_are_reported(self):
        for item in ("ESC-107", "AL-07", "ESC-105", "ESC-110", "AL-06", "2026-09-08"):
            self.assertIn(item, self.body, item)
        self.assertIn("Done 4 · open 3 · stale 3 · never tracked 3", self.body)
        self.assertIn("no snapshot", self.body)

    def test_header_tier_is_the_strictest_source(self):
        meta = cc.load_source_meta()
        tiers = [meta[k]["tier"] for k in self.parsed["sources"]]
        self.assertEqual(self.parsed["tier"], cc.strictest_tier(tiers))
        self.assertEqual(self.parsed["config"], "example")

    def test_every_figure_has_a_script_check(self):
        self.assertTrue(self.parsed["figures"])
        for row in self.parsed["figures"]:
            self.assertTrue(row["check"].startswith("python scripts/"), row)

    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", REPORT)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 wrong", out)

    def test_drift_check_passes(self):
        code, out, err = run_script("drift-check", REPORT, "--dir", REPORT.parent)
        self.assertEqual(code, 0, out + err)

    def test_no_customer_name(self):
        names = json.loads((REPO / "mock-data/people/names.json").read_text(encoding="utf-8-sig"))
        for c in names["customers"]:
            self.assertNotIn(c.lower(), self.text.lower())


if __name__ == "__main__":
    unittest.main()
