"""Regression tests for the checks, reports and Home fixes (UI test round, lane B).

Each class names the bug it pins (.untracked/ui-test/reports-checks.md, security.md, usability.md):
  ConfigReload      reports-checks #1 and #11: the config is re-read when it changes; today is per use
  ShareConfig       reports-checks #2: a share pass counts only under the config it ran under
  HomeFailing       reports-checks #3 / usability U1: stale, checking, not checked; Home queues with test data
  DriftKey          reports-checks #4: Home's drift notices header-less .md files; one key for Home and Reports
  DriftOnePass      reports-checks #5: one pass, same answers as drift-check's compare(), fast at 300 reports
  NotUtf8           reports-checks #7: a non-UTF-8 report is a report with an error, and fails on Home
  CheckArguments    security #4: a report's Checks get the explorer's outside-file test plus UNC refusal
  EmptyAndLabels    usability U3 (first-time Home) and U4 (short Config label)
The browser-side halves (per-row stale results, "null" text, empty states, Home polling) are
in tests/e2e/test_checks_journey.py.
"""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import BASELINE, REPO, Running  # noqa: E402

from helm_ui import checks, core, figures, reports  # noqa: E402

REAL = '\n"zz.real-system" = { kind = "command", run = "git log -1" }\n'


def stage(r, files):
    """Copy baselines into r.out with `Config:` naming r.config, so their Checks run."""
    for f in r.out.glob("*.md"):
        f.unlink()
    for f in files:
        text = f.read_text(encoding="utf-8")
        text = re.sub(r"^Config:\s*example\b", f"Config: {r.config.resolve().as_posix()}", text, count=1, flags=re.M)
        (r.out / f.name).write_text(text, encoding="utf-8")


def wait_idle(r, limit=300):
    end = time.time() + limit
    while time.time() < end:
        w = checks.worker(r.ctx, create=False)
        if not w or not w.busy():
            return
        time.sleep(0.5)
    raise AssertionError("claims checks did not finish")


def touch_config(r, extra="\n# edited\n"):
    """Append to the config and make sure its mtime moves."""
    before = r.config.stat().st_mtime_ns
    with open(r.config, "a", encoding="utf-8") as f:
        f.write(extra)
    if r.config.stat().st_mtime_ns == before:
        os.utime(r.config, ns=(before + 10_000_000, before + 10_000_000))


def cli(args):
    env = {k: v for k, v in os.environ.items() if k != "HELM_CONFIG"}
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, *map(str, args)], cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env, timeout=300)


class ConfigReload(unittest.TestCase):
    def test_editing_the_config_to_read_real_data_stops_checks_on_load(self):
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "leads-note.md"])
            self.assertTrue(r.ctx.auto_checks)
            _, meta = r.client.get_json("/api/meta")
            self.assertEqual(meta["config"]["real_data"], [])
            touch_config(r, REAL)
            _, meta = r.client.get_json("/api/meta")
            self.assertTrue(meta["config"]["real_data"], "the top bar must learn the config now reads real data")
            self.assertFalse(meta["config"]["auto_checks"])
            calls = []
            real_exec = figures._execute
            figures._execute = lambda *a, **k: calls.append(a) or real_exec(*a, **k)
            try:
                _, chk = r.client.get_json("/api/checks/leads-note.md")
                _, home = r.client.get_json("/api/home")
            finally:
                figures._execute = real_exec
            self.assertEqual(chk["claims"]["state"], "not checked")
            self.assertFalse(chk["auto_checks"])
            w = checks.worker(r.ctx, create=False)
            self.assertTrue(w is None or w.started == 0, "a GET queued a check after the config turned real")
            self.assertEqual(calls, [], "Home ran a script on load after the config turned real")
            self.assertTrue(home["coming_up"]["not_run"])

    def test_a_check_queued_with_test_data_is_dropped_once_the_config_reads_real_data(self):
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "leads-note.md"])
            w = checks.Worker(r.ctx)
            touch_config(r, REAL)  # turns real before the queued check's turn comes
            w.submit("leads-note.md")
            end = time.time() + 30
            while w.busy() and time.time() < end:
                time.sleep(0.1)
            self.assertEqual(w.started, 0)
            self.assertEqual(w.dropped, 1)
            w.submit("leads-note.md", explicit=True)  # a Re-check click still runs
            end = time.time() + 120
            while w.busy() and time.time() < end:
                time.sleep(0.2)
            self.assertEqual(w.started, 1)

    def test_output_dir_and_today_follow_the_config(self):
        with Running(reports=[]) as r:
            self.assertEqual(r.ctx.today.isoformat(), "2026-09-01")  # the example config's today
            text = r.config.read_text(encoding="utf-8")
            r.config.write_text(re.sub(r"(?m)^today\s*=.*$", 'today = "2026-10-05"', text), encoding="utf-8")
            os.utime(r.config, ns=(time.time_ns(), time.time_ns()))
            self.assertEqual(r.ctx.today.isoformat(), "2026-10-05")
            _, meta = r.client.get_json("/api/meta")
            self.assertEqual(meta["config"]["today"], "2026-10-05")

    def test_today_is_worked_out_per_use_when_the_config_has_none(self):
        with Running(reports=[]) as r:
            text = r.config.read_text(encoding="utf-8")
            r.config.write_text(re.sub(r"(?m)^today\s*=.*$", "", text), encoding="utf-8")
            ctx = core.Context(str(r.config))
            self.assertEqual(ctx.today, dt.date.today())

            class Tomorrow(dt.date):
                @classmethod
                def today(cls):
                    return dt.date(2031, 1, 2)

            real_dt = core.dt
            core.dt = types.SimpleNamespace(date=Tomorrow, datetime=dt.datetime)
            try:
                self.assertEqual(ctx.today, dt.date(2031, 1, 2), "today was fixed when the server started")
                self.assertEqual(ctx.summary()["today"], "2031-01-02")
            finally:
                core.dt = real_dt


class ShareConfig(unittest.TestCase):
    def test_a_share_pass_is_tied_to_the_config_it_ran_under(self):
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "leads-note-all-hands.md"])
            rid = "leads-note-all-hands.md"
            status, _, body = r.client.request("POST", f"/api/share/{rid}", body={"audience": "leads"})
            self.assertEqual(status, 200, body)
            self.assertTrue(json.loads(body)["copy_allowed"])
            status, _ = r.client.get_json(f"/api/share-text/{rid}?audience=leads")
            self.assertEqual(status, 200)
            touch_config(r)  # (a) the config changed after the pass
            _, chk = r.client.get_json(f"/api/checks/{rid}")
            self.assertFalse(chk["share"]["leads"]["copy_allowed"])
            self.assertFalse(chk["share"]["leads"]["current"])
            self.assertEqual(chk["share"]["leads"]["changed"], "config")
            status, _ = r.client.get_json(f"/api/share-text/{rid}?audience=leads")
            self.assertEqual(status, 409)
            # (b) another config, same output_dir: the pass doesn't carry over
            status, _, body = r.client.request("POST", f"/api/share/{rid}", body={"audience": "leads"})
            self.assertTrue(json.loads(body)["copy_allowed"])
            other = r.tmp / "other.config.toml"
            shutil.copy2(r.config, other)
            ctx_b = core.Context(str(other))
            e = reports.entry(ctx_b, rid)
            self.assertFalse(checks.share_status(ctx_b, e)["leads"]["copy_allowed"])
            with self.assertRaises(core.HttpError):
                checks.share_text(ctx_b, e, "leads")


class HomeFailing(unittest.TestCase):
    def test_home_queues_checks_with_test_data_and_says_so(self):
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "okr-review-retro.md"])
            _, h = r.client.get_json("/api/home")
            f = h["failing"]
            self.assertIn("checking", f)
            self.assertGreaterEqual(f["checking"], 1, "Home must queue the checks it is missing (test data)")
            wait_idle(r)
            _, f = r.client.get_json("/api/checks-summary")
            self.assertEqual((f["failing"], f["checking"], f["not_checked"], f["stale"]), ([], 0, [], []))
            # (a) a passing report edited to state a wrong value: Home queues it and then lists it
            p = r.out / "okr-review-retro.md"
            text = p.read_text(encoding="utf-8")
            wrong = text.replace("| okr.krs | key results this quarter | 8 |", "| okr.krs | key results this quarter | 9 |")
            self.assertNotEqual(wrong, text)
            p.write_text(wrong, encoding="utf-8")
            _, h = r.client.get_json("/api/home")
            self.assertGreaterEqual(h["failing"]["checking"], 1)
            wait_idle(r)
            _, f = r.client.get_json("/api/checks-summary")
            self.assertEqual([x["id"] for x in f["failing"]], ["okr-review-retro.md"])
            self.assertEqual(f["failing"][0]["claims"]["result"], "failing")
            self.assertFalse(f["failing"][0]["claims"]["stale"])
            self.assertEqual(cli(["scripts/claims-check.py", p, "--config", r.config]).returncode, 1)
            # (b) fixed again: until it is re-checked, the old failure is shown as stale
            p.write_text(text, encoding="utf-8")
            _, f = r.client.get_json("/api/checks-summary")  # never starts a check
            self.assertEqual([x["id"] for x in f["failing"]], ["okr-review-retro.md"])
            self.assertTrue(f["failing"][0]["claims"]["stale"])

    def test_real_data_home_lists_reports_not_checked_and_runs_nothing(self):
        r = Running(reports=[])
        r.config.write_text(r.config.read_text(encoding="utf-8") + REAL, encoding="utf-8")
        stage(r, [BASELINE / "okr-review-retro.md", BASELINE / "leads-note.md"])
        with r:
            _, h = r.client.get_json("/api/home")
            f = h["failing"]
            self.assertEqual(f["checking"], 0)
            self.assertEqual(sorted(x["id"] for x in f["not_checked"]), ["leads-note.md", "okr-review-retro.md"])
            self.assertIsNone(checks.worker(r.ctx, create=False))


class DriftKey(unittest.TestCase):
    def test_home_drift_notices_an_edit_to_a_header_less_file(self):
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "leads-note.md"])
            notes = r.out / "notes.md"
            row = "| leads.asks.14d | asks | {} | x | |\n"
            head = "# Notes\n\n## Figures\n\n| Fact id | Figure | Value | Source | Check |\n|---|---|---|---|---|\n"
            notes.write_text(head + row.format(9), encoding="utf-8")
            _, h = r.client.get_json("/api/home")
            self.assertEqual([x for x in h["failing"]["failing"] if x["drift"]["contradictions"]], [])
            notes.write_text(head + row.format(5), encoding="utf-8")
            self.assertEqual(cli(["scripts/drift-check.py", r.out / "leads-note.md", "--dir", r.out]).returncode, 1)
            _, h = r.client.get_json("/api/home")
            hit = [x for x in h["failing"]["failing"] if x["id"] == "leads-note.md"]
            self.assertTrue(hit and hit[0]["drift"]["contradictions"] == 1, h["failing"])

    def test_home_and_reports_share_one_drift_cache(self):
        with Running() as r:
            r.client.get_json("/api/home")
            first = r.ctx._drift_cache
            r.client.get_json("/api/reports")
            r.client.get_json("/api/checks-summary")
            r.client.get_json("/api/home")
            self.assertIs(r.ctx._drift_cache, first, "Home and Reports worked drift out again with another key")


def _compare_view(ctx, path):
    contradictions, changes = checks.drift_check.compare(path, ctx.output_dir)
    view = lambda hits: [(f, a, b, ctx.rel(p), d) for f, a, b, p, d in hits]  # noqa: E731
    return view(contradictions), view(changes)


def _pass_view(entry):
    view = lambda hits: [(h["fact_id"], h["value"], h["earlier_value"], h["earlier_id"], h["earlier_as_of"])  # noqa: E731
                         for h in hits]
    return view(entry["contradictions"]), view(entry["changes"])


class DriftOnePass(unittest.TestCase):
    def test_every_baseline_matches_compare(self):
        with Running() as r:
            planted = (r.out / "okr-review-retro.md").read_text(encoding="utf-8").replace(
                "| okr.krs | key results this quarter | 8 |", "| okr.krs | key results this quarter | 9 |")
            (r.out / "sub").mkdir()
            (r.out / "sub" / "okr-review-planted.md").write_text(planted, encoding="utf-8")
            result = checks.drift_all(r.ctx)["reports"]
            files = checks.drift_files(r.ctx)
            self.assertEqual(set(result), {rid for _p, rid, _s in files})
            for p, rid, _s in files:
                with self.subTest(report=rid):
                    self.assertEqual(_pass_view(result[rid]), _compare_view(r.ctx, p))
            self.assertTrue(result["sub/okr-review-planted.md"]["contradictions"])

    def test_three_hundred_reports_in_well_under_five_seconds(self):
        with Running() as r:
            originals = sorted(r.out.glob("*.md"))
            for i in range(6):
                sub = r.out / f"copy{i}"
                sub.mkdir()
                for f in originals:
                    shutil.copy2(f, sub / f.name)
            files = sorted((p, p.relative_to(r.out).as_posix()) for p in r.out.rglob("*.md"))
            self.assertGreaterEqual(len(files), 300)
            getattr(checks, "_drift_parsed", {}).clear()  # no parse is cached from an earlier test
            t0 = time.time()
            result = checks.drift_all(r.ctx)["reports"]
            secs = time.time() - t0
            self.assertLess(secs, 5, f"drift over {len(files)} files took {secs:.1f}s")
            t0 = time.time()
            checks.drift_all(r.ctx)
            self.assertLess(time.time() - t0, 1, "a cached drift answer must be cheap")
            for p, rid in files[::37]:  # a sample: compare() itself re-reads every file per report
                with self.subTest(report=rid):
                    self.assertEqual(_pass_view(result[rid]), _compare_view(r.ctx, p))


class NotUtf8(unittest.TestCase):
    def test_a_cp1252_report_is_a_report_with_an_error_and_fails_on_home(self):
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "leads-note.md"])
            text = (r.out / "leads-note.md").read_text(encoding="utf-8")
            bad = text.replace("Weekly", "Café weekly").replace("—", "-").encode("cp1252", errors="replace")
            (r.out / "cafe-note.md").write_bytes(bad)
            _, data = r.client.get_json("/api/reports")
            e = next(f for f in data["files"] if f["id"] == "cafe-note.md")
            self.assertTrue(e["is_report"], "a non-UTF-8 report must not hide under 'no header'")
            self.assertIn("not UTF-8", e["error"])
            self.assertEqual(e["claims"]["state"], "unreadable")
            self.assertEqual(cli(["scripts/claims-check.py", r.out / "cafe-note.md", "--config", r.config]).returncode, 1)
            _, f = r.client.get_json("/api/checks-summary")
            row = [x for x in f["failing"] if x["id"] == "cafe-note.md"]
            self.assertTrue(row, "the unreadable report must be in Checks failing")
            self.assertIn("not UTF-8", row[0]["error"])
            _, rep = r.client.get_json("/api/reports/cafe-note.md")
            self.assertIn("not UTF-8", rep["error"])


class CheckArguments(unittest.TestCase):
    def test_network_and_drive_relative_paths_are_refused_by_their_text(self):
        with Running(reports=[]) as r:
            seen = []
            real = figures.outside_file
            figures.outside_file = lambda ctx, arg: seen.append(arg) or real(ctx, arg)
            try:
                for arg in (r"\\10.255.255.2\share\g.md", "//10.255.255.2/share/g.md", r"\\?\C:\x.md", r"\\.\pipe\x",
                            "--file=//host/s/g.md", "C:x.md", "c:"):
                    with self.subTest(arg=arg):
                        argv = [sys.executable, "scripts/goal-check.py", arg, "--fact", "goal.x"]
                        self.assertTrue(checks.argument_refusal(r.ctx, argv))
                        self.assertNotIn(arg, seen, "the filesystem was asked about a network path")
            finally:
                figures.outside_file = real
            ok = [sys.executable, "scripts/okr-scorecard.py", "--fact", "okr.krs"]
            self.assertIsNone(checks.argument_refusal(r.ctx, ok))

    def test_opening_a_report_never_runs_a_check_that_reads_outside_files(self):
        with Running(reports=[]) as r:
            secret = r.tmp / "secret.md"  # outside the repo and output_dir
            secret.write_text("# Secret\n\n## Figures\n\n| Fact id | Figure | Value | Source | Check |\n"
                              "|---|---|---|---|---|\n| goal.x.start | x | 1 | x | |\n", encoding="utf-8")
            text = (BASELINE / "leads-note.md").read_text(encoding="utf-8")
            text = text.replace("Config: example", f"Config: {r.config.resolve().as_posix()}", 1)
            rows = (f"| goal.x.start | outside | 1 | `x` | `python scripts/goal-check.py {secret.as_posix()} --fact goal.x.start` |\n"
                    "| goal.y.start | unc | 1 | `x` | `python scripts/goal-check.py //127.0.0.1/helm-no-such-share/g.md --fact goal.y.start` |\n")
            text = text.rstrip("\n") + "\n" + rows
            (r.out / "leads-note.md").write_text(text, encoding="utf-8")
            t0 = time.time()
            r.client.get_json("/api/checks/leads-note.md")
            wait_idle(r)
            _, chk = r.client.get_json("/api/checks/leads-note.md")
            by_fact = {row["fact_id"]: row for row in chk["claims"]["rows"]}
            for fact, word in (("goal.x.start", "outside"), ("goal.y.start", "network")):
                with self.subTest(fact=fact):
                    self.assertEqual(by_fact[fact]["status"], "refused", by_fact[fact])
                    self.assertIn(word, by_fact[fact]["detail"])
            self.assertEqual(by_fact["leads.asks.14d"]["status"], "ok")
            self.assertLess(time.time() - t0, 120)


class EmptyAndLabels(unittest.TestCase):
    def test_empty_output_dir_says_no_reports_yet(self):
        with Running(reports=[]) as r:
            _, h = r.client.get_json("/api/home")
            self.assertEqual(h["reports"], 0)
            _, data = r.client.get_json("/api/reports")
            self.assertEqual(data["files"], [])

    def test_config_column_label_is_short(self):
        self.assertEqual(reports.short_config("example"), "example")
        self.assertEqual(reports.short_config("Local"), "local")
        self.assertEqual(reports.short_config("C:/Users/x/AppData/Local/Temp/helm/smoke.config.toml"), "smoke.config.toml")
        self.assertEqual(reports.short_config(r"D:\a\b\c.toml"), "c.toml")
        self.assertIsNone(reports.short_config(""))
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "leads-note.md"])
            _, data = r.client.get_json("/api/reports")
            e = data["files"][0]
            self.assertEqual(e["config_short"], r.config.name)
            self.assertTrue(e["config_matches"])


if __name__ == "__main__":
    unittest.main()
