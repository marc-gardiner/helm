"""End-to-end: the real UI server process, a real headless browser, the journeys a person makes.

Each journey starts from the token link the server prints, clicks through the screens the
way Marc would, and fails on any uncaught JavaScript error, console error or failed request.
The server runs the example config with output_dir set to a temp folder holding copies of
some baselines, their `Config: example` line pointed at that config so their Checks really
run. No network beyond 127.0.0.1. Skipped (with the reason) when no Chrome or Edge exists.
"""

import http.server
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser import Browser, find_browser, start_server  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
BASELINE = REPO / "tests" / "baseline"
REPORTS = ["okr-review-retro.md", "leads-note.md", "flow-audit.md", "risk-scan-leads.md", "ops-calendar.md"]
SHOTS = Path(tempfile.gettempdir()) / "helm-e2e-shots"
FAKE_ENV = dict(os.environ, HELM_UI_CLAUDE=str(REPO / "tests" / "ui" / "fake_claude.py"), FAKE_CLAUDE_MODE="success")


def make_config(folder, extra=""):
    out = Path(folder) / "out"
    out.mkdir(parents=True, exist_ok=True)
    text = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
    text = text.replace('output_dir = ".untracked/"', f"output_dir = '{out.as_posix()}'") + extra
    cfg = Path(folder) / "e2e.config.toml"
    cfg.write_text(text, encoding="utf-8")
    for name in REPORTS:
        body = (BASELINE / name).read_text(encoding="utf-8")
        (out / name).write_text(body.replace("Config: example", f"Config: {cfg.as_posix()}", 1), encoding="utf-8")
    return cfg, out


def drain(proc):
    threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed: set HELM_E2E_BROWSER to run the browser journeys")
class Journeys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="helm-e2e-")
        cls.config, cls.out = make_config(cls.tmp)
        # the fake claude: the Runs screen asks `claude` for its status, and tests never touch the real one
        cls.proc, cls.url = start_server(cls.config, env=FAKE_ENV)
        drain(cls.proc)
        cls.base = cls.url.split("/?", 1)[0]
        cls.b = Browser().__enter__()
        cls.b.go(cls.url)  # the token link: the page keeps the token and takes it out of the URL

    @classmethod
    def tearDownClass(cls):
        cls.b.__exit__(None, None, None)
        cls.proc.terminate()
        cls.proc.wait(timeout=30)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.b.errors.clear()

    def tearDown(self):
        failed = any(e for _, e in (self._outcome.result.errors + self._outcome.result.failures) if e)
        if failed:
            SHOTS.mkdir(exist_ok=True)
            self.b.screenshot(SHOTS / f"{self._testMethodName}.png")
        self.assertEqual(self.b.errors, [], "browser errors on this journey")

    def visit(self, h, needle):
        self.b.hash(h)
        self.b.wait_text(needle)

    # -- journeys --

    def test_01_token_link_lands_on_home_with_panels(self):
        self.assertEqual(self.b.js("location.pathname + location.search"), "/")  # the token is gone from the URL
        self.visit("#/home", "What needs attention")
        for panel in ("Decisions asked for", "Coming up", "Risks", "Checks failing", "Stale reports", "Config health",
                      "Pinned figures"):
            self.assertIn(panel, self.b.text("main"))
        self.b.wait(lambda: self.b.count("section.panel li") > 5, what="Home lists filled")
        self.assertIn("Config: example".split(":")[0], self.b.text(".topbar"))
        # every pinned fact has a value, none "unknown"
        self.b.wait(lambda: "not run" not in self.b.text("main"), what="pinned figures run")
        self.assertNotIn("unknown", " ".join(self.b.js("[...document.querySelectorAll('section.panel td')].map(t => t.innerText)")))

    def test_02_every_nav_screen_loads(self):
        expect = {"Home": "What needs attention", "Reports": "OKR review and retro prep", "Skills": "flow-audit",
                  "Sources": "finops.cloud-spend", "Figures": "finops-spend", "Runs": "Default model opus"}
        names = self.b.js("[...document.querySelectorAll('#nav a')].map(a => a.innerText.trim())")
        for name in names:
            self.assertIn(name, expect, f"a new nav screen {name!r}: add what it should show")
        for name, needle in expect.items():
            with self.subTest(screen=name):
                self.b.click_text(name, "#nav a")
                self.b.wait_text(needle)
                self.assertTrue(self.b.js("document.querySelector('#nav a.active').innerText.trim()") == name)

    def test_03_report_figures_are_checked_live(self):
        self.visit("#/reports", "OKR review and retro prep")
        self.b.click("main a[href*='okr-review-retro']")  # the report's title links to it
        self.b.wait_text("Figures")
        self.b.wait(lambda: "checking…" not in self.b.text("main") and self.b.count(".status-ok") > 3, timeout=180,
                    what="claims re-check to finish")
        self.assertEqual(self.b.count("main .status-wrong"), 0)
        self.assertIn("shareable", self.b.text(".report-view") or self.b.text("main"))

    def test_04_share_check_enables_copy(self):
        self.visit("#/report/leads-note.md", "Share")
        self.assertTrue(self.b.js("[...document.querySelectorAll('button')].find(b => b.innerText === 'Copy Markdown').disabled"))
        self.b.click_text("Check for leads", "button")
        self.b.wait(lambda: "safe for the leads" in self.b.text("main") or "not safe to share" in self.b.text("main"),
                    timeout=180, what="share-check result")
        self.assertIn("safe for the leads", self.b.text("main"))
        self.assertFalse(self.b.js("[...document.querySelectorAll('button')].find(b => b.innerText === 'Copy Markdown').disabled"))

    def test_05_figure_explorer_runs_and_links_to_fact_history(self):
        self.visit("#/figures/okr-scorecard", "python scripts/okr-scorecard.py")
        self.b.click_text("Run", "button")
        self.b.wait_text("okr.krs", timeout=120)
        self.assertIn("shareable", self.b.text("main"))
        self.b.click("a[href='#/fact/okr.krs']")
        self.b.wait_text("Fact history")
        self.b.wait_text("OKR review and retro prep")  # the report that cites okr.krs

    def test_06_mermaid_diagram_draws(self):
        self.visit("#/report/flow-audit.md", "Dependency")
        self.b.wait(lambda: self.b.count(".mermaid svg") >= 1, timeout=60, what="the Mermaid SVG")
        self.assertEqual(self.b.count(".mermaid-failed"), 0)

    def test_07_sources_and_skills_link_through(self):
        self.visit("#/skills/okr-review", "Data it reads")
        self.assertIn("okrs", self.b.text("main"))
        self.visit("#/sources/okrs", "okrs")
        self.assertIn("shareable", self.b.text("main"))

    def test_08_without_the_token_the_api_is_refused_and_the_page_says_why(self):
        token = self.url.split("token=", 1)[1]
        # the page itself holds no data and loads; every API call needs the X-Helm-Token header
        with urllib.request.urlopen(self.base + "/", timeout=30) as r:
            self.assertEqual(r.status, 200)
        for headers in ({}, {"Cookie": f"helm_ui={token}"}, {"X-Helm-Token": "wrong"}):
            with self.assertRaises(urllib.error.HTTPError, msg=str(headers)) as cm:
                urllib.request.urlopen(urllib.request.Request(self.base + "/api/meta", headers=headers), timeout=30)
            self.assertEqual(cm.exception.code, 403)
        with urllib.request.urlopen(urllib.request.Request(self.base + "/api/meta", headers={"X-Helm-Token": token}),
                                    timeout=30) as r:
            self.assertEqual(r.status, 200)
        # this browser keeps the token in localStorage (this origin only), not in a cookie or the URL
        self.assertEqual(self.b.js("document.cookie"), "")
        self.assertEqual(self.b.js("localStorage.getItem('helm-ui-token')"), token)
        self.assertNotIn("token", self.b.js("location.href"))
        # a browser that never opened the link gets one clear message
        with Browser() as fresh:
            fresh.go(self.base + "/")
            fresh.wait_text("Open the link")
            self.assertIn("Open the link python ui/server.py printed (it has a one-time token).", fresh.text("main"))
            self.assertEqual([e for e in fresh.errors if "/api/meta" not in e], [])

    def test_09_a_page_on_another_local_port_cannot_use_helm(self):
        # security.md #1: the session cookie went to every 127.0.0.1 port, and a page on another
        # port made Helm run a figure script with an <img>. Now there is no cookie, the token sits in
        # this origin's localStorage, and cross-site requests are refused.
        token = self.url.split("token=", 1)[1]
        probe = urllib.parse.quote(json.dumps(["--release", "xport-probe-123"]))
        page = (f'<!doctype html><title>other</title><link rel="icon" href="data:,"><img src="{self.base}/api/figures/run?script=release-readiness'
                f'&args={probe}"><script>fetch("{self.base}/api/meta", {{mode: "no-cors", credentials: "include"}})'
                '.finally(() => { document.title = "done"; });</script>').encode()
        seen = []

        class Other(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.headers.get("Cookie") or "")
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)

            def log_message(self, *a):
                pass

        other = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Other)
        other.handle_error = lambda *a: None  # the browser drops its idle keep-alive connections
        threading.Thread(target=other.serve_forever, daemon=True).start()
        try:
            self.b.go(f"http://127.0.0.1:{other.server_address[1]}/")
            self.b.wait(lambda: self.b.js("document.title") == "done", what="the other page's requests")
            self.b.pump(1.0)
            self.assertIsNone(self.b.js("localStorage.getItem('helm-ui-token')"))  # not readable from there
        finally:
            other.shutdown()
            other.server_close()
        self.assertFalse([c for c in seen if token in c], "the other server got Helm's token")
        cache = self.out / ".helm-ui" / "cache" / "figures"
        ran = [f.name for f in cache.glob("*.json") if "xport-probe-123" in f.read_text(encoding="utf-8")] \
            if cache.is_dir() else []
        self.assertEqual(ran, [], "the other page made Helm run a figure script")
        self.b.errors.clear()  # the refused requests from the other page are the point of this test
        self.b.go(self.base + "/")
        self.b.hash("#/home")
        self.b.wait_text("What needs attention")

    def test_10_no_screen_is_wider_than_the_window(self):
        # usability.md U5: at 390 px every screen was 847 px wide; tables stretched the page at 1024
        screens = [("#/home", "What needs attention"), ("#/reports", "OKR review and retro prep"),
                   ("#/skills", "flow-audit"), ("#/sources", "finops.cloud-spend"), ("#/figures", "finops-spend"),
                   ("#/runs", "Default model opus"), ("#/figures/flow-stats", "Facts"),
                   ("#/report/flow-audit.md", "Figures"), ("#/report/leads-note.md", "Share"),
                   ("#/run/new/ops-calendar", "Check and show approval"), ("#/sources/okrs", "okrs"),
                   ("#/fact/okr.krs", "Fact history")]
        wide = []
        try:
            for width in (390, 1024, 1400):
                self.b.viewport(width)
                for h, needle in screens:
                    self.visit(h, needle)
                    self.b.pump(0.5)
                    sw, cw = self.b.js("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                    if sw > cw:
                        wide.append(f"{width}px {h}: page is {sw}px wide in a {cw}px window")
                # the tall wrapped top bar scrolls away on a narrow screen; it stays put on a wide one
                position = self.b.js("getComputedStyle(document.querySelector('.topbar')).position")
                if position != ("static" if width == 390 else "sticky"):
                    wide.append(f"{width}px: the top bar is {position}")
                # a long --config path is cut short; the whole path is in the badge's title
                self.assertIn("e2e.config.toml", self.b.js("document.querySelector('.badge.config').title"))
        finally:
            self.b.viewport(None)
        self.assertEqual(wide, [], "\n".join(wide))


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed")
class RealData(unittest.TestCase):
    def test_nothing_runs_on_page_load_with_real_data(self):
        tmp = tempfile.mkdtemp(prefix="helm-e2e-real-")
        try:
            cfg, out = make_config(tmp, '\n"zz.real-system" = { kind = "command", run = "git log -1" }\n')
            proc, url = start_server(cfg, env=FAKE_ENV)
            drain(proc)
            try:
                with Browser() as b:
                    b.go(url)
                    b.hash("#/home")
                    b.wait_text("What needs attention")
                    self.assertIn("REAL DATA", b.text("#realdata"))
                    b.wait(lambda: "not run yet" in b.text("main"), what="panels showing the cache only")
                    self.assertFalse((out / ".helm-ui" / "cache" / "figures").exists()
                                     and any((out / ".helm-ui" / "cache" / "figures").iterdir()),
                                     "a figure script ran on page load")
                    self.assertEqual(b.errors, [])
            finally:
                proc.terminate()
                proc.wait(timeout=30)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
