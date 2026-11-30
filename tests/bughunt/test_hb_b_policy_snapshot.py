"""Bug-hunt repros, lane B batch 2: escalation-stats against policies.incident (incident-review E2),
and the world-model snapshot as escalation-stats and team_data (bus-factor, paydown-check) read it.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md.
Every test builds its config, changed fixtures and output_dir in a temporary folder; nothing is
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
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)


def config(folder, sources=None, output_dir=None):
    """The example config with `sources` entries replaced and output_dir set (default: an empty
    folder inside `folder`); written to folder/config.toml."""
    text = EXAMPLE
    for key, entry in (sources or {}).items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        text, n = pat.subn(lambda _m: f'"{key}" = {entry}', text)
        assert n == 1, key
    out = Path(output_dir) if output_dir else Path(folder) / "out"
    out.mkdir(parents=True, exist_ok=True)
    text, n = re.subn(r"^output_dir = .*$", f"output_dir = '{out.as_posix()}/'", text, flags=re.MULTILINE)
    assert n == 1
    p = Path(folder) / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def escalations_with(folder, change):
    """A copy of the escalations fixture with `change(data)` applied; returns its config entry."""
    data = json.loads((REPO / "mock-data" / "incidents" / "escalations.json").read_text(encoding="utf-8-sig"))
    change(data)
    p = Path(folder) / "escalations.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return f"{{ kind = \"file\", path = '{p.as_posix()}' }}"


class TestHB216(unittest.TestCase):
    def test_an_escalation_opened_after_midnight_has_no_negative_pickup(self):  # HB-216: open escalation created on `today` after 00:00Z -> pickup -3.0 h, no breach
        def add(d):
            e = dict(d["escalations"][-1])
            e.update({"key": "ESC-114", "priority": "P1", "severity": "SEV-1", "created": "2026-09-01T03:00:00Z",
                      "updates": [], "resolved": None, "status": "Open", "source": "ESC-114"})
            e.pop("first_response", None)
            d["escalations"].append(e)
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"incidents.escalations": escalations_with(t, add)})
            code, out, err = run("escalation-stats", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            rows = {r["key"]: r for r in json.loads(out)["escalations"]}
            # A P1 nobody has answered can't have been picked up in -3 hours; hours are never negative.
            for field in ("pickup_hours", "longest_update_gap_hours"):
                v = rows["ESC-114"][field]
                self.assertTrue(v is None or v >= 0, f"ESC-114 {field} = {v}")
            code, out, _ = run("escalation-stats", "--config", cfg, "--fact", "escalations.median-pickup-hours")
            self.assertEqual(out.strip(), "1.5", "a negative pickup pulls the median down (1.5 without ESC-114)")


class TestHB217(unittest.TestCase):
    def test_an_update_after_resolution_is_not_an_open_gap(self):  # HB-217: a note added after resolved -> 185.67 h "update gap" on a P1 closed in 1.5 h
        def late_note(d):
            esc = next(e for e in d["escalations"] if e["key"] == "ESC-104")  # P1, resolved 2026-08-12 15:40
            esc["updates"].append("2026-08-20T09:00:00Z")                      # an RCA link posted a week later
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"incidents.escalations": escalations_with(t, late_note)})
            code, out, _ = run("escalation-stats", "--config", cfg, "--fact", "escalations.update-gap-keys")
            # policies.incident: "Update interval = the longest allowed gap between status updates
            # while the escalation is open". After resolution it isn't open.
            self.assertEqual(out.strip(), "ESC-105")
            code, out, _ = run("escalation-stats", "--config", cfg, "--fact", "escalations.ESC-104.longest-update-gap-hours")
            self.assertEqual(out.strip(), "0.5")


class TestHB218(unittest.TestCase):
    def test_the_snapshot_world_model_writes_is_matched(self):  # HB-218: world-model writes ids "system:x"; readers look up "x" -> every system unclaimed / missing
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t)
            code, out, err = run("world-model", "--config", cfg, "--write")
            self.assertEqual(code, 0, err)
            self.assertTrue(list((Path(t) / "out").glob("world-model-*.json")))
            code, out, err = run("escalation-stats", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            alerts = {a["id"]: a for a in json.loads(out)["alerts"]}
            # The snapshot has system:data-warehouse-and-pipelines owned by growth, and
            # system:experimentation-platform in conflicts.
            self.assertEqual(alerts["AL-07"]["snapshot"].get("owner_team"), "growth", alerts["AL-07"]["snapshot"])
            self.assertTrue(alerts["AL-06"]["snapshot"].get("conflict"), alerts["AL-06"]["snapshot"])
            code, out, err = run("bus-factor", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            self.assertEqual(res["ownership_basis"], "snapshot")
            systems = {s["id"]: s for s in res["systems"]}
            self.assertEqual(systems["payment-intents-api"]["owner_claims"], "agreed")
            code, out, err = run("paydown-check", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            pkgs = {p["id"]: p for p in json.loads(out)["packages"]}
            # repo:payments-api is a planted conflict (ledger vs platform) in the snapshot too.
            self.assertTrue(pkgs["PD-01"]["domain_status"].startswith("conflict"), pkgs["PD-01"]["domain_status"])


class TestHB219(unittest.TestCase):
    def test_a_snapshot_in_a_subfolder_of_output_dir_is_not_used(self):  # HB-219: team_data.find_snapshot searches every subfolder (rglob)
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            (out / "archive").mkdir(parents=True)
            shutil.copy(REPO / "tests" / "fixtures" / "snapshot" / "world-model.json",
                        out / "archive" / "world-model-2026-06-01.json")
            cfg = config(t, output_dir=out)
            # The skills and escalation-stats look for the snapshot in <output_dir> itself; an old copy
            # in a subfolder is not "the latest snapshot in output_dir".
            code, res, err = run("escalation-stats", "--config", cfg, "--fact", "alerts.snapshot")
            self.assertEqual(res.strip(), "no snapshot", err)
            code, res, err = run("bus-factor", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(res)["ownership_basis"], "claims")

    def test_the_newest_valid_snapshot_is_used(self):  # HB-219 (fixer): newest valid world-model-<date>.json; a bad one is passed over and named
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            out.mkdir()
            shutil.copy(REPO / "tests" / "fixtures" / "snapshot" / "world-model.json", out / "world-model-2026-08-01.json")
            (out / "world-model-2026-09-01.json").write_text(json.dumps({"as_of": "2026-09-01", "units": []}),
                                                             encoding="utf-8")  # newer, but check-snapshot rejects it
            cfg = config(t, output_dir=out)
            code, res, err = run("bus-factor", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            res = json.loads(res)
            self.assertEqual(res["ownership_basis"], "snapshot")
            self.assertIn("world-model-2026-08-01.json", res["snapshot"])
            self.assertTrue(any("world-model-2026-09-01.json" in str(n) and "check-snapshot" in str(n)
                                for n in res["notes"]), res["notes"])
            code, res, err = run("escalation-stats", "--config", cfg, "--fact", "alerts.snapshot")
            self.assertIn("world-model-2026-08-01.json", res, err)


if __name__ == "__main__":
    unittest.main()
