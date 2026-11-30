"""Bug-hunt repros, lane B batch 1: escalation-stats (incident-review E2) and the feature tests that
read the example config's output_dir.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md.
Every test builds its config and fixtures in a temporary folder (HB-209 copies the
tracked repo files there); nothing is written inside the repo.
"""

import datetime as dt
import importlib.util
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
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)
NAMES = json.loads((REPO / "mock-data" / "people" / "names.json").read_text(encoding="utf-8-sig"))


def config(folder, sources=None):
    """The example config with each `key = entry` in `sources` replaced, written to folder/config.toml."""
    text = EXAMPLE
    for key, entry in (sources or {}).items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        text, n = pat.subn(lambda _m: f'"{key}" = {entry}', text)
        assert n == 1, key
    p = Path(folder) / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(script, *args, cwd=REPO, repo=REPO):
    r = subprocess.run([sys.executable, str(repo / "scripts" / f"{script}.py"), *map(str, args)], cwd=cwd,
                       capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def escalation_stats():
    spec = importlib.util.spec_from_file_location("escalation_stats_hb", REPO / "scripts" / "escalation-stats.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


POLICY = json.loads((REPO / "mock-data" / "policies" / "incident.json").read_text(encoding="utf-8-sig"))


class TestHB205(unittest.TestCase):
    @bughunt
    def test_resolved_escalation_pickup_does_not_grow_with_today(self):  # HB-205: no first_response -> pickup runs to today even when resolved
        es = escalation_stats()
        esc = {"key": "ESC-900", "priority": "P2", "severity": "SEV-3", "team": "ledger", "type": "bug",
               "created": "2026-08-20T09:00:00Z", "resolved": "2026-08-20T10:00:00Z", "updates": [],
               "channel": "#esc-900"}  # resolved after 1 hour; nobody logged a first response
        rows = []
        for today in (dt.date(2026, 9, 1), dt.date(2026, 10, 1)):
            now = dt.datetime.combine(today, dt.time(0, 0), tzinfo=dt.timezone.utc)
            rows.append(es.escalation_rows([esc], POLICY, now)[0])
        self.assertEqual(rows[0]["pickup_hours"], rows[1]["pickup_hours"], "a closed escalation's pickup changed with today")
        self.assertFalse(rows[0]["pickup_breach"], "resolved inside the 4 h P2 SLA, yet flagged as a pickup breach")


class TestHB206(unittest.TestCase):
    @bughunt
    def test_timestamps_without_an_offset_are_read_not_a_traceback(self):  # HB-206: a naive ISO timestamp on an open escalation crashes
        with tempfile.TemporaryDirectory() as t:
            data = json.loads((REPO / "mock-data" / "incidents" / "escalations.json").read_text(encoding="utf-8-sig"))
            for e in data["escalations"]:
                if e["key"] == "ESC-113":  # the open one: measured to today
                    e["created"], e["first_response"] = "2026-08-28T13:00:00", "2026-08-28T14:00:00"
                    e["updates"] = [u.rstrip("Z") for u in e.get("updates") or []]
            p = Path(t) / "escalations.json"
            p.write_text(json.dumps(data, indent=2), encoding="utf-8")
            cfg = config(t, {"incidents.escalations": f"{{ kind = \"file\", path = '{p.as_posix()}' }}"})
            code, out, err = run("escalation-stats", "--config", cfg, "--fact", "escalations.count")
            self.assertNotIn("Traceback", err)
            self.assertEqual((code, out.strip()), (0, "13"), err)
            code, out, err = run("escalation-stats", "--config", cfg, "--fact", "escalations.ESC-113.pickup-hours")
            self.assertEqual((code, out.strip()), (0, "1.0"), err)  # read as UTC, the README's rule


class TestHB207(unittest.TestCase):
    @bughunt
    def test_rota_display_names_never_reach_the_output(self):  # HB-207: with people.names none, rota names are printed as they are
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"people.names": '{ kind = "none" }'})
            for args in (("--json",), ()):
                code, out, err = run("escalation-stats", "--config", cfg, *args)
                self.assertEqual(code, 0, err)
                for pid, name in NAMES["people"].items():
                    self.assertNotIn(name, out, f"display name of {pid} in the output {args}")


class TestHB208(unittest.TestCase):
    @bughunt
    def test_leave_clashes_are_left_out_when_names_cannot_be_matched(self):  # HB-208: people.names none -> "0 leave clashes", a false all-clear
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"people.names": '{ kind = "none" }'})
            code, out, err = run("escalation-stats", "--config", cfg, "--fact", "oncall.leave-clashes")
            # With names, the planted clash (Lee Park on leave in Platform's week of 2026-09-08) gives 1.
            # Without them the clash can't be seen, so the figure must be left out (--fact exits 1).
            self.assertEqual(code, 1, f"printed {out.strip()!r} instead of leaving the figure out")
            self.assertIn("people.names", err)


def git_files():
    try:
        r = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True)
    except FileNotFoundError:
        return None
    return [f for f in r.stdout.decode("utf-8").split("\0") if f] if r.returncode == 0 else None


class TestHB209(unittest.TestCase):
    @bughunt
    def test_feature_tests_pass_after_world_model_writes_its_snapshot(self):  # HB-209: a normal world-model --write makes 3 feature tests fail
        files = git_files()
        if not files:
            self.skipTest("git can't list the repo's files")
        with tempfile.TemporaryDirectory() as t:
            copy = Path(t) / "helm"
            for f in files:
                (copy / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(REPO / f, copy / f)
            # What the world-model skill does on the example config: write the snapshot to output_dir.
            code, out, err = run("world-model", "--write", cwd=copy, repo=copy)
            self.assertEqual(code, 0, err)
            self.assertTrue(list((copy / ".untracked").glob("world-model-*.json")), out)
            tests = ["test_e2_incident_review.TestNoDataAndSnapshot.test_routing_reads_a_snapshot_when_one_is_in_output_dir",
                     "test_e7_knowledge_map.TestOwnerCheck.test_conflict_from_the_claims",
                     "test_e21_tech_debt.TestDomainOwner.test_from_claims_with_the_conflict_named"]
            r = subprocess.run([sys.executable, "-m", "unittest", *tests], cwd=copy / "tests" / "features",
                               capture_output=True, env=ENV)
            self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace")[-3000:])


if __name__ == "__main__":
    unittest.main()
