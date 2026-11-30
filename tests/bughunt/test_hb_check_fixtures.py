"""Bug-hunt repros: scripts/check-fixtures.py wrong numbers it accepts and valid fixtures it can't read (batch 2).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION.md.
Every test works on a copy of mock-data/ in a temporary folder (`--data`); nothing is
written inside the repo.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "check-fixtures.py"
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def check_fixtures(data_dir):
    r = subprocess.run([sys.executable, str(SCRIPT), "--data", str(data_dir)], cwd=REPO,
                       capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")


class FixtureCopy:
    """A throwaway copy of mock-data/ with helpers to edit it."""

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "mock-data"
        shutil.copytree(REPO / "mock-data", self.root)
        return self

    def __exit__(self, *exc):
        self._tmp.cleanup()

    def edit_json(self, rel, fn):
        p = self.root / rel
        data = json.loads(p.read_text(encoding="utf-8"))
        fn(data)
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def set_cadence(self, lead, cadence):
        p = self.root / "leads" / f"{lead}.md"
        text, n = re.subn(r"(?m)^one_on_one_cadence: .*$", f"one_on_one_cadence: {cadence}",
                          p.read_text(encoding="utf-8"))
        assert n == 1, lead
        p.write_text(text, encoding="utf-8")


class TestHB018(unittest.TestCase):
    @bughunt
    def test_annualised_attrition_one_point_off_fails(self):  # HB-018: tol=1 accepts an attrition rate 1 point off the rows
        # 3 leavers over 8 months, 27 people -> 16.7%, which rounds to 17.
        with FixtureCopy() as fx:
            code, out = check_fixtures(fx.root)
            self.assertEqual(code, 0, "harness problem — the unchanged copy should pass:\n" + out)
        for wrong in (16, 18):
            with self.subTest(annualised_rate_pct=wrong), FixtureCopy() as fx:
                fx.edit_json("career/retention-signals.json",
                             lambda d: d["attrition_ytd"].__setitem__("annualised_rate_pct", wrong))
                code, out = check_fixtures(fx.root)
                self.assertEqual(code, 1, f"annualised_rate_pct = {wrong} (rows give 16.7 -> 17) was accepted:\n{out}")
                self.assertIn("FAIL  career/retention-signals.json: attrition_ytd.annualised_rate_pct", out)


class TestHB019(unittest.TestCase):
    @bughunt
    def test_quarterly_meeting_is_valid(self):  # HB-019: a valid cadence other than daily/weekly/fortnightly/monthly is called a broken fixture
        # A 60-minute quarterly meeting adds ~0.08 h/week; the stated ~7.5 h/week still holds.
        with FixtureCopy() as fx:
            fx.edit_json("meetings.json", lambda d: d["meetings"].append({
                "id": "qbr-prep", "name": "QBR prep", "cadence": "quarterly", "duration_min": 60,
                "attendees": ["marc", "VP"], "purpose": "QBR deck", "decisions_owned": [],
                "marc_attends": True}))
            code, out = check_fixtures(fx.root)
            self.assertEqual(code, 0, out)

    @bughunt
    def test_one_on_one_cadence_in_hours_is_valid(self):  # HB-019: a 1:1 cadence written in hours crashes with AttributeError
        # 1 hour instead of 45 min for Tomas: ~7.9 h/week, inside the ~7.5 claim's tolerance.
        with FixtureCopy() as fx:
            fx.set_cadence("tomas-guerrero", "weekly, Thursdays 1 hour")
            code, out = check_fixtures(fx.root)
            self.assertNotIn("Traceback", out)
            self.assertEqual(code, 0, out)

    @bughunt
    def test_monthly_one_on_ones_are_not_counted_as_weekly(self):  # HB-019: a monthly 1:1 is counted as weekly, so a wrong hours claim passes
        # Dana, Priya and Tomas monthly: Marc's real load is ~6.3 h/week, so "~7.5" is wrong.
        with FixtureCopy() as fx:
            fx.set_cadence("dana-whitfield", "monthly, Wednesdays 30 min")
            fx.set_cadence("priya-raman", "monthly, Mondays 30 min")
            fx.set_cadence("tomas-guerrero", "monthly, Thursdays 45 min")
            code, out = check_fixtures(fx.root)
            self.assertEqual(code, 1, "the ~7.5 h/week claim is ~1.2 h too high and was accepted:\n" + out)
            self.assertIn("FAIL  meetings.json: observations: Marc's recurring hours/week", out)


if __name__ == "__main__":
    unittest.main()
