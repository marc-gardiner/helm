"""UI task 1.4: trust status matches the three CLIs (plans/helm-ui.md, "Checks and caching",
"Testing" → Checks, decision 2).

Every tests/baseline/*.md is copied into a temp output_dir with its `Config: example` header
rewritten to the temp config's path (a copy of the example config with only output_dir
changed), so the reports are "built with the config in force" and their Checks run. A
planted copy of okr-review-retro.md states one wrong value. Then, for EVERY file:
  - claims: the UI's result (ok / failing) equals claims-check.py's exit code (0 / 1), and its
    per-status counts equal the CLI's summary line;
  - drift: the UI's result and contradiction/change counts equal drift-check.py's;
  - share: for both audiences the UI's pass equals share-check.py's exit code, with the same
    FAIL reasons (private and header-less files get no share action; the CLI fails them too).
The CLIs run in parallel threads to keep the step short.
"""

import json
import os
import re
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import BASELINE, REPO, Running  # noqa: E402

from helm_ui import checks  # noqa: E402

PLANTED = "okr-review-planted.md"
COUNTS = re.compile(r"^(\d+) ok, (\d+) wrong, (\d+) refused, (\d+) error, (\d+) duplicate, (\d+) unchecked$", re.M)
DRIFT = re.compile(r"^(\d+) contradiction\(s\), (\d+) change\(s\)$", re.M)


def cli(args):
    env = {k: v for k, v in os.environ.items() if k != "HELM_CONFIG"}
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, *map(str, args)], cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env, timeout=900)


def stage(r, files=None, real_header=True):
    """Copy baselines into r.out with `Config:` naming r.config; plant one wrong value."""
    for f in r.out.glob("*.md"):
        f.unlink()
    for f in files if files is not None else sorted(BASELINE.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        if real_header:
            text = re.sub(r"^Config:\s*example\b", f"Config: {r.config.resolve().as_posix()}", text, count=1, flags=re.M)
        (r.out / f.name).write_text(text, encoding="utf-8")


def plant(r):
    text = (r.out / "okr-review-retro.md").read_text(encoding="utf-8")
    wrong = text.replace("| okr.krs | key results this quarter | 8 |", "| okr.krs | key results this quarter | 9 |")
    assert wrong != text, "the planted row was not found"
    (r.out / PLANTED).write_text(wrong, encoding="utf-8")


def wait_idle(client, limit=900):
    end = time.time() + limit
    while time.time() < end:
        _, s = client.get_json("/api/checks-summary")
        if not s["checking"]:
            return
        time.sleep(1)
    raise AssertionError("claims checks did not finish")


class MatchesTheCLIs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t0 = time.time()
        cls.srv = Running(reports=[])
        stage(cls.srv)
        plant(cls.srv)
        cls.srv.__enter__()
        cls.c = cls.srv.client
        cls.files = sorted(p.name for p in cls.srv.out.glob("*.md"))
        status = cls.c.request("POST", "/api/recheck", body={})[0]
        assert status == 200
        wait_idle(cls.c)
        cls.ui_secs = time.time() - cls.t0
        cls.ui = {f: cls.c.get_json(f"/api/checks/{f}")[1] for f in cls.files}

    @classmethod
    def tearDownClass(cls):
        cls.srv.__exit__(None, None, None)
        sys.stderr.write(f"\n[test_checks] UI claims over {len(cls.files)} files: {cls.ui_secs:.0f}s; "
                         f"whole class {time.time() - cls.t0:.0f}s\n")

    def path(self, f):
        return self.srv.out / f

    def test_claims_match_claims_check(self):
        with ThreadPoolExecutor(4) as pool:
            runs = dict(zip(self.files, pool.map(
                lambda f: cli(["scripts/claims-check.py", self.path(f), "--config", self.srv.config]), self.files)))
        checked = 0
        for f in self.files:
            with self.subTest(report=f):
                c, r = self.ui[f]["claims"], runs[f]
                self.assertEqual(c["result"], "ok" if r.returncode == 0 else "failing", r.stdout[-1500:])
                m = COUNTS.search(r.stdout)
                if m:  # a report with no Figures table prints no counts line
                    checked += 1
                    self.assertEqual(c["state"], "checked")
                    self.assertTrue(c["checked_at"])
                    want = dict(zip(checks.STATUS_WORDS, map(int, m.groups())))
                    self.assertEqual({k: c["counts"].get(k, 0) for k in checks.STATUS_WORDS}, want)
                else:
                    self.assertEqual(c["state"], "no figures")
        self.assertGreater(checked, 30)
        planted = self.ui[PLANTED]["claims"]
        self.assertEqual(planted["result"], "failing")
        wrong = [row for row in planted["rows"] if row["status"] == "wrong"]
        self.assertEqual([(w["fact_id"], w["value"], w["live"]) for w in wrong], [("okr.krs", "9", "8")])
        self.assertEqual(self.ui["okr-review-retro.md"]["claims"]["result"], "ok")

    def test_drift_matches_drift_check(self):
        with ThreadPoolExecutor(4) as pool:
            runs = dict(zip(self.files, pool.map(
                lambda f: cli(["scripts/drift-check.py", self.path(f), "--config", self.srv.config]), self.files)))
        for f in self.files:
            with self.subTest(report=f):
                d, r = self.ui[f]["drift"], runs[f]
                self.assertEqual(d["result"], "ok" if r.returncode == 0 else "failing", r.stdout[-1500:])
                n, m = map(int, DRIFT.search(r.stdout).groups())
                self.assertEqual((len(d["contradictions"]), len(d["changes"])), (n, m))
        # the planted copy contradicts the real one (same as-of, different value)
        hits = [(h["fact_id"], h["earlier_id"]) for h in self.ui[PLANTED]["drift"]["contradictions"]]
        self.assertIn(("okr.krs", "okr-review-retro.md"), hits)

    def test_share_matches_share_check(self):
        jobs = [(f, a) for f in self.files for a in checks.AUDIENCES]

        def ui_share(job):
            f, a = job
            status, _, body = self.c.request("POST", f"/api/share/{f}", body={"audience": a})
            return status, json.loads(body)

        with ThreadPoolExecutor(4) as pool:
            ui = dict(zip(jobs, pool.map(ui_share, jobs)))
            runs = dict(zip(jobs, pool.map(
                lambda j: cli(["scripts/share-check.py", self.path(j[0]), "--share", j[1], "--config", self.srv.config]),
                jobs)))
        passed = 0
        for job in jobs:
            with self.subTest(report=job[0], audience=job[1]):
                (status, data), r = ui[job], runs[job]
                offered = self.ui[job[0]]["share"]["offered"]
                if not offered:
                    self.assertEqual(status, 409)
                    self.assertEqual(r.returncode, 1, "the CLI should refuse what the UI doesn't offer")
                    continue
                self.assertEqual(status, 200, data)
                self.assertEqual(data["passed"], r.returncode == 0, r.stdout[-1500:])
                fails = [l.strip()[4:].strip() for l in r.stdout.splitlines() if l.strip().startswith("FAIL")]
                self.assertEqual(data["reasons"], fails)
                passed += data["passed"]
        self.assertGreater(passed, 0, "no baseline passed share-check; the comparison proves little")


class CopyNeedsTheHashThatPassed(unittest.TestCase):
    def test_copy_markdown_only_while_the_file_matches(self):
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "leads-note-all-hands.md", BASELINE / "capacity-plan-hours.md"])
            f = r.out / "leads-note-all-hands.md"
            status, _, _ = r.client.request("GET", "/api/share-text/leads-note-all-hands.md?audience=leads")
            self.assertEqual(status, 409)  # nothing passed yet
            status, _, body = r.client.request("POST", "/api/share/leads-note-all-hands.md", body={"audience": "leads"})
            self.assertEqual(status, 200, body)
            rec = json.loads(body)
            self.assertTrue(rec["passed"], rec)
            self.assertTrue(rec["copy_allowed"])
            status, data = r.client.get_json("/api/share-text/leads-note-all-hands.md?audience=leads")
            self.assertEqual(status, 200)
            self.assertEqual(data["markdown"], f.read_bytes().decode("utf-8-sig"))  # exactly the file, line ends too
            status, _ = r.client.get_json("/api/share-text/leads-note-all-hands.md?audience=manager")
            self.assertEqual(status, 409)  # passed for the leads only
            before = f.read_bytes()
            f.write_text(f.read_text(encoding="utf-8") + "\nOne more line.\n", encoding="utf-8")
            status, _ = r.client.get_json("/api/share-text/leads-note-all-hands.md?audience=leads")
            self.assertEqual(status, 409)
            _, chk = r.client.get_json("/api/checks/leads-note-all-hands.md")
            self.assertFalse(chk["share"]["leads"]["current"])
            self.assertFalse(chk["share"]["leads"]["copy_allowed"])
            self.assertEqual(f.read_bytes()[:len(before)], before)  # the UI never edited it
            # private: no share action at all
            status, _, _ = r.client.request("POST", "/api/share/capacity-plan-hours.md", body={"audience": "leads"})
            self.assertEqual(status, 409)
            _, chk = r.client.get_json("/api/checks/capacity-plan-hours.md")
            self.assertFalse(chk["share"]["offered"])
            self.assertFalse(any(p.suffix == ".md" for p in r.ctx.state_dir.rglob("*")))


class OtherConfig(unittest.TestCase):
    def test_reports_built_with_another_config_are_not_rechecked(self):
        with Running(reports=[BASELINE / "okr-review-retro.md"]) as r:  # Config: example, server: a copy
            _, chk = r.client.get_json("/api/checks/okr-review-retro.md")
            self.assertEqual(chk["claims"]["state"], "other config")
            self.assertFalse(chk["config_matches"])
            status, _, _ = r.client.request("POST", "/api/recheck/okr-review-retro.md", body={})
            self.assertEqual(status, 409)
            self.assertIsNone(checks.worker(r.ctx, create=False))


class TestDataChecksOnOpen(unittest.TestCase):
    def test_opening_a_report_queues_its_checks(self):
        with Running(reports=[]) as r:
            stage(r, [BASELINE / "okr-review-retro.md"])
            _, chk = r.client.get_json("/api/checks/okr-review-retro.md")
            self.assertIn(chk["claims"]["state"], ("queued", "checking"))
            wait_idle(r.client, 300)
            _, chk = r.client.get_json("/api/checks/okr-review-retro.md")
            self.assertEqual(chk["claims"]["state"], "checked")
            self.assertEqual(chk["claims"]["result"], "ok")
            self.assertTrue(chk["claims"]["checked_at"])


class RealData(unittest.TestCase):
    def test_get_never_starts_a_check_with_real_data(self):
        r = Running(reports=[])
        text = r.config.read_text(encoding="utf-8")
        r.config.write_text(text + '"zz.real-system" = { kind = "command", run = "git log -1" }\n', encoding="utf-8")
        stage(r, [BASELINE / "okr-review-retro.md", BASELINE / "leads-note.md"])
        with r:
            self.assertTrue(r.ctx.real_data)
            self.assertFalse(r.ctx.auto_checks)
            for path in ("/api/reports", "/api/reports/okr-review-retro.md", "/api/checks/okr-review-retro.md",
                         "/api/checks/leads-note.md", "/api/checks-summary", "/api/drift"):
                status, _ = r.client.get_json(path)
                self.assertEqual(status, 200, path)
            w = checks.worker(r.ctx, create=False)
            self.assertTrue(w is None or w.started == 0, "a GET started a check with real data")
            self.assertFalse((r.ctx.state_dir / "cache" / "claims").exists())
            _, chk = r.client.get_json("/api/checks/okr-review-retro.md")
            self.assertEqual(chk["claims"]["state"], "not checked")
            self.assertIsNone(chk["claims"]["checked_at"])
            # only a POST runs it
            status, _, _ = r.client.request("POST", "/api/recheck/okr-review-retro.md", body={})
            self.assertEqual(status, 200)
            wait_idle(r.client, 300)
            _, chk = r.client.get_json("/api/checks/okr-review-retro.md")
            self.assertEqual(chk["claims"]["state"], "checked")
            self.assertTrue(chk["claims"]["checked_at"])
            # after an edit, a GET shows the last result as stale and still runs nothing
            f = r.out / "okr-review-retro.md"
            f.write_text(f.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            started = checks.worker(r.ctx).started
            _, chk = r.client.get_json("/api/checks/okr-review-retro.md")
            self.assertEqual(chk["claims"]["state"], "stale")
            self.assertTrue(chk["claims"]["checked_at"])
            self.assertEqual(checks.worker(r.ctx).started, started)


if __name__ == "__main__":
    unittest.main()
