"""The world-model snapshot check (scripts/check-snapshot.py, plan Formats C).

tests/fixtures/snapshot/world-model.json is valid; world-model-bad.json plants one
unit whose claims disagree but whose owner_team is set and which is missing from
conflicts. Other faults are made in memory from the valid snapshot.
"""

import copy
import json
import unittest

from helm_test_support import FIXTURES, load_script, run_script

SNAP = FIXTURES / "snapshot"
cs = load_script("check-snapshot")
GOOD = json.loads((SNAP / "world-model.json").read_text(encoding="utf-8"))


def unit(snap, uid):
    return next(u for u in snap["units"] if u["id"] == uid)


class TestFixtures(unittest.TestCase):
    def test_valid_snapshot_passes(self):
        code, out, err = run_script("check-snapshot", SNAP / "world-model.json")
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 error(s); 5 unit(s), 2 conflict(s)", out)

    def test_planted_bad_snapshot_fails(self):
        code, out, err = run_script("check-snapshot", SNAP / "world-model-bad.json")
        self.assertEqual(code, 1, out + err)
        self.assertIn("so owner_team must be null, not 'growth'", out)
        self.assertIn("but the unit is not in conflicts", out)
        self.assertIn("2 error(s)", out)


class TestRule(unittest.TestCase):
    def errors_after(self, change):
        snap = copy.deepcopy(GOOD)
        change(snap)
        return cs.check(snap)

    def test_agreeing_claims_must_set_the_owner(self):
        errs = self.errors_after(lambda s: unit(s, "payments-api").update(owner_team=None))
        self.assertTrue(any("every claim says 'ledger'" in e for e in errs), errs)

    def test_answer_decides_the_owner(self):
        errs = self.errors_after(lambda s: unit(s, "payments-api/webhooks").update(owner_team="platform"))
        self.assertTrue(any("an answer says 'ledger', but owner_team is 'platform'" in e for e in errs), errs)

    def test_answer_needs_a_date(self):
        errs = self.errors_after(lambda s: unit(s, "payments-api/webhooks")["answer"].pop("date"))
        self.assertTrue(any("answer must be" in e for e in errs), errs)

    def test_no_claims_means_no_owner(self):
        errs = self.errors_after(lambda s: unit(s, "legacy-reports").update(owner_team="ledger"))
        self.assertTrue(any("no claims and no answer" in e for e in errs), errs)

    def test_agreed_unit_listed_as_a_conflict(self):
        errs = self.errors_after(lambda s: s["conflicts"].append({"unit": "payments-api", "claims": [], "ask": "x"}))
        self.assertTrue(any("every claim agrees, but the unit is listed in conflicts" in e for e in errs), errs)


class TestSchema(unittest.TestCase):
    def errors_after(self, change):
        snap = copy.deepcopy(GOOD)
        change(snap)
        return cs.check(snap)

    def test_unknown_team_type(self):
        errs = self.errors_after(lambda s: s["teams"][0].update(type="squad"))
        self.assertTrue(any("type 'squad' is not one of" in e for e in errs), errs)

    def test_owner_must_be_a_known_team(self):
        errs = self.errors_after(lambda s: s["repos"][0].update(owner_team="payments"))
        self.assertTrue(any("owner_team 'payments' is not in teams" in e for e in errs), errs)

    def test_missing_list_and_bad_date(self):
        def change(s):
            del s["workstreams"]
            s["as_of"] = "1 Sept"
        errs = self.errors_after(change)
        self.assertIn("'workstreams' is missing or not a list", errs)
        self.assertIn("as_of is missing or not an ISO date (YYYY-MM-DD)", errs)

    def test_archived_must_be_a_bool(self):
        errs = self.errors_after(lambda s: s["repos"][2].update(archived="yes"))
        self.assertTrue(any("archived should be bool" in e for e in errs), errs)

    def test_conflict_names_a_real_unit(self):
        errs = self.errors_after(lambda s: s["conflicts"][0].update(unit="nope"))
        self.assertTrue(any("unit 'nope' is not in units" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
