"""E15, ops-calendar: real events, TODO due dates, credential expiry, people dates, shout-out draft.

Done when (plans/riva-todo-features.md): the 90-day view includes a planted token
expiry and a planted anniversary; the shout-out is a draft file only. Planted
(mock-data/README.md): CRED-02 expires 2026-10-19; lee-park's 5-year anniversary on
2026-09-21; sam-okafor opted out (anniversary and birthday in the window) and must
not appear anywhere.
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import REPO, load_script, run_script, toml_path, write_config

od = load_script("ops-dates")
EXAMPLE = str(REPO / "helm.config.example.toml")
REPORT = REPO / "tests" / "baseline" / "ops-calendar.md"
DRAFT = REPO / "tests" / "baseline" / "ops-calendar-shout-outs.md"


class TestForwardView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = od.compute(EXAMPLE, 90, "private")

    def test_planted_token_expiry_is_in_the_view(self):
        creds = [i for i in self.res["items"] if i["type"] == "credential"]
        self.assertEqual([(c["id"], c["date"], c["days_left"]) for c in creds], [("CRED-02", "2026-10-19", 48)])
        self.assertEqual(self.res["facts"]["ops.credentials-in-window.90d"], 1)

    def test_planted_anniversary_is_in_the_view(self):
        ann = [p for p in self.res["people_dates"] if p["kind"] == "anniversary"]
        self.assertEqual([(p["person_id"], p["date"], p["years"]) for p in ann], [("lee-park", "2026-09-21", 5)])
        self.assertIn("lee-park 5-year work anniversary", [i["title"] for i in self.res["items"]])
        bdays = [p["person_id"] for p in self.res["people_dates"] if p["kind"] == "birthday"]
        self.assertEqual(bdays, ["devi-menon"])

    def test_opted_out_person_appears_nowhere(self):
        self.assertNotIn("sam-okafor", json.dumps(self.res))
        self.assertEqual(self.res["facts"]["ops.opted-out-skipped.90d"], 1)
        self.assertNotIn("sam-okafor", od.shout_outs(self.res))

    def test_todo_due_dates_and_freeze(self):
        self.assertEqual(self.res["facts"]["ops.todo-due-in-window.90d"], 12)
        titles = [i["title"] for i in self.res["items"]]
        self.assertIn("Release freeze 2026-09-14 to 2026-09-27", titles)
        self.assertTrue(any(t.startswith("T-004 due:") for t in titles))

    def test_vendor_notice_is_merged_not_counted_twice(self):
        dw = [i for i in self.res["items"] if "Datawatch" in i["title"] and i["type"] == "vendor"]
        self.assertEqual(len(dw), 1)
        self.assertIn("vendors:datawatch", dw[0]["also"])

    def test_internal_tier_reads_no_private_source(self):
        res = od.compute(EXAMPLE, 14, "internal")
        self.assertFalse(set(res["sources_read"]) & set(od.PRIVATE_KEYS))
        self.assertEqual(res["tier"], "internal")
        self.assertFalse(res["people_dates"])
        self.assertNotIn("commitment", {i["type"] for i in res["items"]})

    def test_fact_cli(self):
        code, out, err = run_script("ops-dates", "--fact", "ops.credential-days-left.CRED-02")
        self.assertEqual((code, out.strip()), (0, "48"), err)


class TestOptOutRule(unittest.TestCase):
    def test_opted_out_birthday_is_left_out_and_none_is_stated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "dates.json"
            p.write_text(json.dumps({"as_of": "2026-09-01", "people": [
                {"person_id": "a-one", "start_date": "2020-09-05", "birthday": "09-06", "opt_out": True, "source": "x:1"},
                {"person_id": "b-two", "start_date": "2025-09-05", "opt_out": False, "source": "x:2"},
            ]}), encoding="utf-8")
            cfg = write_config(tmp, {"people.dates": f'{{ kind = "file", path = {toml_path(p)} }}',
                                     "credentials.expiry": '{ kind = "none" }'})
            res = od.compute(str(cfg), 30, "private")
        self.assertEqual([(x["person_id"], x["years"]) for x in res["people_dates"]], [("b-two", 1)])
        self.assertNotIn("a-one", json.dumps(res))
        self.assertIn("credentials.expiry", res["no_data"])


class TestShoutOutDraft(unittest.TestCase):
    def test_draft_is_a_file_only_and_matches_the_script(self):
        code, out, err = run_script("ops-dates", "--horizon", "90", "--shout-outs")
        self.assertEqual(code, 0, err)
        self.assertEqual(DRAFT.read_text(encoding="utf-8").replace("\r\n", "\n"), out.replace("\r\n", "\n"))
        self.assertIn("DRAFT ONLY", out)
        self.assertNotIn("sam-okafor", out)

    def test_script_never_writes_or_posts(self):
        src = (REPO / "scripts" / "ops-dates.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"write_text|open\([^)]*['\"][wax]|urlopen|requests\.|smtplib", src))


class TestBaselineReport(unittest.TestCase):
    def test_view_lists_the_planted_items_and_not_the_opt_out(self):
        text = REPORT.read_text(encoding="utf-8")
        cal = text.split("## Forward calendar", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(cal, r"\| 2026-10-19 \| `CRED-02`")
        self.assertRegex(cal, r"\| 2026-09-21 \| lee-park 5-year work anniversary")
        for p in (REPORT, DRAFT):
            self.assertNotIn("sam-okafor", p.read_text(encoding="utf-8"))
        self.assertIn("Tier: private", text)

    def test_claims_and_drift_checks_pass(self):
        code, out, err = run_script("claims-check", REPORT)
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("drift-check", REPORT, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    unittest.main()
