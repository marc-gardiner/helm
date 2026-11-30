"""Bug-hunt repros, lane C batch 1: the private-data and shareable-output fact scripts.

risk-signals.py (risk-scan leads version), security-findings.py (private findings),
ramp-tracker.py (private ramp report) and manager-insights.py (exec-brief manager mode).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-c.md.
Every temp config and fixture lives in a TemporaryDirectory; nothing is written in the repo.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
DOCS_SAMPLE = REPO / "tests" / "configs" / "docs-sample.toml"
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)


def config(folder, sources=None, today=None):
    """The example config with `key = entry` lines replaced, written to folder/c.toml."""
    text = EXAMPLE
    for key, entry in (sources or {}).items():
        text, n = re.subn(r'^"' + re.escape(key) + r'"\s*=.*$', lambda _m: f'"{key}" = {entry}', text, flags=re.M)
        assert n == 1, key
    if today is not None:
        text, n = re.subn(r"^today = .*$", f"today = {today}", text, flags=re.M)
        assert n == 1
    p = Path(folder) / "c.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout, r.stderr


def facts(script, cfg):
    code, out, err = run(script, "--config", cfg, "--json")
    if code != 0:
        raise AssertionError(f"{script} exited {code}: {err.strip()}")
    return json.loads(out)["facts"]


def text_file(folder, name="notes.md"):
    """A non-JSON file, as a `docs` or Markdown `file` source would point at."""
    p = Path(folder) / name
    p.write_text("# Notes\n\nOne section per item, written for people to read.\n", encoding="utf-8")
    return "'" + p.as_posix() + "'"


class TestHB300(unittest.TestCase):
    @bughunt
    def test_none_escalations_are_no_data_not_zero(self):  # HB-300: risk-signals turns a none key into "0 escalations"
        with tempfile.TemporaryDirectory() as t:
            f = facts("risk-signals", config(t, {"incidents.escalations": '{ kind = "none" }'}))
        for k in ("risk.escalations.total", "risk.escalations.p1", "risk.escalations.top-team-count"):
            self.assertEqual(f[k], "no data for incidents.escalations", k)

    @bughunt
    def test_none_ownership_is_no_data_not_zero(self):  # HB-300: ...and a none key into "0 bus-factor-1 systems"
        with tempfile.TemporaryDirectory() as t:
            f = facts("risk-signals", config(t, {"knowledge.ownership": '{ kind = "none" }'}))
        for k in ("risk.bus-factor-1", "risk.bus-factor-1-ids", "risk.bus-factor-1-critical-or-high"):
            self.assertEqual(f[k], "no data for knowledge.ownership", k)


class TestHB301(unittest.TestCase):
    """A source the script can't parse (docs, a Markdown file) must not read as an empty list."""

    @bughunt
    def test_risk_signals_on_the_shipped_docs_sample_config(self):  # HB-301: docs knowledge.ownership -> "0 systems at bus factor 1"
        f = facts("risk-signals", DOCS_SAMPLE)
        self.assertNotEqual(f["risk.bus-factor-1"], 0, "the docs sample has bus-factor-1 systems; 0 is a false all-clear")
        self.assertIn("knowledge.ownership", str(f["risk.bus-factor-1"]))

    @bughunt
    def test_security_findings_from_a_markdown_file(self):  # HB-301: a Markdown findings list -> "0 findings, 0 critical"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"security.findings": f'{{ kind = "file", path = {text_file(t)} }}'})
            code, out, err = run("security-findings", "--config", cfg, "--fact", "security.findings.critical")
        self.assertNotEqual(out.strip(), "0", "a findings list the script can't read is not 'no critical findings'")

    @bughunt
    def test_ramp_tracker_from_a_markdown_plan(self):  # HB-301: a Markdown onboarding plan -> "0 goals"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"plan.onboarding": f'{{ kind = "docs", path = {text_file(t)}, notes = "the plan" }}'})
            code, out, err = run("ramp-tracker", "--config", cfg, "--fact", "ramp.goals")
        self.assertNotEqual(out.strip(), "0", "a plan the script can't read is not a plan with no goals")

    @bughunt
    def test_manager_insights_from_a_markdown_escalation_list(self):  # HB-301: -> exit 1 "manager-insights: 'escalations'"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"incidents.escalations": f'{{ kind = "file", path = {text_file(t)} }}'})
            code, out, err = run("manager-insights", "--config", cfg, "--json")
        self.assertEqual(code, 0, err)
        f = json.loads(out)["facts"]
        self.assertIn("incidents.escalations", str(f["mgr.escalations"]))
        self.assertIsInstance(f["mgr.support-open"], int, "facts from other keys still print")


class TestHB302(unittest.TestCase):
    @bughunt
    def test_none_tickets_still_triages_owner_and_severity(self):  # HB-302: work.tickets none -> exit 1, every fact lost
        with tempfile.TemporaryDirectory() as t:
            code, out, err = run("security-findings", "--config", config(t, {"work.tickets": '{ kind = "none" }'}),
                                 "--json")
        self.assertEqual(code, 0, err)
        f = json.loads(out)["facts"]
        self.assertEqual(f["security.findings.total"], 5)
        self.assertEqual(f["security.findings.unowned-ids"], "SF-02")
        self.assertEqual(f["security.findings.open-tickets"], "no data for work.tickets")

    @bughunt
    def test_none_findings_says_no_data(self):  # HB-302: security.findings none -> exit 1 instead of "no data" facts
        with tempfile.TemporaryDirectory() as t:
            code, out, err = run("security-findings", "--config",
                                 config(t, {"security.findings": '{ kind = "none" }'}), "--fact", "security.findings.total")
        self.assertEqual((code, out.strip()), (0, "no data for security.findings"), err)


class TestHB303(unittest.TestCase):
    @bughunt
    def test_today_inside_the_first_sprint(self):  # HB-303: no finished sprint -> "max() iterable argument is empty", exit 1
        with tempfile.TemporaryDirectory() as t:
            code, out, err = run("manager-insights", "--config", config(t, today='"2026-07-10"'), "--json")
        self.assertEqual(code, 0, err)
        f = json.loads(out)["facts"]
        self.assertIsInstance(f["mgr.escalations"], int)
        self.assertNotIn("max()", out + err)
        self.assertIn("mgr.last-sprint", f)


class TestHB304(unittest.TestCase):
    @bughunt
    def test_measure_with_no_existing_evidence_is_no_evidence(self):  # HB-304: ramp measure reads "open" with no evidence at all
        with tempfile.TemporaryDirectory() as t:
            code, out, err = run("ramp-tracker", "--config", config(t, {"commitments.todo": '{ kind = "none" }'}),
                                 "--json")
        self.assertEqual(code, 0, err)
        res = json.loads(out)
        goals = {g["status"] for g in res["goals"]}
        self.assertEqual(goals, {"no evidence"})  # goals already get this right
        for m in res["measures"]:
            self.assertEqual(m["evidence"], [])
            self.assertEqual(m["status"], "no evidence", m["text"])

    @bughunt
    def test_measure_linked_to_an_unknown_item_is_no_evidence(self):  # HB-304: same with a mistyped item id
        plan = json.loads((REPO / "mock-data" / "plan" / "onboarding.json").read_text(encoding="utf-8-sig"))
        plan["measures"] = [{"text": "Escaped defects per release", "baseline_by": "2026-09-04",
                             "linked_items": ["T-999"], "source": "onboarding-plan.md:30"}]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "onboarding.json"
            p.write_text(json.dumps(plan), encoding="utf-8")
            cfg = config(t, {"plan.onboarding": f"{{ kind = \"file\", path = '{p.as_posix()}' }}"})
            code, out, err = run("ramp-tracker", "--config", cfg, "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["measures"][0]["status"], "no evidence")


if __name__ == "__main__":
    unittest.main()
