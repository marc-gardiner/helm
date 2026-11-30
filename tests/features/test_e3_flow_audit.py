"""E3, flow-audit: ticket flow and the dated metrics baseline (scripts/flow-stats.py).

Done when (plans/todo-list-features.md): baseline file written; a second run shows
the change against it; no per-person workload figures appear in any output.
The commit-vs-done table, stuck tickets, the outside-team ticket and the board
order are the ones mock-data/README.md "Planted for tests" states.
tests/baseline/flow-audit-baseline.md is a skill run of `flow-audit --baseline` on
the example config, compared with the earlier-baseline fixture
tests/fixtures/flow/flow-baseline-2026-08-18.json.
Item 3 (a pull-request source key): merge-to-release time and revert rate per team
come from `code.pull-requests`, team-level only. Planted: medians ledger 4, platform
9.5, growth 5, mobile 8 days; revert rates 25 / 14 / 22 / 20%; three reverts merged
but not released (auth-service#416 has waited 20 days).
"""

import json
import re
import tempfile
import unittest
from pathlib import Path

from helm_test_support import FIXTURES, REPO, load_script, run_script, toml_path, write_config

REPORT = REPO / "tests" / "baseline" / "flow-audit-baseline.md"
EARLIER = FIXTURES / "flow" / "flow-baseline-2026-08-18.json"
README = (REPO / "mock-data" / "README.md").read_text(encoding="utf-8")
PEOPLE = sorted(json.loads((REPO / "mock-data/people/names.json").read_text(encoding="utf-8-sig"))["people"])
rp = load_script("report_parts")
cc = load_script("check-config")


def facts(*args):
    code, out, err = run_script("flow-stats", "--facts", *args)
    assert code == 0, out + err
    return dict(line.split("\t", 1) for line in out.splitlines())


def readme_commit_done():
    """{(squad, sprint): (committed, done, escalation share %)} from the README table."""
    rows = {}
    for line in README.splitlines():
        m = re.match(r"\| (\w+) \| (2026-S\d+) \| (\d+) \| (\d+) \| \d+ \| (\d+)% \|", line)
        if m:
            rows[(m.group(1), m.group(2))] = tuple(int(m.group(i)) for i in (3, 4, 5))
    return rows


def config_with(folder, today=None, sources=None):
    """The example config, output_dir set to `folder`, and optionally another `today`."""
    p = write_config(folder, sources, output_dir=Path(folder).as_posix())
    if today:
        p.write_text(p.read_text(encoding="utf-8").replace('today = "2026-09-01"', f'today = "{today}"'),
                     encoding="utf-8")
    return p


PERSON = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, PEOPLE)) + r")(?![\w-])")
NOT_WORKLOAD = re.compile(r"\b[A-Z]{2,}-\d+\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{4}-S\d+\b|\bS\d+\b|#\d+")


def workload_lines(text):
    """Lines that name a person id and carry a number (ticket keys, dates and sprint ids don't count)."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if PERSON.search(line) and re.search(r"\d", NOT_WORKLOAD.sub("", PERSON.sub("", line))):
            hits.append(f"{n}: {line}")
    return hits


class TestPlantedFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = facts()

    def test_commit_vs_done_matches_readme_table(self):
        want = readme_commit_done()
        self.assertEqual(len(want), 12)
        for (squad, sprint), (committed, done, share) in want.items():
            base = f"flow.commit-done.{squad}.{sprint}"
            got = (int(self.f[f"{base}.committed"]), int(self.f[f"{base}.done"]),
                   int(self.f[f"{base}.escalation-share-pct"]))
            self.assertEqual(got, (committed, done, share), base)

    def test_stuck_outside_team_and_board_order(self):
        self.assertEqual(self.f["flow.stuck-keys"], "PLT-205, LED-125, GRW-307, PLT-212")
        self.assertEqual(self.f["flow.outside-team-keys"], "LED-125")
        self.assertEqual(self.f["flow.board-order.growth"], "created")
        self.assertEqual(self.f["flow.board-order-flagged"], "growth")
        self.assertEqual(self.f["flow.escalation-tickets"], "13")

    def test_no_private_skips_the_private_key(self):
        f = facts("--no-private")
        self.assertNotIn("flow.outside-team-keys", f)
        code, out, _ = run_script("flow-stats", "--no-private")
        self.assertIn("not read: career.engineers is private", out)


class TestPullRequests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = facts()

    def test_merge_to_release_and_revert_rate_per_team(self):
        want = {"ledger": ("4", "25", "10", "8", "2"), "platform": ("9.5", "14", "8", "6", "2"),
                "growth": ("5", "22", "11", "9", "2"), "mobile": ("8", "20", "6", "5", "1")}
        for team, (m2r, rate, merged, released, waiting) in want.items():
            got = tuple(self.f[f"flow.pr.{team}.{k}"] for k in
                        ("merge-to-release-days", "revert-rate-pct", "merged", "released", "awaiting-release"))
            self.assertEqual(got, (m2r, rate, merged, released, waiting), team)
            self.assertEqual(self.f[f"flow.baseline.{team}.merge-to-release-days"], m2r)

    def test_reverts_waiting_for_a_release(self):
        self.assertEqual(self.f["flow.pr.unreleased-reverts"],
                         "auth-service#416 (20 days), growth-web#667 (5 days), mobile-app#320 (4 days)")

    def test_pr_with_no_team_counts_nowhere(self):
        # ci-pipeline#72 is by the director (team null): Platform's eight merges leave it out.
        self.assertEqual(self.f["flow.pr.platform.merged"], "8")

    def test_none_source_says_no_data(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = config_with(t, sources={"code.pull-requests": '{ kind = "none" }'})
            code, out, err = run_script("flow-stats", "--config", cfg, "--write-baseline")
            self.assertEqual(code, 0, err)
            self.assertIn("no data for code.pull-requests", out)
            base = json.loads((Path(t) / "flow-baseline-2026-09-01.json").read_text(encoding="utf-8"))
            self.assertIsNone(base["metrics"]["platform.revert-rate-pct"])  # no data, not a guess
            self.assertEqual(base["no_source"]["revert-rate-pct"], "no data for code.pull-requests")
            code, _, _ = run_script("flow-stats", "--config", cfg, "--fact", "flow.pr.platform.merged")
            self.assertEqual(code, 1)


class TestBaseline(unittest.TestCase):
    def test_baseline_written_and_second_run_shows_change(self):
        with tempfile.TemporaryDirectory() as t:
            first = config_with(t)
            code, out, err = run_script("flow-stats", "--config", first, "--write-baseline")
            self.assertEqual(code, 0, err)
            path = Path(t) / "flow-baseline-2026-09-01.json"
            self.assertTrue(path.is_file(), out)
            base = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(base["as_of"], "2026-09-01")
            self.assertEqual(base["metrics"]["ledger.cfr-pct"], 22)
            self.assertEqual(base["metrics"]["platform.merge-to-release-days"], 9.5)
            self.assertEqual(base["metrics"]["ledger.revert-rate-pct"], 25)
            self.assertEqual(base["no_source"], {})
            self.assertIn("No earlier baseline", out)

            # A run on the same day doesn't compare the baseline with itself.
            code, out, err = run_script("flow-stats", "--config", first)
            self.assertIn("No earlier baseline", out)

            # Two weeks later, Ledger's CFR has come down: the second run shows it.
            dora = json.loads((REPO / "mock-data/metrics/dora.json").read_text(encoding="utf-8-sig"))
            dora["squads"]["ledger"][-1]["change_failure_rate_pct"] = 18
            moved = Path(t) / "dora.json"
            moved.write_text(json.dumps(dora), encoding="utf-8")
            second = config_with(t, today="2026-09-15",
                                 sources={"metrics.dora": f'{{ kind = "file", path = {toml_path(moved)} }}'})
            code, out, err = run_script("flow-stats", "--config", second, "--write-baseline")
            self.assertEqual(code, 0, err)
            self.assertIn("Change since the baseline of 2026-09-01", out)
            self.assertRegex(out, r"ledger\.cfr-pct\s+22\s+18\s+-4\s+better")
            code, out, err = run_script("flow-stats", "--config", second, "--fact", "flow.change.ledger.cfr-pct")
            self.assertEqual(out.strip(), "-4")
            self.assertTrue((Path(t) / "flow-baseline-2026-09-15.json").is_file())

    def test_against_a_given_baseline(self):
        code, out, err = run_script("flow-stats", "--against", EARLIER, "--fact", "flow.compared-with")
        self.assertEqual((code, out.strip()), (0, "2026-08-18"), err)


class TestTeamLevelOnly(unittest.TestCase):
    def test_no_person_id_in_any_script_output(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = config_with(t)
            outputs = []
            for args in ((), ("--json",), ("--facts",), ("--against", EARLIER), ("--write-baseline",)):
                code, out, err = run_script("flow-stats", "--config", cfg, *args)
                self.assertEqual(code, 0, err)
                outputs.append(out)
            outputs.append((Path(t) / "flow-baseline-2026-09-01.json").read_text(encoding="utf-8"))
        for out in outputs:
            self.assertIsNone(PERSON.search(out), PERSON.search(out) and PERSON.search(out).group(0))
            self.assertNotIn("assignee_id", out)

    def test_no_line_pairs_a_person_with_a_workload_number(self):
        self.assertEqual(workload_lines(REPORT.read_text(encoding="utf-8")), [])
        # the check itself catches a planted per-person figure
        self.assertTrue(workload_lines("| owen-blake | 14 points in progress |"))
        self.assertFalse(workload_lines("| LED-125 | owner owen-blake | 2026-09-01 |"))


class TestBaselineReport(unittest.TestCase):
    def test_header_and_checks(self):
        parsed = rp.read_report(REPORT)
        meta = cc.load_source_meta()
        self.assertEqual(parsed["tier"], cc.strictest_tier([meta[k]["tier"] for k in parsed["sources"]]))
        self.assertEqual(parsed["tier"], "private")  # career.engineers was read
        for row in parsed["figures"]:
            self.assertTrue(row["check"].startswith("python scripts/"), row)
        code, out, err = run_script("claims-check", REPORT)
        self.assertEqual(code, 0, out + err)
        code, out, err = run_script("drift-check", REPORT, "--dir", REPORT.parent)
        self.assertEqual(code, 0, out + err)

    def test_report_shows_change_and_names_missing_metrics(self):
        text = REPORT.read_text(encoding="utf-8")
        self.assertIn("Baseline and change since 2026-08-18", text)
        self.assertIn("## Merge to release and reverts", text)
        self.assertIn("| platform | 8 | 6 | 2 | 9.5 | 7 | 1 | 14% |", text)
        self.assertNotIn("No data for merge-to-release", text)
        for key in ("PLT-205", "LED-125", "GRW-307", "PLT-212"):
            self.assertIn(key, text)


if __name__ == "__main__":
    unittest.main()
