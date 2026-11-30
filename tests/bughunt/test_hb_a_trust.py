"""Bug-hunt repros, lane A batch 2: the report checks (claims-check, share-check, check-snapshot).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-a.md.
Every report, config and snapshot is built in a temporary folder; nothing is
written inside the repo.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from helm_test_support import ENV, FIXTURES, REPO, run_script, toml_path, write_config  # noqa: E402

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

EXAMPLE = REPO / "helm.config.example.toml"
# The example config's policies.incident says a P1 must be picked up within 1 hour.
P1_CHECK = "`python scripts/load-source.py policies.incident --get pickup_sla_hours.P1`"
HEADER = "# T\n\nConfig: example · As of: 2026-09-01 · Tier: shareable\nSources: `policies.incident`\n\n## Summary\n- x\n\n"


class TestHB112(unittest.TestCase):
    @bughunt
    def test_a_check_that_writes_a_file_is_refused(self):  # HB-112: claims-check runs any flags, --write-baseline included
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            out_dir = d / "out"
            cfg = write_config(d, output_dir=out_dir.as_posix())
            report = d / "r.md"
            report.write_text(
                "# Flow\n\nConfig: example · As of: 2026-09-01 · Tier: private\nSources: `work.tickets`\n\n"
                "## Figures\n\n| Fact id | Figure | Value | Source | Check |\n|---|---|---|---|---|\n"
                "| flow.outside-team | tickets worked outside the owning team | 1 | `work.tickets` | "
                "`python scripts/flow-stats.py --write-baseline --fact flow.outside-team` |\n", encoding="utf-8")
            code, out, err = run_script("claims-check", report, "--config", cfg)
            written = list(out_dir.glob("*")) if out_dir.exists() else []
            self.assertEqual(written, [], f"claims-check ran a Check that wrote a file\n{out}{err}")
            self.assertEqual(code, 1, out + err)
            self.assertIn("REFUSED", out)


class TestHB113(unittest.TestCase):
    @bughunt
    def test_a_figures_table_it_cannot_read_fails(self):  # HB-113: unread rows are skipped, so a wrong value passes
        wrong = "| policy.p1-sla | P1 pickup SLA, hours | 99 | `policies.incident` | " + P1_CHECK + " |\n"
        cases = {
            "the Check column has another name":
                "| Fact id | Figure | Value | Source | Check command |\n|---|---|---|---|---|\n" + wrong,
            "a table without the outer pipes (valid GFM)":
                "Fact id | Figure | Value | Source | Check\n---|---|---|---|---\n"
                "policy.p1-sla | P1 pickup SLA, hours | 99 | `policies.incident` | " + P1_CHECK + "\n",
            "a second table after a note":
                "| Fact id | Figure | Value | Source | Check |\n|---|---|---|---|---|\n"
                "| policy.p1-sla-ok | P1 pickup SLA, hours | 1 | `policies.incident` | " + P1_CHECK + " |\n\n"
                "From the earlier run:\n\n| Fact id | Figure | Value | Source | Check |\n|---|---|---|---|---|\n" + wrong,
        }
        with tempfile.TemporaryDirectory() as d:
            for label, table in cases.items():
                with self.subTest(label):
                    report = Path(d) / "r.md"
                    report.write_text(HEADER + "## Figures\n\n" + table, encoding="utf-8")
                    code, out, err = run_script("claims-check", report, "--config", EXAMPLE)
                    self.assertEqual(code, 1, f"claims-check passed a report whose figure 99 is wrong (the source says 1)\n{out}{err}")


class TestHB114(unittest.TestCase):
    @bughunt
    def test_share_check_with_another_config_than_the_report_fails(self):  # HB-114: the header's Config: is never read
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            real = d / "real-names.json"
            real.write_text(json.dumps({"people": {"rosa-real": "Rosa Real"}, "customers": []}), encoding="utf-8")
            leak = '{ kind = "command", run = "python scripts/leak-check.py", notes = "names of people and customers" }'
            cfg_real = write_config(d, {"people.names": f'{{ kind = "file", path = {toml_path(real)} }}', "checks.leak": leak},
                                    output_dir=(d / "out").as_posix(), name="real.toml")
            cfg_test = write_config(d, {"people.names": f'{{ kind = "file", path = {toml_path(FIXTURES / "people-names.json")} }}',
                                        "checks.leak": leak}, name="test.toml")
            body = "Tier: shareable\nSources: `okrs`\n\n## Summary\n- Rosa Real owns the O2 plan.\n"
            for label, config_line in (("the report names its config's path", cfg_real.as_posix()), ("the report says local", "local")):
                with self.subTest(label):
                    report = d / "r.md"
                    report.write_text(f"# Note\n\nConfig: {config_line} · As of: 2026-11-29 · {body}", encoding="utf-8")
                    if label.startswith("the report names"):
                        code, out, err = run_script("share-check", report, "--share", "leads", "--config", cfg_real)
                        self.assertEqual(code, 1, "control: with its own config the name is caught\n" + out + err)
                    code, out, err = run_script("share-check", report, "--share", "leads", "--config", cfg_test)
                    self.assertEqual(code, 1, f"share-check leak-checked a report against another config's names and passed it\n{out}{err}")


class TestHB115(unittest.TestCase):
    @bughunt
    def test_a_wrong_type_is_listed_not_a_traceback(self):  # HB-115: an id/type/team that is a list or object crashes check()
        base = json.loads((FIXTURES / "snapshot" / "world-model.json").read_text(encoding="utf-8"))

        def team_id(s): s["teams"][0]["id"] = ["platform"]
        def team_type(s): s["teams"][0]["type"] = ["platform"]
        def person_team(s): s["people"][0]["team"] = {"id": "ledger"}
        def conflict_unit(s): s["conflicts"].append({"unit": ["repo:x"], "claims": [], "ask": "who owns it?"})

        with tempfile.TemporaryDirectory() as d:
            for edit in (team_id, team_type, person_team, conflict_unit):
                with self.subTest(edit.__name__):
                    snap = json.loads(json.dumps(base))
                    edit(snap)
                    p = Path(d) / "snap.json"
                    p.write_text(json.dumps(snap), encoding="utf-8")
                    code, out, err = run_script("check-snapshot", p)
                    self.assertNotIn("Traceback", err, err)
                    self.assertEqual(code, 1, out + err)
                    self.assertIn("ERROR", out)


if __name__ == "__main__":
    unittest.main()
