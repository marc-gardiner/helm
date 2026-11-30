"""Regression tests for the low findings of the 2026-11-30 UI test pass: rendering and the report list
(.untracked/ui-test/lows-triage.md). Each test failed against main at 2d7ed5e, except the two guards
(emphasis still renders; a junction inside output_dir still counts).
  MarkdownEdges   reports-checks #8 (slow emphasis), #9 (deep quotes), security #7 (backslash host links)
  Junctions       security #8: a link or junction in output_dir to an outside folder is never read
No model, no network.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import BASELINE, REPO, Running  # noqa: E402

from helm_ui import checks, markdown  # noqa: E402

WIN = os.name == "nt"


class MarkdownEdges(unittest.TestCase):
    def test_long_unclosed_emphasis_renders_in_linear_time(self):
        for opener in ("*a ", "**a ", "_a ", "__a "):
            t = time.perf_counter()
            markdown.render(opener * 30000)
            self.assertLess(time.perf_counter() - t, 1.0, opener)  # was 25-40 s for "*a " * 30000

    def test_emphasis_still_renders(self):
        self.assertEqual(markdown.render("**bold** and *it* and _it_ and __b__"),
                         "<p><strong>bold</strong> and <em>it</em> and <em>it</em> and <strong>b</strong></p>")
        self.assertIn("<em>a <strong>b</strong> c</em>", markdown.render("*a **b** c*"))
        self.assertIn("snake_case_name", markdown.render("snake_case_name"))

    def test_deep_quote_nesting_is_capped(self):
        html = markdown.render("> " * 1200 + "deep")  # was RecursionError (a 500)
        self.assertEqual(html.count("<blockquote>"), markdown.MAX_QUOTE_DEPTH)
        self.assertIn("deep", html)
        self.assertEqual(markdown.render("> > two\n").count("<blockquote>"), 2)

    def test_backslash_host_links_are_refused(self):
        for target in ("/\\evil.example/x", "\\/evil.example/x", "\\\\evil.example/x", "//evil.example/x"):
            html = markdown.render(f"[x]({target})")
            self.assertNotIn("<a ", html, target)
            self.assertIn("link-refused", html, target)
        self.assertNotIn("<a ", markdown.render("[x](/\t\\evil.example/x)"))  # whitespace: not a link at all
        self.assertIn('<a href="/ok/x">', markdown.render("[x](/ok/x)"))
        self.assertIn('<a href="sub\\x.md">', markdown.render("[x](sub\\x.md)"))


@unittest.skipUnless(WIN, "directory junctions are Windows-only (symlinks need admin there)")
class Junctions(unittest.TestCase):
    def setUp(self):
        self.outside = Path(tempfile.mkdtemp(prefix="helm-outside-"))
        text = (BASELINE / "leads-note.md").read_text(encoding="utf-8")
        (self.outside / "secret2.md").write_text(text.replace("# ", "# Secret ", 1), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.outside, ignore_errors=True)

    def junction(self, r):
        link = r.out / "j"
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(self.outside)], check=True, capture_output=True)
        self.addCleanup(lambda: os.rmdir(link) if link.exists() else None)
        return link

    def test_index_and_drift_skip_a_junction_out_of_output_dir(self):
        with Running(reports=[BASELINE / "leads-note.md"]) as r:
            self.junction(r)
            files = [f["id"] for f in r.client.get_json("/api/reports")[1]["files"]]
            self.assertEqual(files, ["leads-note.md"])  # was also j/secret2.md, with its title and tier
            drift = r.client.get_json("/api/drift")[1]["reports"]
            self.assertEqual(sorted(drift), ["leads-note.md"])
            self.assertFalse(any(f[1].startswith("j/") for f in checks.drift_files(r.ctx)))

    def test_a_junction_inside_output_dir_still_counts(self):
        with Running(reports=[]) as r:
            inner = r.out / "real"
            inner.mkdir()
            shutil.copy2(BASELINE / "leads-note.md", inner / "leads-note.md")
            subprocess.run(["cmd", "/c", "mklink", "/J", str(r.out / "alias"), str(inner)], check=True,
                           capture_output=True)
            try:
                ids = {f["id"] for f in r.client.get_json("/api/reports")[1]["files"]}
            finally:
                os.rmdir(r.out / "alias")
            self.assertIn("real/leads-note.md", ids)

    def test_drift_check_cli_skips_it_too(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            shutil.copy2(BASELINE / "leads-note.md", folder / "leads-note.md")
            text = (BASELINE / "leads-note.md").read_text(encoding="utf-8")
            changed = text.replace("| 9 |", "| 10 |", 1)
            self.assertNotEqual(changed, text)
            (self.outside / "secret2.md").write_text(changed, encoding="utf-8")
            subprocess.run(["cmd", "/c", "mklink", "/J", str(folder / "j"), str(self.outside)], check=True,
                           capture_output=True)
            try:
                r = subprocess.run([sys.executable, "scripts/drift-check.py", str(folder / "leads-note.md"),
                                    "--dir", str(folder)], cwd=REPO, capture_output=True, text=True)
            finally:
                os.rmdir(folder / "j")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)  # was 1: a CONTRADICTION with j/secret2.md


if __name__ == "__main__":
    unittest.main()
