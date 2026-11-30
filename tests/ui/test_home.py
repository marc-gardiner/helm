"""UI task 1.6: Home panels and ui/home.toml. Every line links to its report or script."""

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import REPO, Running  # noqa: E402

from helm_ui import figures, home, reports  # noqa: E402


class Home(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = Running().__enter__()
        status, cls.h = cls.srv.client.get_json("/api/home")
        assert status == 200, cls.h

    @classmethod
    def tearDownClass(cls):
        cls.srv.__exit__(None, None, None)

    def test_panels_present(self):
        for k in ("decisions", "coming_up", "risks", "stale", "failing", "config_health", "pinned"):
            self.assertIn(k, self.h)

    def test_every_line_links_to_a_report_or_script(self):
        ids = {e["id"] for e in reports.index(self.srv.ctx)}
        for d in self.h["decisions"]:
            self.assertIn(d["id"], ids)
            self.assertFalse(d["text"].lower().startswith("none"))
        for s in self.h["stale"]:
            self.assertIn(s["id"], ids)
        if self.h["risks"]:
            self.assertIn(self.h["risks"]["id"], ids)
        self.assertEqual(self.h["coming_up"]["script"], "ops-dates")
        names = {s["name"] for s in figures.list_scripts(self.srv.ctx)}
        for p in self.h["pinned"]:
            self.assertIn(p["script"], names)

    def test_decisions_come_from_summaries(self):
        self.assertTrue(self.h["decisions"], "the baselines ask for decisions")
        latest = home.latest_by_skill(reports.index(self.srv.ctx))
        for d in self.h["decisions"]:
            self.assertEqual(latest[d["skill"]]["id"], d["id"])

    def test_coming_up_matches_the_script(self):
        r = self.srv.ctx.run_python(["scripts/ops-dates.py", "--horizon", "14", "--json"])
        items = json.loads(r.stdout)["items"]
        self.assertEqual(len(self.h["coming_up"]["items"]), len(items))
        self.assertEqual(sorted(i["title"] for i in self.h["coming_up"]["items"]), sorted(i["title"] for i in items))

    def test_pinned_values_are_the_scripts_facts(self):
        for p in self.h["pinned"]:
            for f in p["facts"]:
                self.assertTrue(f["known"], f"{p['script']} has no fact {f['id']} (fix ui/home.toml)")
                r = self.srv.ctx.run_python([f"scripts/{p['script']}.py", "--fact", f["id"]])
                self.assertEqual(str(f["value"]).strip(), r.stdout.strip().strip('"'), f["id"])
            self.assertIn(p["tier"], ("private", "internal", "shareable"))

    def test_failing_panel_lists_reports_from_the_cache(self):
        from helm_ui import checks
        self.assertEqual(self.h["failing"]["failing"], json.loads(json.dumps(checks.failing(self.srv.ctx), default=str)))
        self.assertTrue(self.h["failing"]["auto_checks"])

    def test_config_health_counts(self):
        self.assertEqual(self.h["config_health"]["errors"], 0)

    def test_inventory_gets_latest_reports_and_last_read(self):
        _, skills = self.srv.client.get_json("/api/skills")
        flow = next(s for s in skills["skills"] if s["name"] == "flow-audit")
        self.assertTrue(flow["reports"])
        _, src = self.srv.client.get_json("/api/sources")
        self.assertTrue(any(r.get("last_read") for r in src["sources"]))


class Settings(unittest.TestCase):
    def test_unknown_script_or_fact_never_breaks_home(self):
        with Running(reports=[]) as r:
            r.ctx.write_state("settings.json", {"home": {"pinned": [
                {"title": "x", "script": "no-such-script", "args": [], "facts": ["a.b"]},
                {"title": "y", "script": "okr-scorecard", "args": [], "facts": ["okr.no-such-fact"]}]}})
            status, h = r.client.get_json("/api/home")
        self.assertEqual(status, 200)
        bad, unknown = h["pinned"]
        self.assertTrue(bad["refused"])
        self.assertFalse(unknown["facts"][0]["known"])

    def test_home_toml_has_no_data_and_valid_pins(self):
        import tomllib
        cfg = tomllib.loads((REPO / "ui" / "home.toml").read_text(encoding="utf-8"))
        for p in cfg["home"]["pinned"]:
            self.assertTrue(re.fullmatch(r"[a-z0-9-]+", p["script"]))
        self.assertEqual(cfg["runs"]["budget_usd"], 3.0)
        self.assertEqual(cfg["runs"]["model"], "opus")

    def test_real_data_runs_nothing_on_load(self):
        text = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
        with Running(reports=[]) as base:
            out = base.out.as_posix()
        text = text.replace('output_dir = ".untracked/"', f"output_dir = '{out}'")
        text += '"zz.real-system" = { kind = "command", run = "git log -1" }\n'  # a real CLI: real data
        with Running(config_text=text) as r:
            self.assertFalse(r.ctx.auto_checks, r.ctx.real_data)
            calls = []
            real = figures._execute
            figures._execute = lambda *a, **k: calls.append(a) or real(*a, **k)
            try:
                status, h = r.client.get_json("/api/home")
            finally:
                figures._execute = real
        self.assertEqual(status, 200)
        self.assertEqual(calls, [], "a script ran on page load with real data")
        self.assertTrue(all(p["not_run"] for p in h["pinned"]))
        self.assertTrue(h["coming_up"]["not_run"])


if __name__ == "__main__":
    unittest.main()
