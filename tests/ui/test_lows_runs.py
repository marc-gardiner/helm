"""Regression tests for the low findings of the 2026-11-30 UI test pass: runs and request input
(.untracked/ui-test/lows-triage.md). Each test failed against main at 2d7ed5e.
  BadInput        security #11 / runs #14 (wrong types), runs #11 and #15 (events), security #13
  RunResults      runs #16 (deleted reports), #17 (--share it can't follow), #19 (record with no id),
                  usability U24 (a report naming another config isn't claims-checked)
No model, no network (the fake `claude`).
"""

import json
import os
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import BASELINE, Running  # noqa: E402

from helm_ui import runs  # noqa: E402

FAKE = str(Path(__file__).resolve().parent / "fake_claude.py")


def set_mode(mode, **extra):
    os.environ[runs.FAKE_ENV] = FAKE
    os.environ["FAKE_CLAUDE_MODE"] = mode
    os.environ.update(extra)


def clear_mode():
    for k in (runs.FAKE_ENV, "FAKE_CLAUDE_MODE", "FAKE_CLAUDE_DELETE"):
        os.environ.pop(k, None)


def run_to_end(r, args="", timeout=60):
    """Plan and start an ops-calendar run over HTTP; return its record once it has ended."""
    status, _, body = r.client.request("POST", "/api/runs/plan", {"skill": "ops-calendar", "args": args})
    p = json.loads(body)
    assert status == 200 and not p.get("refused"), p
    rec = json.loads(r.client.request("POST", "/api/runs", {"plan_id": p["plan_id"]})[2])
    end = time.time() + timeout
    while rec["id"] in runs._active:
        if time.time() > end:
            raise AssertionError("run did not end")
        time.sleep(0.2)
    return r.client.get_json(f"/api/runs/{rec['id']}")[1]["record"]


class BadInput(unittest.TestCase):
    def setUp(self):
        set_mode("success")

    def tearDown(self):
        clear_mode()

    def test_wrong_types_are_400_not_500(self):
        with Running(reports=[BASELINE / "leads-note.md"]) as r:
            c = r.client
            for body in ({"skill": 5}, {"skill": "ops-calendar", "args": 5},
                         {"skill": "ops-calendar", "args": ["all"]}, {"skill": "ops-calendar", "model": 5},
                         {"skill": ["ops-calendar"]}):
                status, _, out = c.request("POST", "/api/runs/plan", body)
                self.assertEqual(status, 400, (body, out))
                self.assertIn("must be text", json.loads(out)["error"])
            status, _, out = c.request("POST", "/api/share/leads-note.md", {"audience": ["leads"]})
            self.assertEqual(status, 400, out)

    def test_unicode_line_breaks_and_controls_are_refused(self):
        with Running(reports=[]) as r:
            for args in ("all second", "all x", "all\u0085x", "all\x7f", "all‮x", "all​x"):
                status, _, out = r.client.request("POST", "/api/runs/plan", {"skill": "ops-calendar", "args": args})
                self.assertEqual(status, 400, (repr(args), out))
            status, _, out = r.client.request("POST", "/api/runs/plan", {"skill": "ops-calendar", "args": "90 é"})
            self.assertEqual(status, 200, out)

    def test_budget_must_be_a_real_amount(self):
        with Running(reports=[]) as r:
            for budget in (True, False, "1e-300", 0.001, [1], {"x": 1}):
                status, _, out = r.client.request("POST", "/api/runs/plan",
                                                  {"skill": "ops-calendar", "budget_usd": budget})
                self.assertEqual(status, 400, (budget, out))
            for budget, want in ((0.01, 0.01), ("2.5", 2.5), (3, 3.0)):
                status, _, out = r.client.request("POST", "/api/runs/plan",
                                                  {"skill": "ops-calendar", "budget_usd": budget})
                self.assertEqual((status, json.loads(out)["budget_usd"]), (200, want), out)

    def test_events_for_an_unknown_run_is_a_plain_404(self):
        with Running(reports=[]) as r:
            status, headers, body = r.client.request("GET", "/api/runs/20990101-000000-abcdef/events")
            self.assertEqual(status, 404)
            self.assertNotIn("event-stream", headers.get("Content-Type", ""))
            self.assertEqual(json.loads(body)["error"], "no such run")

    def test_events_from_must_be_a_whole_number(self):
        with Running(reports=[]) as r:
            rec = run_to_end(r)
            for bad in ("abc", "-3", "1.5", "%C2%B2"):
                status, _, body = r.client.request("GET", f"/api/runs/{rec['id']}/events?from={bad}")
                self.assertEqual(status, 400, (bad, body))
            status, _, body = r.client.request("GET", f"/api/runs/{rec['id']}/events?from=0")
            self.assertEqual(status, 200)
            lines = [l for l in body.decode("utf-8").split("\n\n") if l.startswith("event: line")]
            self.assertEqual(len(lines), len(set(lines)))  # no line sent twice


class RunResults(unittest.TestCase):
    def tearDown(self):
        clear_mode()

    def test_a_deleted_report_is_listed_and_warned(self):
        with Running(reports=[BASELINE / "leads-note.md"]) as r:
            set_mode("delete", FAKE_CLAUDE_DELETE=str(r.out / "leads-note.md"))
            rec = run_to_end(r)
        self.assertEqual(rec["deleted"], ["leads-note.md"])
        self.assertTrue(any("deleted" in w and "leads-note.md" in w for w in rec["warnings"]), rec["warnings"])

    def test_share_it_cannot_follow_is_said(self):
        with Running(reports=[]) as r:
            set_mode("success")
            for args, word in (("all --share board", "board"), ("all --share", "no audience"),
                               ("all --share=nobody", "nobody")):
                rec = run_to_end(r, args)
                self.assertTrue(any("share-check" in w and word in w for w in rec["warnings"]), (args, rec["warnings"]))
                self.assertTrue(all("share" not in c for c in rec["checks"].values()))
            rec = run_to_end(r, "all --share leads")
            self.assertFalse(any("share-check" in w for w in rec["warnings"]), rec["warnings"])
            self.assertTrue(all("share" in c for c in rec["checks"].values()))
        self.assertEqual(runs.share_request("all 'x --share leads")[0], None)
        self.assertIn("quote", runs.share_request("all 'x --share leads")[1])
        self.assertEqual(runs.share_request("all"), (None, None))

    def test_record_without_id_takes_its_file_name(self):
        with Running(reports=[]) as r:
            folder = r.out / ".helm-ui" / "runs"
            folder.mkdir(parents=True)
            (folder / "20261101-000001-aaaaaa.json").write_text(json.dumps({"skill": "x", "status": "done"}))
            (folder / "20261101-000002-bbbbbb.json").write_text(json.dumps({"id": 5, "skill": "y", "status": "done"}))
            ids = [x["id"] for x in r.client.get_json("/api/runs")[1]["runs"]]
            self.assertEqual(ids, ["20261101-000002-bbbbbb", "20261101-000001-aaaaaa"])
            status, rec = r.client.get_json("/api/runs/20261101-000001-aaaaaa")
            self.assertEqual((status, rec["record"]["skill"]), (200, "x"))

    def test_report_naming_another_config_is_not_claims_checked(self):
        with Running(reports=[]) as r:
            set_mode("other-config")
            rec = run_to_end(r)
            c = rec["checks"]["ops-calendar.md"]
            self.assertTrue(c["claims"]["other_config"])  # was "ok": claims-check ran under this config
            self.assertIsNone(c["claims"]["ok"])
            self.assertEqual(c["claims"]["config"], "example")
            self.assertIn("drift", c)
            self.assertEqual(rec["status"], "done")
            self.assertTrue(any("another config" in w for w in rec["warnings"]), rec["warnings"])
            # and the report's own page agrees
            self.assertEqual(r.client.get_json("/api/checks/ops-calendar.md")[1]["claims"]["state"], "other config")
            set_mode("success")
            rec = run_to_end(r)
            self.assertTrue(rec["checks"]["ops-calendar.md"]["claims"]["ok"])
            self.assertFalse(rec["warnings"])


if __name__ == "__main__":
    unittest.main()
