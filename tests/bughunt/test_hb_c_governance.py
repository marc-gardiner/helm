"""Bug-hunt repros, lane C batch 3: governance (decision-status, principles-gate, charter-check,
release-readiness).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-c.md, Batch 3.
Every temp config, fixture copy and draft lives in a TemporaryDirectory; nothing is written in the repo.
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
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)
NONE = '{ kind = "none" }'
DOCS = '{ kind = "docs", path = "README.md", notes = "one Markdown record per file" }'
MCP = '{ kind = "mcp", server = "jira", notes = "read the tickets" }'
ADR = (REPO / "tests" / "baseline" / "architecture-decision-draft.md").read_text(encoding="utf-8")
CHARTER = (REPO / "tests" / "baseline" / "project-charter-unified-checkout.md").read_text(encoding="utf-8")
T1_ANSWER = ("O2-KR2 (change failure rate at or below 15%). This decision risks moving it the wrong way; "
             "we'll know within one quarter from Ledger's escaped defects per sprint (target under 3).")
GA_ROW = "| ga-cutover | Director of Engineering | 2026-09-22 |"


def config(folder, sources=None):
    text = EXAMPLE.replace('output_dir = ".untracked/"', f"output_dir = '{(Path(folder) / 'out').as_posix()}'")
    for key, entry in (sources or {}).items():
        text, n = re.subn(r'^"' + re.escape(key) + r'"\s*=.*$', lambda _m: f'"{key}" = {entry}', text, flags=re.M)
        assert n == 1, key
    p = Path(folder) / "c.toml"
    p.write_text(text, encoding="utf-8")
    return p


def file_source(path):
    return "{ kind = \"file\", path = '" + Path(path).as_posix() + "' }"


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout, r.stderr


def fact(script, cfg, fact_id, *extra):
    code, out, err = run(script, "--config", cfg, *extra, "--fact", fact_id)
    return code, out.strip(), err


def write(folder, name, text):
    p = Path(folder) / name
    p.write_text(text, encoding="utf-8")
    return p


def hidden_break(text):
    """The DEC-004 draft with its P3 break hidden: the table says upholds, the Breaks line says none."""
    out = text.replace("| P3 | breaks |", "| P3 | upholds |").replace("- **Breaks:** P3 — needs", "- **Breaks:** none. Was: needs")
    assert out != text
    return out


class TestHB320(unittest.TestCase):
    """decision-status and release-readiness: a docs or mcp key reads as an empty list; a none work.tickets
    stops the whole script."""

    def test_docs_decisions_is_no_data_not_zero_in_flight(self):  # HB-320: docs decisions -> "0 in flight"
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d, {"decisions": DOCS})
            code, out, err = fact("decision-status", cfg, "decisions.in-flight")
            self.assertEqual((code, out), (0, "no data for decisions"), err)

    def test_mcp_tickets_does_not_make_every_notice_stale(self):  # HB-320: mcp work.tickets -> NOI-002 stale
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d, {"work.tickets": MCP})
            code, out, err = fact("decision-status", cfg, "decisions.stale-ids")
            self.assertEqual((code, out), (0, "no data for work.tickets"), err)
            code, out, err = fact("decision-status", cfg, "decisions.in-flight")
            self.assertEqual((code, out), (0, "2"), err)

    def test_none_tickets_still_gives_the_facts_that_dont_need_them(self):  # HB-320: none work.tickets -> exit 1
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d, {"work.tickets": NONE})
            code, out, err = fact("decision-status", cfg, "decisions.breaks-principle-ids")
            self.assertEqual((code, out), (0, "DEC-004"), err)
            code, out, err = fact("release-readiness", cfg, "release.auth-v2-cutover.go-no-go")
            self.assertEqual((code, out), (0, "GAP"), err)

    def test_docs_checklists_is_no_data_not_zero_gaps(self):  # HB-320: docs release.checklists -> "0 gaps"
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d, {"release.checklists": DOCS})
            for f in ("release.gaps.go-no-go", "release.gaps.rollback"):
                code, out, err = fact("release-readiness", cfg, f)
                self.assertEqual((code, out), (0, "no data for release.checklists"), f"{f}: {err}")

    def test_mcp_tickets_freeze_is_no_data_not_zero_risky(self):  # HB-320: mcp work.tickets -> freeze.risky 0
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d, {"work.tickets": MCP})
            code, out, err = fact("release-readiness", cfg, "freeze.risky", "--freeze", "2026-09-01", "2026-09-30")
            self.assertEqual((code, out), (0, "no data for work.tickets"), err)


class TestHB321(unittest.TestCase):
    """principles-gate: no data for `decisions` silently skips the logged-break check (a hidden break
    passes); a docs `principles` is a false FAIL instead of exit 2."""

    def test_hidden_break_with_no_decisions_data_is_not_a_silent_pass(self):  # HB-321: decisions none/docs
        with tempfile.TemporaryDirectory() as d:
            draft = write(d, "draft.md", hidden_break(ADR))
            code, out, _ = run("principles-gate", draft)
            self.assertEqual(code, 1, out)  # control: with decisions the hidden break is caught
            for entry in (NONE, DOCS):
                cfg = config(d, {"decisions": entry})
                code, out, err = run("principles-gate", draft, "--config", cfg)
                self.assertIn("no data for decisions", out + err, f"{entry}: exit {code}\n{out}")

    def test_docs_principles_exits_2_no_data(self):  # HB-321: docs principles -> FAIL "P5 is not a principle"
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d, {"principles": DOCS})
            code, out, err = run("principles-gate", REPO / "tests" / "baseline" / "architecture-decision-draft.md",
                                 "--config", cfg)
            self.assertEqual(code, 2, out)
            self.assertIn("no data for principles", out + err)


class TestHB322(unittest.TestCase):
    """principles-gate: a Decision record id the log doesn't have (a typo, lower case) turns the
    logged-break check off, so a hidden break passes."""

    def test_decision_record_id_not_in_the_log_fails(self):  # HB-322: DEC-04 / dec-004 -> PASS
        with tempfile.TemporaryDirectory() as d:
            base = hidden_break(ADR).replace("# DEC-004 — Defer", "# Defer")
            base = base.replace("- **Decision record:** DEC-004\n- **Teams", "- **Teams")
            for rec in ("DEC-04", "dec-004"):
                text = base.replace("- **Decision record:** DEC-004", f"- **Decision record:** {rec}")
                self.assertIn(f"**Decision record:** {rec}", text)
                draft = write(d, "draft.md", text)
                code, out, _ = run("principles-gate", draft)
                self.assertEqual(code, 1, f"{rec}: {out}")


class TestHB323(unittest.TestCase):
    """principles-gate: an initiative test 'answered' with TBD. / **TBD** / a backticked placeholder /
    TODO: passes."""

    def test_placeholder_answers_fail(self):  # HB-323: "TBD." passes as an answer to T1
        with tempfile.TemporaryDirectory() as d:
            for ans in ("TBD.", "**TBD**", "`{which key result, by how much}`", "TODO: fill in"):
                text = ADR.replace(T1_ANSWER, ans)
                self.assertNotEqual(text, ADR)
                code, out, _ = run("principles-gate", write(d, "draft.md", text))
                self.assertEqual(code, 1, f"{ans!r}: {out}")


class TestHB324(unittest.TestCase):
    """charter-check: a milestone owner written as a gap (GAP (...), TBD., unowned.) or as 'all four
    squads' passes."""

    def test_gap_and_all_owners_fail(self):  # HB-324: "GAP (ask the director)" is accepted as an owner
        self.assertIn(GA_ROW, CHARTER)
        with tempfile.TemporaryDirectory() as d:
            for owner in ("GAP (ask the director)", "TBD.", "unowned.", "all four squads"):
                p = write(d, "charter.md", CHARTER.replace(GA_ROW, f"| ga-cutover | {owner} | 2026-09-22 |"))
                code, out, _ = run("charter-check", p, "--initiative", "unified-checkout")
                self.assertEqual(code, 1, f"{owner!r}: {out}")
                self.assertIn("ga-cutover", out)

    def test_bare_team_fails_and_team_lead_passes(self):  # HB-324 follow-up: the house rule, "neither is a team with no named role"
        with tempfile.TemporaryDirectory() as d:
            for owner, want in (("Platform", 1), ("platform", 1), ("Platform lead", 0), ("Director of Engineering", 0),
                                ("priya-raman", 1)):
                p = write(d, "charter.md", CHARTER.replace(GA_ROW, f"| ga-cutover | {owner} | 2026-09-22 |"))
                code, out, _ = run("charter-check", p, "--initiative", "unified-checkout")
                self.assertEqual(code, want, f"{owner!r}: {out}")


class TestHB325(unittest.TestCase):
    """release-readiness: a step with empty or null evidence, or an empty skip reason, counts as
    evidenced / skipped on purpose."""

    def test_empty_evidence_and_reason_are_no_evidence(self):  # HB-325: "" / null evidence counts as evidence
        with tempfile.TemporaryDirectory() as d:
            data = json.loads((REPO / "mock-data" / "release" / "checklists.json").read_text(encoding="utf-8-sig"))
            rel = next(r for r in data["releases"] if r["version"] == "ledger-2026.08.2")
            for s in rel["steps_done"]:
                if s["item"] == "Rollback plan tested":
                    s["evidence"] = ""
                elif s["item"] == "Regression suite passed":
                    s["evidence"] = None
                elif s["item"] == "Test environment matches the release build":
                    s["skipped_reason"] = ""
            p = write(d, "checklists.json", json.dumps(data))
            cfg = config(d, {"release.checklists": file_source(p)})
            code, out, err = fact("release-readiness", cfg, "release.ledger-2026.08.2.no-evidence")
            self.assertEqual((code, out), (0, "3"), err)
            code, out, err = fact("release-readiness", cfg, "release.skipped")
            self.assertEqual((code, out), (0, "1"), err)  # only growth's skip, which has a reason


if __name__ == "__main__":
    unittest.main()
