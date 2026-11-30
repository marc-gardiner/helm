"""End-to-end, Phase 2: run a skill from the browser with a fake `claude` (no model, no network).

Skills → the ops-calendar card → Run… → Check and show approval → Approve and run →
live progress → done, with the report it wrote listed and its checks passing, then the
run shows on the Runs screen. A second journey opens the run form while Claude Code is
signed out: it says so, and nothing can be planned or approved.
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
from test_journeys import make_config  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FAKE = REPO / "tests" / "ui" / "fake_claude.py"


def serve(mode, tmp):
    cfg, out = make_config(tmp)
    env = dict(os.environ, HELM_UI_CLAUDE=str(FAKE), FAKE_CLAUDE_MODE=mode)
    proc, url = start_server(cfg, env=env)
    threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()
    return proc, url, out


@unittest.skipUnless(find_browser(), "no Chrome or Edge installed: set HELM_E2E_BROWSER to run the browser journeys")
class RunJourney(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="helm-e2e-run-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_run_a_skill_from_the_skills_screen(self):
        proc, url, out = serve("success", self.tmp)
        try:
            with Browser() as b:
                b.go(url)
                b.hash("#/skills/ops-calendar")
                b.wait_text("Run this skill")
                b.click("a[href='#/run/new/ops-calendar']")
                b.wait_text("Check and show approval")
                b.click_text("Check and show approval", "button")
                b.wait_text("Approve and run")
                approval = b.text("main")
                for word in ("private", "opus", "3"):  # the tier it may read, the model, the cap
                    self.assertIn(word, approval)
                b.click_text("Approve and run", "button")
                b.wait(lambda: b.js("location.hash").startswith("#/run/2"), what="the progress page")
                b.wait_text("Result", timeout=120)
                page = b.text("main")
                self.assertIn("done", page)
                self.assertIn("ops-calendar.md", page)
                self.assertTrue((out / "ops-calendar.md").exists())
                self.assertEqual(b.count("main .status-wrong") + b.count("main .status-fail"), 0)
                b.click_text("Runs", "#nav a")
                b.wait_text("ops-calendar")
                self.assertEqual(b.errors, [])
        finally:
            proc.terminate()
            proc.wait(timeout=30)

    def test_mode_buttons_fill_only_literal_words(self):
        """usability.md U6: a mode button puts no placeholder syntax in the arguments, and a plan with
        placeholder syntax left in is refused, saying why."""
        proc, url, _ = serve("success", self.tmp)
        args = "input[aria-label='Arguments']"
        try:
            with Browser() as b:
                b.go(url)
                b.hash("#/run/new/capacity-plan")
                b.wait_text("Check and show approval")
                mode = "hours [start end] [--move person:<id>=<team> | duty:<id>=<team>]"
                b.wait_text(mode)
                b.click_text(mode, "button")
                self.assertEqual(b.js(f"document.querySelector({args!r}).value"), "hours ")
                self.assertEqual(b.js(f"document.querySelector({args!r}).placeholder"), mode)
                b.hash("#/run/new/backlog-health")
                b.wait_text("[team|all]")
                b.click_text("[team|all]", "button")
                self.assertEqual(b.js(f"document.querySelector({args!r}).value"), "")
                self.assertEqual(b.js(f"document.querySelector({args!r}).placeholder"), "[team|all]")
                b.fill(args, "[team|all]")
                b.click_text("Check and show approval", "button")
                b.wait_text("Refused", timeout=120)
                self.assertIn("placeholder", b.text("main"))
                self.assertNotIn("Approve and run", b.text("main"))
                self.assertEqual(b.errors, [])
        finally:
            proc.terminate()
            proc.wait(timeout=30)

    def test_signed_out_offers_no_run(self):
        proc, url, _ = serve("signed-out", self.tmp)
        try:
            with Browser() as b:
                b.go(url)
                # Straight away, while Home is still loading (its figure cache is empty): Home used to
                # finish last and draw over this screen. Each navigation now has its own box.
                b.hash("#/run/new/ops-calendar")
                b.wait_text("Check and show approval")
                # signed out: the form says why and the plan button is disabled, so nothing can start
                self.assertIn("not signed in", b.text("main"))
                self.assertTrue(b.js("[...document.querySelectorAll('button')]"
                                     ".find(x => x.innerText === 'Check and show approval').disabled"))
                self.assertNotIn("Approve and run", b.text("main"))
                self.assertEqual(b.errors, [])
        finally:
            proc.terminate()
            proc.wait(timeout=30)


if __name__ == "__main__":
    unittest.main()
