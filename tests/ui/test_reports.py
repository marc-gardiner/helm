"""UI task 1.3: the reports index, skill mapping, Markdown renderer and report endpoints
(plans/helm-ui.md, "Reports browser and report view", "Testing" → Reports)."""

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import BASELINE, REPO, Running, core  # noqa: E402

import report_parts as rp  # noqa: E402  (scripts/ is on sys.path via core)
from helm_ui import markdown, reports  # noqa: E402

BASELINES = sorted(BASELINE.glob("*.md"))
HOSTILE = """# Hostile report

Config: example · As of: 2026-09-01 · Tier: internal
Sources: `work.tickets`

## Summary
- **Main finding:** <script>alert('body')</script> and <img src=x onerror=alert(1)>
- **Decisions asked for:** none

| Name | Note |
|---|---|
| <script>alert(1)</script> | <img src=x onerror="alert(2)"> |
| [click](javascript:alert(3)) | [also](JaVaScRiPt:alert(4)) and [data](data:text/html,<b>x</b>) |
| ok<br/>two | [fine](https://example.invalid/x) and [anchor](#summary) |

<iframe src="javascript:alert(5)"></iframe>
"""


class Baselines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = Running().__enter__()
        cls.c = cls.srv.client
        status, cls.listing = cls.c.get_json("/api/reports")
        assert status == 200, cls.listing
        cls.by_id = {f["id"]: f for f in cls.listing["files"]}

    @classmethod
    def tearDownClass(cls):
        cls.srv.__exit__(None, None, None)

    def test_every_baseline_is_listed(self):
        self.assertEqual(sorted(self.by_id), sorted(p.name for p in BASELINES))

    def test_every_baseline_parses_like_report_parts_and_renders(self):
        for p in BASELINES:
            with self.subTest(report=p.name):
                status, data = self.c.get_json(f"/api/reports/{p.name}")
                self.assertEqual(status, 200, data)
                want = json.loads(json.dumps(rp.read_report(p)))  # tuples -> lists, as JSON carries them
                self.assertEqual(data["parsed"], want)
                self.assertTrue(data["html"].strip())
                self.assertEqual(data["is_report"], bool(want["config"] or want["tier"]))
                self.assertEqual(len(data["figures"]), len(want["figures"]))
                self.assertNotIn("<script", data["html"].lower())

    def test_header_less_baseline_shows_no_header(self):
        f = self.by_id["flow-audit.md"]  # finops-review gained its header in task 0.2
        self.assertFalse(f["is_report"])
        self.assertEqual(f["header"], "no header")
        self.assertEqual(self.by_id["leads-note.md"]["header"], "ok")

    def test_skill_mapping_covers_the_baselines(self):
        skills = {p.parent.name for p in (REPO / ".claude" / "skills").glob("*/SKILL.md")}
        unmatched = sorted(i for i, f in self.by_id.items() if f["skill"] == "unmatched")
        # key-numbers.md is the baseline runs' answer sheet, not a skill's report (and has no header)
        self.assertEqual(unmatched, ["key-numbers.md"])
        self.assertFalse(self.by_id["key-numbers.md"]["is_report"])
        for i, f in self.by_id.items():
            if f["skill"] != "unmatched":
                self.assertIn(f["skill"], skills, i)
                self.assertTrue(Path(i).stem.startswith(f["skill"]), i)
        self.assertEqual(self.by_id["one-on-one-kit-peer.md"]["skill"], "one-on-one-kit")
        self.assertEqual(self.by_id["ops-calendar-shout-outs.md"]["skill"], "ops-calendar")

    def test_summary_and_decisions(self):
        f = self.by_id["leads-note.md"]
        self.assertIn("go/no-go owner", f["decisions"])
        self.assertEqual([s["label"] for s in f["summary"]][:2], ["Main finding", "Headline numbers"])
        self.assertTrue(reports.is_none("none."))
        self.assertFalse(reports.is_none(f["decisions"]))
        self.assertIn("Datawatch seat right-size", self.by_id["finops-review.md"]["decisions"])
        self.assertIsNone(self.by_id["flow-audit.md"]["decisions"])  # no header, no Summary

    def test_filters_and_pillars(self):
        self.assertIn("flow-audit", self.listing["skills"])
        self.assertEqual(self.listing["tiers"], ["private", "internal", "shareable"])
        self.assertTrue(self.listing["pillars"])
        self.assertTrue(self.by_id["flow-audit.md"]["pillar"].startswith("1"))

    def test_private_rows_and_share_offer(self):
        f = self.by_id["capacity-plan-hours.md"]
        self.assertEqual(f["tier"], "private")
        self.assertFalse(f["share_offered"])
        self.assertTrue(self.by_id["leads-note.md"]["share_offered"])
        self.assertFalse(self.by_id["flow-audit.md"]["share_offered"])  # no header: no tier to share from

    def test_mermaid_block_becomes_pre_mermaid(self):
        _, data = self.c.get_json("/api/reports/flow-audit.md")
        self.assertTrue(data["has_mermaid"])
        m = re.search(r'<pre class="mermaid">(.*?)</pre>', data["html"], re.S)
        self.assertIsNotNone(m)
        self.assertTrue(m.group(1).startswith("graph LR"))
        self.assertIn("&lt;br/&gt;", m.group(1))  # diagram text is escaped; mermaid reads it back as text
        self.assertNotIn("<br/>", m.group(1))

    def test_figures_section_split_from_body(self):
        _, data = self.c.get_json("/api/reports/okr-review-retro.md")
        self.assertNotIn('id="h-figures"', data["html"])
        self.assertIn('id="h-figures"', data["figures_html"])
        self.assertNotIn("Config: example", data["html"])  # the header strip shows it

    def test_ids_cannot_leave_output_dir(self):
        for path in ("/api/reports/../smoke.config.toml", "/api/reports/..%2Fsmoke.config.toml",
                     "/api/reports/..%5Csmoke.config.toml", "/api/reports/x/../../smoke.config.toml",
                     "/api/reports/.helm-ui/cache/drift.json", "/api/reports/%2e%2e/smoke.config.toml",
                     "/api/reports/nope.md", "/api/checks/../smoke.config.toml",
                     "/api/share-text/../smoke.config.toml?audience=leads"):
            status, _ = self.c.get_json(path)
            self.assertEqual(status, 404, path)
        status, _, _ = self.c.request("POST", "/api/share/../smoke.config.toml", body={"audience": "leads"})
        self.assertEqual(status, 404)

    def test_views_are_served(self):
        for v in ("reports", "report"):
            status, _, body = self.c.request("GET", f"/static/views/{v}.js")
            self.assertEqual(status, 200, v)
            self.assertNotRegex(body.decode("utf-8"), r"https?://")
        _, meta = self.c.get_json("/api/meta")
        self.assertIn("reports", meta["views"])
        self.assertIn("report", meta["views"])


class Index(unittest.TestCase):
    def test_nested_files_hostile_text_template_mapping_and_cache(self):
        with Running(reports=[BASELINE / "leads-note.md"]) as r:
            sub = r.out / "2026" / "09"
            sub.mkdir(parents=True)
            (sub / "hostile-notes.md").write_text(HOSTILE, encoding="utf-8")
            (r.out / "org-change-2026-09-01.md").write_text("# Org change\n\nTier: internal\n", encoding="utf-8")
            (r.out / "loop-notes.md").write_text("Just notes.\n", encoding="utf-8")
            (r.ctx.state_dir / "cache").mkdir(parents=True)
            (r.ctx.state_dir / "cache" / "ignored.md").write_text("# not listed\n", encoding="utf-8")
            _, data = r.client.get_json("/api/reports")
            by_id = {f["id"]: f for f in data["files"]}
            self.assertEqual(sorted(by_id), ["2026/09/hostile-notes.md", "leads-note.md", "loop-notes.md",
                                             "org-change-2026-09-01.md"])
            self.assertEqual(by_id["org-change-2026-09-01.md"]["skill"], "org-design")
            self.assertEqual(by_id["org-change-2026-09-01.md"]["skill_match"], "template")
            self.assertEqual(by_id["loop-notes.md"]["skill"], "unmatched")
            self.assertEqual(by_id["loop-notes.md"]["header"], "no header")

            status, rep = r.client.get_json("/api/reports/2026/09/hostile-notes.md")
            self.assertEqual(status, 200, rep)
            html = rep["html"]
            low = html.lower()
            for bad in ("<script", "<img", "<iframe", "javascript:", "data:text/html", "onerror=\"", "<b>x"):
                if bad in ("javascript:", "data:text/html"):
                    self.assertNotRegex(low, r'href="\s*(javascript|data):', bad)
                else:
                    self.assertNotIn(bad, low, bad)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
            self.assertIn("&lt;img src=x onerror=&quot;alert(2)&quot;&gt;", html)
            self.assertIn("ok<br/>two", html)
            self.assertIn('<a href="#summary">anchor</a>', html)
            self.assertIn('href="https://example.invalid/x"', html)
            self.assertIn('class="link-refused"', html)

            # the cache follows the file: an edit shows up on the next request
            f = r.out / "loop-notes.md"
            f.write_text("# Now a title\n\nConfig: example\n", encoding="utf-8")
            import os
            st = f.stat()
            os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000_000))
            _, data = r.client.get_json("/api/reports")
            again = {x["id"]: x for x in data["files"]}["loop-notes.md"]
            self.assertEqual(again["title"], "Now a title")
            self.assertTrue(again["is_report"])
            self.assertFalse(any(p.suffix == ".md" for p in r.ctx.state_dir.rglob("*") if p.name != "ignored.md"))


class Renderer(unittest.TestCase):
    def test_links(self):
        for bad in ("javascript:alert(1)", "JAVASCRIPT:x", "vbscript:x", "data:text/html,x", "//evil.example/x",
                    "file:///etc/passwd"):
            html = markdown.render(f"[x]({bad})")
            self.assertNotIn("<a ", html, bad)
        for good, want in (("https://a.invalid/b", 'href="https://a.invalid/b"'), ("#top", 'href="#top"'),
                           ("docs/SOURCES.md", 'href="docs/SOURCES.md"')):
            self.assertIn(want, markdown.render(f"[x]({good})"))

    def test_only_br_passes_through(self):
        html = markdown.render('a<br>b<BR/>c<br />d <b onclick="x">e</b> &amp; <style>x</style>')
        self.assertEqual(html.count("<br/>"), 3)
        self.assertNotIn("<b ", html)
        self.assertNotIn("<style", html)
        self.assertIn("&amp;amp;", html)

    def test_lists_tasks_quotes_code(self):
        html = markdown.render("- [ ] open\n- [x] done\n  - child\n1. one\n2. two\n\n> **q**\n\n"
                               "```\n<b>code</b>\n```\n\n`<i>` and **b** *i* _u_ snake_case_name")
        self.assertIn('<li class="task"><input type="checkbox" disabled> open', html)
        self.assertIn("disabled checked> done<ul><li>child</li></ul>", html)
        self.assertIn("<ol><li>one</li><li>two</li></ol>", html)
        self.assertIn("<blockquote><p><strong>q</strong></p></blockquote>", html)
        self.assertIn("<pre><code>&lt;b&gt;code&lt;/b&gt;</code></pre>", html)
        self.assertIn("<code>&lt;i&gt;</code>", html)
        self.assertIn("<em>i</em>", html)
        self.assertIn("<em>u</em>", html)
        self.assertIn("snake_case_name", html)

    def test_table_with_escaped_pipe_and_alignment(self):
        html = markdown.render("| a | b |\n|:--|--:|\n| x \\| y | `z` |")
        self.assertIn('<td style="text-align:left">x | y</td>', html)
        self.assertIn('<td style="text-align:right"><code>z</code></td>', html)


if __name__ == "__main__":
    unittest.main()
