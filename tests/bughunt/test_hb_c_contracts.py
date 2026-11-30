"""Bug-hunt repros, lane C batch 4: contracts of the lane C skills (SKILL.md and template vs the
script's fact ids and flags, sample reports, `none` and `docs` keys, a different `today`), plus
the backlog leads (fact ids that leave out their parameters, bus factor 0, org-move with org none).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-c.md, Batch 4.
Every temp config, fixture copy, report and snapshot lives in a TemporaryDirectory; nothing is
written in the repo.
"""

import json
import os
import re
import shlex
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
INI_DOCS = '{ kind = "docs", path = "mock-data/initiatives/*.json", notes = "one project plan per file" }'
BASELINE = REPO / "tests" / "baseline"
CHARTER = (BASELINE / "project-charter-unified-checkout.md").read_text(encoding="utf-8")
ADR = (BASELINE / "architecture-decision-draft.md").read_text(encoding="utf-8")


def config(folder, sources=None, today=None, out=None):
    out = Path(out) if out else Path(folder) / "out"
    text = EXAMPLE.replace('output_dir = ".untracked/"', f"output_dir = '{out.as_posix()}/'")
    if today is not None:
        text, n = re.subn(r'^today\s*=\s*"[^"]*"', f"today = {today}", text, flags=re.M)
        assert n == 1
    for key, entry in (sources or {}).items():
        text, n = re.subn(r'^"' + re.escape(key) + r'"\s*=.*$', lambda _m: f'"{key}" = {entry}', text, flags=re.M)
        assert n == 1, key
    p = Path(folder) / f"c{len(list(Path(folder).glob('c*.toml')))}.toml"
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


def figures(text):
    """The Figures table rows of a report as lists of cells (Fact id, Figure, Value, Source, Check)."""
    part = text.split("## Figures", 1)[1]
    rows = []
    for line in part.splitlines():
        if not line.startswith("|") or line.startswith("|---") or "Fact id" in line:
            continue
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def with_figures(text, rows):
    """`text` with its Figures table replaced by `rows`."""
    head = text.split("## Figures", 1)[0]
    table = ["## Figures", "", "| Fact id | Figure | Value | Source | Check |", "|---|---|---|---|---|"]
    table += ["| " + " | ".join(r) + " |" for r in rows]
    return head + "\n".join(table) + "\n"


def check_value(check):
    """Run a Figures-table Check (`python scripts/...`) and return what it prints."""
    argv = shlex.split(check.strip("`"))
    assert argv[0] == "python", check
    r = subprocess.run([sys.executable, *argv[1:]], cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                       env=ENV)
    return r.returncode, r.stdout.strip()


class TestHB330(unittest.TestCase):
    """release-readiness: with release.checklists none, a per-release, freeze or rollout fact prints the
    no-data text and then crashes with a KeyError."""

    @bughunt
    def test_per_release_fact_with_no_checklists_is_no_data_exit_0(self):  # HB-330: prints text, then KeyError
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d, {"release.checklists": NONE})
            for extra, fid in (((), "release.auth-v2-cutover.go-no-go"),
                               (("--freeze", "2026-09-14", "2026-09-27"), "freeze.items"),
                               (("--rollout", "auth-v2-cutover"), "rollout.auth-v2-cutover.tickets-done")):
                code, out, err = fact("release-readiness", cfg, fid, *extra)
                self.assertNotIn("Traceback", err, fid)
                self.assertEqual((code, out), (0, "no data for release.checklists"), f"{fid}: {err[-300:]}")


class TestHB331(unittest.TestCase):
    """org-design: the Fact id pattern SKILL.md gives (org-move.<unit-slug>.<team>.<metric>.<before|after>)
    leaves out --to and --people, so the two options of one proposal get the same id."""

    SKILL = (REPO / ".claude" / "skills" / "org-design" / "SKILL.md").read_text(encoding="utf-8")

    def pattern(self):
        m = re.search(r"fact ids\s+`(org-move\.[^`]+)`", self.SKILL)
        self.assertIsNotNone(m, "org-design SKILL.md: no `org-move.<...>` fact id pattern after 'fact ids'")
        return m.group(1)

    @staticmethod
    def fill(pattern, check):
        """The pattern filled from one Check command: <unit-slug> from --unit, the script's fact id for
        <team>.<metric>.<before|after>, --to for a placeholder naming the receiving team, --people for one
        naming people (an optional [...] part is dropped when there are none)."""
        argv = shlex.split(check.strip("`"))
        opt = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
        slug = opt.get("--unit", "").split(":", 1)[-1].strip("/").replace("/", "-")
        out = pattern.replace("<unit-slug>", slug)
        out = re.sub(r"<team>\.<metric>\.<before\|after>", opt["--fact"], out)

        def opt_part(m):
            inner = m.group(1)
            return inner.replace(m.group(2), opt["--people"].replace(",", "+")) if "--people" in opt else ""
        out = re.sub(r"\[([^\]]*(<[^>]*people[^>]*>)[^\]]*)\]", opt_part, out)
        out = re.sub(r"<[^>]*people[^>]*>", opt.get("--people", "").replace(",", "+"), out)
        out = re.sub(r"<[^>]*(?:to|receiving)[^>]*>", opt.get("--to", ""), out)
        # a before fact has no move, so no slug or receiving team either: drop the empty parts
        return re.sub(r"\.{2,}", ".", out).strip(".")

    @bughunt
    def test_skill_fact_id_pattern_gives_each_option_its_own_id(self):  # HB-331: options A and B share ids
        sample = (BASELINE / "org-design-move.md").read_text(encoding="utf-8")
        rows = figures(sample)
        pattern = self.pattern()
        rebuilt = [[self.fill(pattern, r[4])] + r[1:] for r in rows]
        with tempfile.TemporaryDirectory() as d:
            report = Path(d) / "org-move-payment-intents-api-platform-2026-09-01.md"
            report.write_text(with_figures(sample, rebuilt), encoding="utf-8")
            code, out, err = run("claims-check", report)
            self.assertNotIn("DUPLICATE", out, f"pattern {pattern!r} gives one id to two options:\n{out}")
            self.assertEqual(code, 0, out + err)


class TestHB332(unittest.TestCase):
    """backlog-health: a team report built from the template carries the department's Fact id (and,
    as the template writes it, the department's Check), so it either states the department count
    or contradicts the all-teams report in drift-check."""

    @staticmethod
    def team_row(team):
        """The template's Figures row for `team`: {team} filled; if the Check has no --team, it is added
        before --fact, as SKILL.md phase 1 says ("add --team <id> for one team")."""
        tmpl = (REPO / "templates" / "backlog-health.md").read_text(encoding="utf-8")
        row = next(r for r in figures(tmpl) if "backlog-health.py" in r[4])
        row = [c.replace("{team}", team).replace("{team | all}", team) for c in row]
        if "--team" not in row[4]:
            row[4] = row[4].replace(" --fact", f" --team {team} --fact")
        return row

    @bughunt
    def test_team_report_neither_states_the_department_count_nor_contradicts_it(self):  # HB-332
        sample = (BASELINE / "backlog-health-all.md").read_text(encoding="utf-8")
        row = self.team_row("ledger")
        code, ledger_value = check_value(row[4])
        self.assertEqual(code, 0, row[4])
        row[2] = ledger_value
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "backlog-health-all-2026-09-01.md").write_text(sample, encoding="utf-8")
            team = Path(d) / "backlog-health-ledger-2026-09-01.md"
            team.write_text(with_figures(sample.replace("— all —", "— ledger —"), [row]), encoding="utf-8")
            code, out, err = run("drift-check", team, "--dir", d)
            self.assertEqual(code, 0, f"Fact id {row[0]!r} (value {ledger_value}) is the all-teams report's id:\n{out}")


class TestHB333(unittest.TestCase):
    """risk-signals: a system nobody owns (bus_factor 0, primary []) is in no risk fact."""

    @bughunt
    def test_system_with_no_owner_is_named_in_a_risk_fact(self):  # HB-333: bus factor 0 is invisible
        data = json.loads((REPO / "mock-data" / "knowledge" / "ownership.json").read_text(encoding="utf-8-sig"))
        data["systems"].append({"id": "orphan-svc", "squad": "ledger", "criticality": "critical",
                                "primary": [], "secondary": [], "bus_factor": 0})
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ownership.json"
            p.write_text(json.dumps(data), encoding="utf-8")
            cfg = config(d, {"knowledge.ownership": file_source(p)})
            code, out, err = run("risk-signals", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            facts = json.loads(out)["facts"]
            self.assertTrue(any("orphan-svc" in str(v) for v in facts.values()),
                            f"orphan-svc (critical, no owner) is in no fact: {facts}")


class TestHB334(unittest.TestCase):
    """org-move: with `org` none and a saved snapshot, misplaced and cross-team waits read 0 and nothing
    says "no data for org"."""

    @bughunt
    def test_org_none_is_no_data_not_zero(self):  # HB-334: misplaced.before 0 (true 3), no note
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out"
            good = config(d, out=out)
            code, _, err = run("world-model", "--config", good, "--write")
            self.assertEqual(code, 0, err)
            cfg = config(d, {"org": NONE}, out=out)
            for fid in ("misplaced.before", "cross-team-waits.before"):
                code, val, err = fact("org-move", cfg, fid)
                self.assertEqual((code, val), (0, "no data for org"), f"{fid}: {err}")
            code, text, err = run("org-move", "--config", cfg)
            self.assertIn("no data for org", text, text)


class TestHB335(unittest.TestCase):
    """A TOML date-time `today` (check-config accepts it) crashes decision-status, release-readiness and
    risk-signals (fromisoformat on "2026-09-01 09:00:00") and backlog-health, ramp-tracker and
    manager-insights (datetime minus date)."""

    CASES = (("decision-status", "decisions.idle-days.NOI-003"), ("release-readiness", "release.mobile-4.2.0.no-evidence"),
             ("risk-signals", "risk.escalations.total"), ("backlog-health", "backlog.stale"),
             ("ramp-tracker", "ramp.done"), ("manager-insights", "mgr.escalations"))

    @bughunt
    def test_datetime_today_gives_the_same_figures_as_its_date(self):  # HB-335: six scripts crash
        with tempfile.TemporaryDirectory() as d:
            plain = config(d, today="2026-09-01")
            stamped = config(d, today="2026-09-01T09:00:00")
            code, out, err = run("check-config", "--config", stamped, "--quiet")
            self.assertIn("0 error(s)", out + err)
            for script, fid in self.CASES:
                want = fact(script, plain, fid)
                got = fact(script, stamped, fid)
                self.assertEqual(want[0], 0, f"{script}: {want[2]}")
                self.assertEqual(got[:2], want[:2], f"{script} {fid}: {got[2][-200:]}")


class TestHB336(unittest.TestCase):
    """principles-gate and charter-check: a draft saved as cp1252 crashes with a UnicodeDecodeError traceback."""

    @bughunt
    def test_non_utf8_draft_gives_a_message_not_a_traceback(self):  # HB-336
        with tempfile.TemporaryDirectory() as d:
            for script, text, name in (("principles-gate", ADR, "adr-cp1252.md"),
                                       ("charter-check", CHARTER, "charter-cp1252.md")):
                p = Path(d) / name
                p.write_bytes(text.encode("cp1252", errors="replace"))
                code, out, err = run(script, p)
                self.assertNotIn("Traceback", err, f"{script}: {err[-300:]}")
                self.assertNotEqual(code, 0, script)
                self.assertIn(name, out + err, f"{script} should name the file")
                self.assertIn("UTF-8", out + err, f"{script} should say it isn't UTF-8")


class TestHB337(unittest.TestCase):
    """charter-check: `initiatives` none gives exit 1 on stderr for every charter fact; `docs` initiatives
    says the initiative doesn't exist, and a charter can't be checked with --initiative."""

    @bughunt
    def test_initiative_facts_with_no_data_read_no_data_exit_0(self):  # HB-337: none / docs -> exit 1
        with tempfile.TemporaryDirectory() as d:
            for entry in (NONE, INI_DOCS):
                cfg = config(d, {"initiatives": entry})
                code, out, err = fact("charter-check", cfg, "charter.unified-checkout.milestones",
                                      "--initiative", "unified-checkout")
                self.assertEqual((code, out), (0, "no data for initiatives"), f"{entry}: {err}")

    @bughunt
    def test_docs_initiatives_still_checks_the_charter(self):  # HB-337: "no initiative unified-checkout"
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d, {"initiatives": INI_DOCS})
            p = Path(d) / "charter.md"
            p.write_text(CHARTER, encoding="utf-8")
            code, out, err = run("charter-check", "--config", cfg, "--initiative", "unified-checkout", p)
            self.assertNotIn("no initiative unified-checkout", out + err)
            self.assertIn("no data for initiatives", out + err)
            self.assertEqual(code, 0, out + err)


class TestHB338(unittest.TestCase):
    """world-model and repo-standards: an explicit --previous path that doesn't exist is read as "no earlier
    file": world-model --write then overwrites today's snapshot and its recorded answer; repo-standards
    calls it a first run."""

    @bughunt
    def test_world_model_missing_previous_keeps_the_answer(self):  # HB-338: answer overwritten
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out"
            cfg = config(d, out=out)
            code, _, err = run("world-model", "--config", cfg, "--write")
            self.assertEqual(code, 0, err)
            snap_path = out / "world-model-2026-09-01.json"
            snap = json.loads(snap_path.read_text(encoding="utf-8"))
            unit = next(u for u in snap["units"] if not u.get("owner_team"))
            unit["answer"] = {"owner_team": unit["claims"][0]["owner_team"], "source": "Marc, 1:1", "date": "2026-09-01"}
            snap_path.write_text(json.dumps(snap, indent=2), encoding="utf-8")
            typo = out / "world-model-2026-9-01.json"
            code, text, err = run("world-model", "--config", cfg, "--previous", typo, "--write")
            kept = json.loads(snap_path.read_text(encoding="utf-8"))
            answered = [u["id"] for u in kept["units"] if u.get("answer")]
            self.assertIn(unit["id"], answered, "the recorded answer was overwritten")
            self.assertNotEqual(code, 0, text)
            self.assertIn("world-model-2026-9-01.json", text + err)

    @bughunt
    def test_repo_standards_missing_previous_is_not_a_first_run(self):  # HB-338: false "first run"
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d)
            missing = Path(d) / "repo-standards-2026-08-01.json"
            code, out, err = run("repo-standards", "--config", cfg, "--previous", missing, "--json")
            self.assertNotEqual(code, 0, out[:300])
            self.assertIn("repo-standards-2026-08-01.json", out + err)


class TestHB339(unittest.TestCase):
    """backlog-health: --team all (the skill's own word) or a team id that isn't one gives every count 0, exit 0."""

    @bughunt
    def test_team_all_is_every_team(self):  # HB-339: --team all -> backlog.stale 0 (all teams: 6)
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d)
            self.assertEqual(fact("backlog-health", cfg, "backlog.stale", "--team", "all")[:2],
                             fact("backlog-health", cfg, "backlog.stale")[:2])

    @bughunt
    def test_unknown_team_is_refused(self):  # HB-339: --team plaform -> 0, exit 0
        with tempfile.TemporaryDirectory() as d:
            cfg = config(d)
            code, out, err = fact("backlog-health", cfg, "backlog.stale", "--team", "plaform")
            self.assertNotEqual(code, 0, f"--team plaform printed {out!r}, exit 0")
            self.assertIn("plaform", err + out)


if __name__ == "__main__":
    unittest.main()
