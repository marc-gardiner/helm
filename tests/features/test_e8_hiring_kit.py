"""E8 hiring-kit case: a requisition business case from capacity and escalation-load data.

Done when (plans/riva-todo-features.md): every claim in the case cites an E4 or E2
figure. The sample case (tests/baseline/hiring-kit-case.md, a skill run on the
example config) is checked mechanically: every bullet in the three case sections
cites at least one fact id in square brackets; every cited id is a Figures row
whose Check runs the capacity-in-hours script (E4, which also computes the
escalation load until E2's script is merged); every number in a claim is the
value of a fact it cites; and the trust checks pass.
"""

import re
import unittest

from helm_test_support import REPO, run_script

CASE = REPO / "tests" / "baseline" / "hiring-kit-case.md"
SECTIONS = ("## Why this role", "## What it fixes", "## Cost of not hiring")
CITE = re.compile(r"\[([a-z0-9][a-z0-9.-]*)\]")
NUMBER = re.compile(r"(?<![\w.-])-?\d+(?:\.\d+)?(?![\w-])")
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")

rp_mod = None


def load_report():
    global rp_mod
    if rp_mod is None:
        from helm_test_support import load_script
        rp_mod = load_script("report_parts")
    return rp_mod.read_report(CASE)


def claims():
    """(section, line) for every bullet in the three case sections."""
    out, section = [], None
    for line in CASE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line if line in SECTIONS else None
            continue
        if section and line.startswith("- "):
            out.append((section, line))
    return out


class TestEveryClaimCitesAFigure(unittest.TestCase):
    def test_each_section_has_claims(self):
        found = {s for s, _ in claims()}
        self.assertEqual(found, set(SECTIONS))

    def test_every_claim_cites(self):
        for section, line in claims():
            self.assertTrue(CITE.findall(line), f"{section}: no citation: {line}")

    def test_citations_are_capacity_figures_with_checks(self):
        figures = {r["fact_id"]: r for r in load_report()["figures"]}
        for _, line in claims():
            for fid in CITE.findall(line):
                self.assertIn(fid, figures, f"cited {fid} is not in the Figures table")
                self.assertTrue(fid.startswith(("capacity.hours.", "capacity.escalations.", "capacity.sprints.",
                                                "capacity.window.")), fid)
                self.assertTrue(figures[fid]["check"].startswith("python scripts/capacity-hours.py --fact "),
                                figures[fid]["check"])

    def test_every_number_in_a_claim_is_a_cited_value(self):
        figures = {r["fact_id"]: r for r in load_report()["figures"]}
        for _, line in claims():
            cited = CITE.findall(line)
            values = {float(figures[f]["value"]) for f in cited}
            text = DATE.sub("", CITE.sub("", line))
            for n in NUMBER.findall(text):
                v = float(n)
                self.assertTrue(v in values or -v in values, f"{n} is not the value of a cited fact: {line}")

    def test_escalation_load_is_cited(self):
        cited = {f for _, line in claims() for f in CITE.findall(line)}
        self.assertTrue(any(f.startswith("capacity.escalations.") for f in cited))


class TestTrust(unittest.TestCase):
    def test_claims_check_passes(self):
        code, out, err = run_script("claims-check", CASE)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unchecked", out)

    def test_drift_check_does_not_fire(self):
        code, out, err = run_script("drift-check", CASE, "--dir", REPO / "tests" / "baseline")
        self.assertEqual(code, 0, out + err)

    def test_header(self):
        parsed = load_report()
        self.assertEqual((parsed["config"], parsed["as_of"], parsed["tier"]), ("example", "2026-09-01", "private"))
        self.assertIn("incidents.escalations", parsed["sources"])
        self.assertIn("## Summary", CASE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
