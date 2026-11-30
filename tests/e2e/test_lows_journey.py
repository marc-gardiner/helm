"""End-to-end: the browser halves of the low findings (.untracked/ui-test/lows-triage.md).

  Screens       unknown route (U13), not-found screens (U12), the active nav item (U14), a bad run
                deep link (U11), the skill page (U20, U21, U23)
  Run form      an edit takes the approval card away (U9), Enter asks for one (U10), the config is
                named once (U22), a lost connection is said (runs #13), a report naming another
                config shows "not re-checked" (U24)
  Presentation  code spans on Home and in Figures (U15), Decisions capped (U16), thousands
                separators (U17), "Copied" only when copied (U18), the claims summary in words
                (U19), live values on an uncited fact (U27)
  Report view   Copy turns off when the file changes (reports-checks #10), Mermaid labels are SVG
                text, so a label's <img> never reaches the page (security #6)

Real server process, real headless browser, the fake claude. Each test failed against main at
2d7ed5e. Skipped when no Chrome or Edge exists.
"""

import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser import Browser, find_browser, start_server  # noqa: E402
from test_checks_journey import BASELINE, REPO, Served, make_config  # noqa: E402

FAKE = REPO / "tests" / "ui" / "fake_claude.py"
ALL = sorted(p.name for p in BASELINE.glob("*.md"))
NOT_FOUND_ERRORS = re.compile(r"^HTTP 404 |status of 404 \(Not Found\)")


def real_errors(b):
    """The page's errors, less the 404s a not-found screen asks for on purpose."""
    return [e for e in b.errors if not NOT_FOUND_ERRORS.search(e)]


def active_nav(b):
    return b.js("[...document.querySelectorAll('#nav a.active')].map(a => a.dataset.view)")


def soon(b, fn, timeout=10):
    """True when fn() holds within `timeout` seconds (for a check inside a subTest, which goes on either way)."""
    try:
        return b.wait(fn, timeout=timeout)
    except AssertionError:
        return False


def serve(mode, tmp, reports=()):
    cfg, out = make_config(tmp, reports)
    env = dict(os.environ, HELM_UI_CLAUDE=str(FAKE), FAKE_CLAUDE_MODE=mode)
    proc, url = start_server(cfg, env=env)
    threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()
    return proc, url, out, cfg


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed: set HELM_E2E_BROWSER to run the browser journeys")
class Screens(unittest.TestCase):
    def test_routes_not_found_and_active_nav(self):
        with Served(reports=["leads-note.md"]) as s:
            b = s.b
            b.wait_text("What needs attention")
            with self.subTest("U13 unknown route"):  # was Home, drawn under the wrong URL
                b.hash("#/doesnotexist")
                self.assertTrue(soon(b, lambda: "No such screen" in b.text("main")))
                self.assertNotIn("What needs attention", b.text("main"))
                self.assertEqual(active_nav(b), [])
            with self.subTest("U14 active nav"):  # was none on report, fact and run pages
                b.hash("#/report/leads-note.md")
                b.wait_text("Figures")
                self.assertEqual(active_nav(b), ["reports"])
                b.hash("#/fact/leads.asks.14d")
                b.wait_text("Fact history")
                self.assertEqual(active_nav(b), ["reports"])
            with self.subTest("U12 not-found screens"):  # was a bare "no such report"
                for hash_, title, back in (("#/report/nope.md", "No such report", "Browse reports"),
                                           ("#/skills/nope", "No such skill", "All skills"),
                                           ("#/run/20990101-000000-abcdef", "No such run", "See all runs")):
                    b.hash(hash_)
                    self.assertTrue(soon(b, lambda: title in b.text("main")), title)
                    page = b.text("main")
                    self.assertIn(hash_.rsplit("/", 1)[1], page)
                    self.assertIn(back, page)
                self.assertEqual(active_nav(b), ["runs"])
            with self.subTest("U11 bad run deep link"):  # was an enabled "Run /bogus" form
                b.hash("#/run/new/bogus")
                self.assertTrue(soon(b, lambda: "No such skill" in b.text("main")))
                self.assertEqual(b.count("main input"), 0)
            self.assertEqual(real_errors(b), [])

    def test_skill_page(self):
        with Served() as s:
            b = s.b
            b.hash("#/skills/ops-calendar")
            b.wait_text("Run this skill")
            with self.subTest("U20 one element for Run this skill"):  # was <a><button>
                self.assertEqual(b.count("main a button"), 0)
                self.assertEqual(b.count("main a.button.primary[href='#/run/new/ops-calendar']"), 1)
            with self.subTest("U21 trigger phrases tucked away"):
                paras = b.js("[...document.querySelectorAll('main > div > p, main .screen > p')]"
                             ".filter(p => !p.closest('details')).map(p => p.innerText).join(' ')")
                self.assertNotIn("Activate on", paras)
                self.assertEqual(b.count("main details.triggers"), 1)
            with self.subTest("U23 script chips are links"):
                self.assertTrue(soon(b, lambda: b.count("main a.chip-link[href^='#/figures/']") > 0, 30))
                b.hash("#/skills")
                self.assertTrue(soon(b, lambda: b.count("main a.chip-link[href^='#/figures/']") > 0, 120))
            self.assertEqual(real_errors(b), [])


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed: set HELM_E2E_BROWSER to run the browser journeys")
class RunForm(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="helm-e2e-lows-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_card_follows_the_inputs_and_enter_submits(self):
        proc, url, _, cfg = serve("success", self.tmp)
        args = "input[aria-label='Arguments']"
        try:
            with Browser() as b:
                b.go(url)
                b.hash("#/run/new/ops-calendar")
                b.wait_text("Check and show approval")
                with self.subTest("U21 no trigger phrases on the run form"):
                    self.assertNotIn("Activate on", b.text("main"))
                b.fill(args, "90")
                with self.subTest("U10 Enter asks for the approval"):
                    b.js(f"document.querySelector({args!r}).dispatchEvent(new KeyboardEvent('keydown', {{key: 'Enter', bubbles: true}}))")
                    self.assertTrue(soon(b, lambda: "Approve and run" in b.text("main"), 60))
                if "Approve and run" not in b.text("main"):  # go on with the button, to check the rest
                    b.click_text("Check and show approval", "button")
                    b.wait_text("Approve and run", timeout=120)
                card = b.text("main")
                self.assertIn("/ops-calendar 90", card)
                with self.subTest("U22 the config path once"):
                    self.assertEqual(len(re.findall(re.escape(cfg.name), card)), 1, card)
                with self.subTest("U9 an edit takes the card away"):  # it kept offering to run 90
                    b.fill(args, "30")
                    self.assertTrue(soon(b, lambda: "Approve and run" not in b.text("main"), 5))
                    self.assertIn("The inputs changed", b.text("main"))
                self.assertEqual(real_errors(b), [])
        finally:
            proc.terminate()
            proc.wait(timeout=30)

    def test_lost_connection_is_said(self):
        os.environ["FAKE_CLAUDE_PIDS"] = str(Path(self.tmp) / "pids.json")  # before the server starts: it passes it on
        proc, url, _, _ = serve("slow", self.tmp)
        try:
            with Browser() as b:
                b.go(url)
                b.hash("#/run/new/ops-calendar")
                b.wait_text("Check and show approval")
                b.click_text("Check and show approval", "button")
                b.wait_text("Approve and run", timeout=120)
                b.click_text("Approve and run", "button")
                b.wait(lambda: b.js("location.hash").startswith("#/run/2"), what="the progress page")
                b.wait_text("Cancel")
                proc.terminate()
                proc.wait(timeout=30)
                b.wait_text("Lost the connection", timeout=30)  # runs #13: the page used to say nothing
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=30)
            os.environ.pop("FAKE_CLAUDE_PIDS", None)

    def test_report_naming_another_config_says_not_rechecked(self):
        proc, url, _, _ = serve("other-config", self.tmp)
        try:
            with Browser() as b:
                b.go(url)
                b.hash("#/run/new/ops-calendar")
                b.wait_text("Check and show approval")
                b.click_text("Check and show approval", "button")
                b.wait_text("Approve and run", timeout=120)
                b.click_text("Approve and run", "button")
                b.wait_text("Result", timeout=120)
                page = b.text("main")
                self.assertIn("other config, not re-checked", page)  # U24: was "claims ok"
                self.assertIn("another config", page)
                self.assertEqual(real_errors(b), [])
        finally:
            proc.terminate()
            proc.wait(timeout=30)


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed: set HELM_E2E_BROWSER to run the browser journeys")
class Presentation(unittest.TestCase):
    def test_home_and_figures_text(self):
        with Served(reports=ALL) as s:
            b = s.b
            b.wait_text("Pinned figures")
            b.wait(lambda: "finops.actual" in b.text("main") and "not run" not in b.text("main"), timeout=120,
                   what="the pinned figures")
            with self.subTest("U17 thousands separators"):
                self.assertTrue(soon(b, lambda: "248,000" in b.text("main"), 5))
            dec = ("[...document.querySelectorAll('section.panel')]"
                   ".find(p => p.querySelector('h2').innerText.startsWith('Decisions'))")
            with self.subTest("U15 code spans on Home"):
                self.assertNotIn("`", b.js(f"{dec}.innerText"))
                self.assertNotIn("`", b.text("main"))
            with self.subTest("U16 Decisions capped"):  # the rest behind "Show N more"
                self.assertIn("Show ", b.js(f"{dec}.innerText"))
                self.assertLessEqual(b.js(f"{dec}.querySelector('ul').children.length"), 5)
            b.hash("#/report/leads-note.md")
            b.wait_text("Figures")
            b.wait(lambda: "Last checked" in b.text("section.checks"), timeout=180, what="the claims check")
            with self.subTest("U19 the claims summary in words"):  # was "ok 18 ok"
                summary = b.text("section.checks .toolbar")
                self.assertNotRegex(summary, r"\bok\b[^\n]*\b\d+ ok\b")
                self.assertRegex(summary, r"All \d+ figures match|\d+ match")
            with self.subTest("U15 code spans in the Source column"):
                sources = b.js("[...document.querySelectorAll('table.figures tbody tr td:nth-child(4)')]"
                               ".map(td => td.innerText).join(' ')")
                self.assertNotIn("`", sources)
                self.assertGreater(b.count("table.figures tbody td:nth-child(4) code"), 0)
            self.assertEqual(real_errors(b), [])

    def test_uncited_fact_shows_the_scripts_value(self):
        with Served(reports=["leads-note.md"]) as s:
            b = s.b
            b.wait(lambda: "248,000" in b.text("main"), timeout=120, what="Home's pinned figures to run")
            b.hash("#/fact/finops.actual")
            b.wait_text("Fact history")
            b.wait_text("From the figure scripts")  # U27: was only "No report … cites this fact"
            page = b.text("main")
            self.assertIn("248000", page)
            self.assertIn("finops-spend", page)
            self.assertEqual(b.count("main a[href^='#/figures/finops-spend']"), 1)
            self.assertEqual(real_errors(b), [])

    def test_copy_says_what_happened_and_turns_off_after_an_edit(self):
        with Served(reports=["leads-note.md"]) as s:
            b = s.b
            b.hash("#/report/leads-note.md")
            b.wait_text("Check for leads")
            b.click_text("Check for leads", "button")
            b.wait_text("safe for the leads", timeout=120)
            copy = "[...document.querySelectorAll('.share-row')][0].querySelectorAll('button')[1]"
            self.assertFalse(b.js(f"{copy}.disabled"))
            # Let the page's own claims check finish first: while it runs the page polls anyway, which
            # would hide the bug (the page sat still once nothing was queued).
            b.wait(lambda: "Last checked" in b.text("section.checks"), timeout=180, what="the claims check")
            b.pump(2.0)
            path = s.out / "leads-note.md"
            with self.subTest("reports-checks #10 Copy turns off after an edit"):
                path.write_text(path.read_text(encoding="utf-8") + "\nedited\n", encoding="utf-8")
                self.assertTrue(soon(b, lambda: b.js(f"{copy}.disabled"), 20))
                self.assertIn("file changed since", b.text("section.share"))
            b.click_text("Check for leads", "button")  # a pass on the edited file, for the Copy checks
            b.wait(lambda: not b.js(f"{copy}.disabled"), timeout=120, what="Copy for the edited file")
            with self.subTest("U18 Copied only when copied"):  # it said "Copied" after the fallback too
                b.js("navigator.clipboard.writeText = () => Promise.reject(new Error('blocked'))")
                b.js(f"{copy}.click()")
                b.wait(lambda: b.count("textarea.copy-fallback") == 1, what="the fallback box")
                self.assertEqual(b.js(f"{copy}.innerText"), "Select the text below and press Ctrl+C")
                b.js("navigator.clipboard.writeText = () => Promise.resolve()")
                b.js(f"{copy}.click()")
                self.assertTrue(soon(b, lambda: b.js(f"{copy}.innerText") == "Copied", 5))
            self.assertEqual(real_errors(b), [])


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed: set HELM_E2E_BROWSER to run the browser journeys")
class Diagrams(unittest.TestCase):
    def test_mermaid_labels_are_svg_text(self):
        with Served(reports=["flow-audit.md"]) as s:
            hostile = ("# Probe\n\nConfig: example · As of: 2026-09-01 · Tier: internal\n\n"
                       "```mermaid\nflowchart TB\n  A[\"<img src='/api/runs/status'> one<br/>two\"] --> B[\"three\"]\n```\n")
            (s.out / "probe.md").write_text(hostile, encoding="utf-8")
            b = s.b
            b.hash("#/report/flow-audit.md")
            b.wait(lambda: b.count(".report-body svg") > 0, timeout=60, what="the diagram")
            text = b.js("document.querySelector('.report-body svg').textContent")
            self.assertIn("SLIPPING NODE", text)  # labels still drawn, as text
            self.assertEqual(b.count(".report-body svg foreignObject"), 0)
            b.hash("#/report/probe.md")
            b.wait(lambda: b.count(".report-body svg") > 0 or b.count(".mermaid-failed") > 0, timeout=60, what="probe")
            b.pump(1.0)
            self.assertEqual(b.count(".report-body img"), 0)  # security #6: no <img> from a label
            self.assertEqual(real_errors(b), [])


if __name__ == "__main__":
    unittest.main()
