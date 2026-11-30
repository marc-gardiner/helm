"""End-to-end: the browser halves of the checks, reports and Home fixes (UI test round, lane B).

  test data      Home's Checks failing panel queues, says "Checking…", and redraws when the
                 worker is idle (reports-checks #3, usability U1); no "null" after a share check
                 (U2); the Reports Config column shows a short label (U4).
  real data      a check of an earlier version is greyed as stale and matched to rows by fact id
                 and value, never by line number (reports-checks #6).
  empty folder   first-time Home and Reports say "No reports yet" (U3); editing the config to
                 read real data brings up the REAL DATA banner on the next screen (reports-checks #1).

Real server process, real headless browser, the fake claude. Skipped when no Chrome or Edge exists.
"""

import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser import Browser, find_browser, start_server  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
BASELINE = REPO / "tests" / "baseline"
FAKE_ENV = dict(os.environ, HELM_UI_CLAUDE=str(REPO / "tests" / "ui" / "fake_claude.py"), FAKE_CLAUDE_MODE="success")
REAL = '\n"zz.real-system" = { kind = "command", run = "git log -1" }\n'
CONFIG_NAME = "lane-b.config.toml"


def make_config(folder, reports=(), extra=""):
    out = Path(folder) / "out"
    out.mkdir(parents=True, exist_ok=True)
    text = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
    text = text.replace('output_dir = ".untracked/"', f"output_dir = '{out.as_posix()}'") + extra
    cfg = Path(folder) / CONFIG_NAME
    cfg.write_text(text, encoding="utf-8")
    for name in reports:
        body = (BASELINE / name).read_text(encoding="utf-8")
        (out / name).write_text(body.replace("Config: example", f"Config: {cfg.as_posix()}", 1), encoding="utf-8")
    return cfg, out


def drain(proc):
    threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()


class Served:
    """A server process and a browser on it, for one test."""

    def __init__(self, reports=(), extra=""):
        self.tmp = tempfile.mkdtemp(prefix="helm-e2e-b-")
        self.config, self.out = make_config(self.tmp, reports, extra)

    def __enter__(self):
        self.proc, self.url = start_server(self.config, env=FAKE_ENV)
        drain(self.proc)
        self.b = Browser().__enter__()
        self.b.go(self.url)
        return self

    def __exit__(self, *exc):
        try:
            self.b.__exit__(None, None, None)
        finally:
            self.proc.terminate()
            self.proc.wait(timeout=30)
            self.proc.stdout.close()
            shutil.rmtree(self.tmp, ignore_errors=True)

    def call(self, method, path):
        """api()/post() from the page's own lib.js, so the request carries whatever the page authenticates with."""
        fn = "post" if method == "POST" else "api"
        return self.b.js(f"import('/static/lib.js').then(m => m.{fn}({path!r}))")


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed: set HELM_E2E_BROWSER to run the browser journeys")
class TestData(unittest.TestCase):
    def test_home_checks_panel_queues_and_redraws_without_a_reload(self):
        with Served(["okr-review-retro.md", "leads-note.md"]) as s:
            text = (s.out / "okr-review-retro.md").read_text(encoding="utf-8")
            wrong = text.replace("| okr.krs | key results this quarter | 8 |", "| okr.krs | key results this quarter | 9 |")
            self.assertNotEqual(wrong, text)
            # an earlier As of: drift calls the difference CHANGED (not failing), so only its claims can list it
            wrong = wrong.replace("As of: 2026-09-01", "As of: 2026-08-01", 1)
            (s.out / "okr-review-planted.md").write_text(wrong, encoding="utf-8")
            b = s.b
            b.hash("#/home")
            b.wait_text("Checks failing")
            b.js("window.__sameLoad = 1")
            panel = "[...document.querySelectorAll('section.panel')].find(p => p.querySelector('h2').innerText === 'Checks failing')"
            b.wait(lambda: b.js(f"!!{panel}.querySelector(\"a[href*='okr-review-planted']\")"), timeout=240,
                   what="the wrong report listed in Checks failing, with no reload")
            b.wait(lambda: "Checking" not in b.js(f"{panel}.innerText"), timeout=240, what="the panel to say checks are done")
            self.assertEqual(b.js("window.__sameLoad"), 1, "the page was reloaded")
            self.assertNotIn("not checked", b.js(f"{panel}.innerText"))
            self.assertEqual(b.errors, [])

    def test_share_line_has_no_null_and_config_label_is_short(self):
        with Served(["leads-note.md"]) as s:
            b = s.b
            b.hash("#/report/leads-note.md")
            b.wait_text("Share")
            b.click_text("Check for leads", "button")
            b.wait(lambda: "safe for the leads" in b.text("main") or "not safe to share" in b.text("main"),
                   timeout=180, what="share-check result")
            self.assertIn("safe for the leads", b.text("main"))
            self.assertNotIn("null", b.text("main"))
            b.hash("#/reports")
            b.wait(lambda: b.count("table.reports td .badge.config") > 0, what="the reports table")
            cell = b.js("document.querySelector('table.reports td .badge.config').innerText.trim()")
            self.assertEqual(cell, CONFIG_NAME)
            title = b.js("document.querySelector('table.reports td .badge.config').title")
            self.assertIn(s.config.as_posix(), title)
            self.assertEqual(b.errors, [])


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed")
class RealDataStaleRows(unittest.TestCase):
    def test_rows_from_an_earlier_check_are_stale_and_matched_by_fact_and_value(self):
        with Served(["leads-note.md"], extra=REAL) as s:
            b = s.b
            b.hash("#/reports")
            b.wait_text("Weekly note")
            s.call("POST", "/api/recheck/leads-note.md")
            b.wait(lambda: s.call("GET", "/api/checks/leads-note.md")["claims"]["state"] == "checked", timeout=180,
                   what="the clicked re-check")
            p = s.out / "leads-note.md"
            text = p.read_text(encoding="utf-8")
            first = "| leads.asks.14d | Asks of the leads"
            self.assertIn(first, text)
            row = ("| leads.asks.14d | Asks of the leads (typo) | 12345 | `x` | "
                   "`python scripts/leads-note-inputs.py --fact leads.asks.14d` |\n")
            p.write_text(text.replace(first, row + first, 1), encoding="utf-8")
            b.hash("#/report/leads-note.md")
            b.wait(lambda: b.count("table.figures tbody tr") == 4, what="the Figures table")
            cells = b.js("[...document.querySelectorAll('table.figures tbody tr')].map(tr => "
                         "({value: tr.children[2].innerText.trim(), status: tr.children[6].innerText, "
                         "ok: !!tr.children[6].querySelector('.status-ok'), stale: tr.classList.contains('row-stale')}))")
            new = next(c for c in cells if c["value"] == "12345")
            self.assertFalse(new["ok"], f"the new row borrowed another row's ok: {cells}")
            self.assertIn("not checked", new["status"])
            old = [c for c in cells if c["value"] != "12345"]
            self.assertTrue(all(c["stale"] and "stale" in c["status"] for c in old), cells)
            self.assertEqual(b.errors, [])


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed")
class EmptyFolder(unittest.TestCase):
    def test_first_time_screens_and_a_config_edit_to_real_data(self):
        with Served() as s:
            b = s.b
            b.hash("#/home")
            b.wait_text("Checks failing")
            b.wait_text("No reports yet")
            self.assertNotIn("Every skill's latest report is current", b.text("main"))
            b.hash("#/reports")
            b.wait_text("No reports yet")
            self.assertNotIn("No reports match", b.text("main"))
            self.assertTrue(b.js("document.getElementById('realdata').hidden"))
            with open(s.config, "a", encoding="utf-8") as f:
                f.write(REAL)
            b.hash("#/home")
            b.wait(lambda: "REAL DATA" in b.text("#realdata"), what="the REAL DATA banner after the config edit")
            self.assertEqual(b.errors, [])


if __name__ == "__main__":
    unittest.main()
