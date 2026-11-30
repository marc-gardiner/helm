"""N8 ramp-tracker: each goal shows done / open / no evidence, with the evidence's source.

Done when (plans/riva-todo-features.md): each goal shows done / open / no evidence, with
the source of the evidence. The planted G60-3 has no evidence. The report is private.
Item 3 (a pull-request source key): time to the plan owner's first merged PR, from
`code.pull-requests`. Planted: ci-pipeline#72, merged 2026-07-15, 9 days after the
2026-07-06 start (inside day 30).
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, run_script, toml_path, write_config

BASELINE = REPO / "tests" / "baseline" / "ramp-tracker-marc.md"
EXPECTED = {"G30-1": "done", "G30-2": "done", "G60-1": "done", "G60-2": "open", "G60-3": "no evidence",
            "G90-1": "open", "G90-2": "open", "G90-3": "open"}


def result(*extra):
    code, out, err = run_script("ramp-tracker", "--json", *extra)
    assert code == 0, out + err
    return json.loads(out)


class TestStatuses(unittest.TestCase):
    def test_each_goal_status_matches_the_plant(self):
        res = result()
        self.assertEqual({g["goal_id"]: g["status"] for g in res["goals"]}, EXPECTED)
        f = res["facts"]
        self.assertEqual((f["ramp.done"], f["ramp.open"], f["ramp.no-evidence"]), (3, 4, 1))
        self.assertEqual(f["ramp.no-evidence-goals"], "G60-3")
        self.assertEqual(f["ramp.G60-2.progress"], "1 of 4")

    def test_every_piece_of_evidence_has_a_source(self):
        for g in result()["goals"]:
            for e in g["evidence"]:
                self.assertTrue(e["source"], f"{g['goal_id']}: {e['id']} has no source")
            if g["status"] == "done":
                self.assertTrue(any(e["done"] for e in g["evidence"]), g["goal_id"])

    def test_a_matching_calendar_series_counts_as_evidence(self):
        events = json.loads((REPO / "mock-data/calendar/events.json").read_text(encoding="utf-8-sig"))
        events["events"].append({
            "start": "2026-09-02T10:00", "end": "2026-09-02T10:30", "title": "Delivery risk review (cross-squad)",
            "organizer_id": "marc", "attendee_count": 6, "recurring": True, "series_id": "delivery-risk",
            "my_response": "organizer", "focus_block": False, "source": "evt-test-1"})
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "events.json"
            p.write_text(json.dumps(events), encoding="utf-8")
            cfg = write_config(t, {"calendar.events": f"{{ kind = \"file\", path = {toml_path(p)} }}"})
            res = result("--config", cfg)
        g = next(g for g in res["goals"] if g["goal_id"] == "G60-3")
        self.assertEqual(g["status"], "done")
        self.assertEqual(g["evidence"][0]["source"], "evt-test-1")

    def test_no_todo_source_means_no_evidence_not_a_guess(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"commitments.todo": '{ kind = "none" }'})
            res = result("--config", cfg)
        self.assertEqual(res["no_data"], ["commitments.todo"])
        self.assertEqual(res["facts"]["ramp.done"], 0)

    def test_time_to_first_merged_pr(self):
        f = result()["facts"]
        self.assertEqual((f["ramp.first-pr"], f["ramp.first-pr-merged"], f["ramp.first-pr-days"],
                          f["ramp.first-pr-phase"], f["ramp.prs-merged"]),
                         ("ci-pipeline#72", "2026-07-15", 9, "day 30", 1))

    def test_same_plan_shape_for_a_new_engineer(self):
        # Point plan.onboarding at a joiner's plan: nothing else changes.
        plan = json.loads((REPO / "mock-data/plan/onboarding.json").read_text(encoding="utf-8-sig"))
        plan.update({"owner_id": "pris-vahl", "plan_start": "2026-07-13"})
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "plan.json"
            p.write_text(json.dumps(plan), encoding="utf-8")
            cfg = write_config(t, {"plan.onboarding": f"{{ kind = \"file\", path = {toml_path(p)} }}"})
            f = result("--config", cfg)["facts"]
            self.assertEqual((f["ramp.first-pr"], f["ramp.first-pr-days"]), ("auth-service#409", 7))
            # someone with no PR merged since the start: "none merged", never 0
            plan.update({"owner_id": "vp-morgan"})
            p.write_text(json.dumps(plan), encoding="utf-8")
            f = result("--config", cfg)["facts"]
            self.assertEqual((f["ramp.first-pr-days"], f["ramp.prs-merged"]), ("none merged", 0))

    def test_no_pull_request_source_says_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"code.pull-requests": '{ kind = "none" }'})
            code, out, err = run_script("ramp-tracker", "--config", cfg, "--fact", "ramp.first-pr-days")
        self.assertEqual(out.strip(), "no data for code.pull-requests")

    def test_no_plan_says_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = write_config(t, {"plan.onboarding": '{ kind = "none" }'})
            code, out, err = run_script("ramp-tracker", "--config", cfg, "--fact", "ramp.goals")
        self.assertEqual(out.strip(), "no data for plan.onboarding")


class TestSampleReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BASELINE.read_text(encoding="utf-8")

    def goal_rows(self):
        section = self.text.split("## Goals", 1)[1].split("## ", 1)[0]
        return [l for l in section.splitlines() if re.match(r"\| G\d0-\d ", l)]

    def test_every_goal_row_has_a_status_and_cites_its_evidence(self):
        rows = self.goal_rows()
        self.assertEqual(len(rows), 8)
        for row in rows:
            cells = [c.strip() for c in row.strip("|").split("|")]
            goal, evidence, status = cells[0], cells[4], cells[5]
            self.assertTrue(status.startswith(EXPECTED[goal]), f"{goal}: {status}")
            if EXPECTED[goal] == "no evidence":
                self.assertTrue(evidence.startswith("none"), goal)
            else:
                self.assertRegex(evidence, r"\(todo\.md:\d+\)", goal)

    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", BASELINE)
        self.assertEqual(code, 0, out + err)

    def test_report_is_private_and_the_share_step_refuses_it(self):
        self.assertIn("Tier: private", self.text)
        code, out, err = run_script("share-check", BASELINE, "--share", "manager")
        self.assertEqual(code, 1, out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", BASELINE, "--dir", BASELINE.parent)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
