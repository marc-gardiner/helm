"""UI task 1.5: the Figure explorer and fact history (plans/helm-ui.md, "Figure explorer", "Fact history")."""

import json
import os
import tempfile
import subprocess
import sys
import unittest
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import BASELINE, REPO, Running, core, ui_server  # noqa: E402

from helm_ui import figures  # noqa: E402

import report_parts as rp  # noqa: E402  (core put scripts/ on sys.path)

drift = core.load_script("drift-check")
FACT = "flow.commit-done.growth.2026-S16.done"


def figure_scripts():
    """What tests/features/test_u01_script_tiers.py counts as a figure script, found the same way."""
    out = set()
    for path in sorted((REPO / "scripts").glob("*.py")):
        if path.stem == "check-config" or "_" in path.stem:
            continue
        r = subprocess.run([sys.executable, str(path), "--help"], cwd=REPO, capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
        if "--json" in r.stdout:
            out.add(path.stem)
    return out


def run_query(script, args):
    return f"/api/figures/run?script={urllib.parse.quote(script)}&args={urllib.parse.quote(json.dumps(args))}"


class Counting:
    """Wraps ctx.run_python to count the script runs (not the --help scans)."""

    def __init__(self, ctx):
        self.ctx, self.real, self.calls = ctx, ctx.run_python, []

    def __enter__(self):
        def counted(args, timeout=120):
            if "--help" not in args:
                self.calls.append(list(args))
            return self.real(args, timeout)
        self.ctx.run_python = counted
        return self

    def __exit__(self, *exc):
        self.ctx.run_python = self.real


class Explorer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = Running().__enter__()
        cls.c, cls.ctx = cls.srv.client, cls.srv.ctx

    @classmethod
    def tearDownClass(cls):
        cls.srv.__exit__(None, None, None)

    def test_lists_every_figure_script_with_help(self):
        status, data = self.c.get_json("/api/figures")
        self.assertEqual(status, 200)
        names = {s["name"] for s in data["scripts"]}
        self.assertEqual(names, figure_scripts())
        flow = next(s for s in data["scripts"] if s["name"] == "flow-stats")
        self.assertTrue(flow["description"])
        flags = {f: x for x in flow["flags"] for f in x["flags"]}
        self.assertIn("--no-private", flags)
        self.assertTrue(flags["--write-baseline"]["refused"])
        self.assertTrue(flags["--config"]["refused"])
        self.assertIsNone(flags["--no-private"]["refused"])

    def test_allowed_script_runs_with_tier_and_sources(self):
        status, _, body = self.c.request("POST", "/api/figures/run",
                                         body={"script": "flow-stats", "args": [], "refresh": True})
        self.assertEqual(status, 200)
        r = json.loads(body)
        self.assertFalse(r["cached"])
        self.assertFalse(r["refused"])
        self.assertIsNone(r["error"])
        self.assertIn(FACT, r["facts"])
        self.assertEqual(r["json"]["facts"], r["facts"])
        self.assertIn(r["tier"], ("private", "internal", "shareable"))
        self.assertEqual(r["tier"], r["json"]["tier"])
        self.assertTrue(r["sources_read"])
        self.assertEqual(r["sources_read"], r["json"]["sources_read"])
        self.assertTrue(r["ran_at"])
        # The same value the script's --fact prints (and the UI's fact() gets).
        one = figures.fact(self.ctx, "flow-stats", [], FACT)
        self.assertIsNone(one["error"])
        self.assertEqual(one["value"], str(r["facts"][FACT]))

    def test_get_runs_for_test_data(self):
        status, r = self.c.get_json(run_query("flow-stats", ["--no-private"]))
        self.assertEqual(status, 200)
        self.assertFalse(r["not_run"])
        self.assertIn(FACT, r["facts"])
        self.assertNotIn("career.engineers", r["sources_read"])

    def test_refused(self):
        cases = {
            "write-baseline": ("flow-stats", ["--write-baseline"]),
            "shortened write flag": ("flow-stats", ["--write-b"]),
            "save": ("flow-stats", ["--save"]),
            "redirect": ("flow-stats", [">", "out.txt"]),
            "redirect in one arg": ("flow-stats", [">out.txt"]),
            "append redirect": ("flow-stats", ["--no-private", ">>", "out.txt"]),
            "tee": ("flow-stats", ["|", "tee", "out.txt"]),
            "config": ("flow-stats", ["--config", "helm.config.example.toml"]),
            "config=": ("flow-stats", ["--config=x.toml"]),
            "config shortened": ("flow-stats", ["--conf", "x.toml"]),
            "outside scripts/": ("../ui/server", []),
            "path in name": ("scripts/flow-stats", []),
            "dot-dot": ("..", []),
            "absolute path": (str(REPO / "scripts" / "flow-stats.py"), []),
            "with .py": ("flow-stats.py", []),
            "helper module": ("fact_tool", []),
            "check-config": ("check-config", []),
            "a script without --json": ("claims-check", []),
            "unknown script": ("no-such-script", []),
            "args not a list": ("flow-stats", "--no-private"),
            "args not strings": ("flow-stats", [1]),
            "empty name": ("", []),
            "a file outside the repo": ("goal-check", [str(Path(tempfile.gettempdir()).resolve())]),
        }
        with Counting(self.ctx) as count:
            for label, (script, args) in cases.items():
                with self.subTest(label):
                    status, _, body = self.c.request("POST", "/api/figures/run", body={"script": script, "args": args})
                    self.assertEqual(status, 200)
                    r = json.loads(body)
                    self.assertTrue(r["refused"], r)
                    self.assertTrue(r["error"])
                    self.assertEqual(r["facts"], {})
                    g = figures.run(self.ctx, script, args)
                    self.assertTrue(g["refused"])
                    f = figures.fact(self.ctx, script, args, FACT)
                    self.assertTrue(f["refused"])
            self.assertEqual(count.calls, [], "a refused script was run")

    def test_refused_fact_ids(self):
        for bad in ("--write-baseline", "a b", "", "x>y"):
            with self.subTest(bad):
                self.assertTrue(figures.fact(self.ctx, "flow-stats", [], bad)["refused"])

    def test_fact_flag_in_the_args_box_refused(self):
        # usability.md U8: `--fact okr.krs` in the args box ran and said "No facts in the output."
        with Counting(self.ctx) as count:
            for args in (["--fact", "okr.krs"], ["--fact=okr.krs"], ["--facts"], ["--fac", "okr.krs"]):
                with self.subTest(args):
                    status, _, body = self.c.request("POST", "/api/figures/run",
                                                     body={"script": "okr-scorecard", "args": args})
                    self.assertEqual(status, 200)
                    r = json.loads(body)
                    self.assertTrue(r["refused"], r)
                    self.assertIn("fact filter", r["error"])
                    status, g = self.c.get_json(run_query("okr-scorecard", args))
                    self.assertTrue(g["refused"], g)
            self.assertEqual(count.calls, [], "a --fact run was started")
        # the UI's own --fact (fact(), as Home's pins and Checks use it) still works
        one = figures.fact(self.ctx, "okr-scorecard", [], "okr.krs")
        self.assertFalse(one["refused"], one)
        self.assertIsNone(one["error"])

    NEEDS = {"agenda-items": "one of --person, --meeting or --list",
             "goal-check": "the report argument", "principles-gate": "the draft argument"}
    SAYS_WHAT_IT_NEEDS = {"charter-check": "give a charter", "evidence-pack": "give a person id",
                          "code-pain-match": "give --map"}

    def test_scripts_needing_an_argument_do_not_run_bare(self):
        # usability.md U26: these ran with no arguments on opening and showed argparse's raw error
        status, data = self.c.get_json("/api/figures")
        needs = {s["name"]: s["needs"] for s in data["scripts"] if s["needs"]}
        self.assertEqual(needs, self.NEEDS)  # read from each script's usage line
        with Counting(self.ctx) as count:
            for script, what in self.NEEDS.items():
                with self.subTest(script):
                    status, r = self.c.get_json(run_query(script, []))
                    self.assertEqual(status, 200)
                    self.assertTrue(r["not_run"])
                    self.assertEqual(r["needs_args"], f"Needs {what}. Type it above and press Run.")
                    status, _, body = self.c.request("POST", "/api/figures/run", body={"script": script, "args": []})
                    self.assertEqual(json.loads(body)["needs_args"], r["needs_args"])
            self.assertEqual(count.calls, [], "a script that needs an argument ran bare")
        # scripts whose usage line can't say it: their own error, without argparse's usage dump
        for script, said in self.SAYS_WHAT_IT_NEEDS.items():
            with self.subTest(script):
                status, r = self.c.get_json(run_query(script, []))
                self.assertIn(said, r["needs_args"] or "", r)
                self.assertNotIn("usage:", r["needs_args"])
                self.assertTrue(r["needs_args"].endswith("Type it above and press Run."))
        # given an argument, it runs (and a script that needs nothing has no needs_args)
        with Counting(self.ctx) as count:
            r = figures.run(self.ctx, "agenda-items", ["--list"], refresh=True)
            self.assertEqual(len(count.calls), 1)
        self.assertIsNone(r["needs_args"])
        self.assertIsNone(figures.run(self.ctx, "okr-scorecard", [])["needs_args"])

    def test_unc_paths_refused_by_their_text(self):
        # security.md #5: outside_file called Path.exists() on \\host\share, so the server opened SMB
        from unittest import mock
        values = ["\\\\10.254.77.1\\s\\x.md", "//10.254.77.1/s/x.md", "\\\\?\\C:\\x.md", "\\\\.\\pipe\\x",
                  "--report=\\\\10.254.77.1\\s\\x.md", "\\/10.254.77.1/s/x.md"]
        with mock.patch.object(Path, "exists", side_effect=AssertionError("touched the filesystem")):
            for v in values:
                with self.subTest(v):
                    self.assertTrue(figures.outside_file(self.ctx, v))
        for v in values[:2]:
            self.assertTrue(figures.run(self.ctx, "goal-check", [v])["refused"])

    def test_cache_and_refresh(self):
        args = ["--no-private"]
        with Counting(self.ctx) as count:
            first = figures.run(self.ctx, "flow-stats", args, refresh=True)
            self.assertEqual(len(count.calls), 1)
            again = figures.run(self.ctx, "flow-stats", args)
            self.assertEqual(len(count.calls), 1, "a fresh cache re-ran the script")
            self.assertTrue(again["cached"])
            self.assertFalse(again["stale"])
            for k in ("facts", "json", "tier", "sources_read", "ran_at"):
                self.assertEqual(again[k], first[k], k)
            fresh = figures.run(self.ctx, "flow-stats", args, refresh=True)
            self.assertEqual(len(count.calls), 2, "refresh did not re-run")
            self.assertFalse(fresh["cached"])
            # Past the TTL it runs again.
            figures.run(self.ctx, "flow-stats", args, ttl=0)
            self.assertEqual(len(count.calls), 3)
        cache = self.ctx.state_dir / "cache" / "figures"
        self.assertTrue(list(cache.glob("*.json")))
        self.assertFalse(list(self.ctx.state_dir.rglob("*.md")))

    def test_smoke_paths_include_a_fact(self):
        paths = ui_server.smoke_paths(self.ctx)
        self.assertTrue(any(p.startswith("/api/facts/") for p in paths))
        self.assertIn("/api/figures", paths)


class RealData(unittest.TestCase):
    def test_get_does_not_run_and_post_does(self):
        r = Running()
        cfg = r.config.read_text(encoding="utf-8")
        cfg = "\n".join(l for l in cfg.splitlines() if not l.startswith('"checks.leak"'))
        cfg = cfg.replace("[sources]", '[sources]\n"checks.leak" = { kind = "command", run = "gh search code helm" }', 1)
        r.config.write_text(cfg, encoding="utf-8")
        with r:
            self.assertTrue(r.ctx.real_data)
            self.assertFalse(r.ctx.auto_checks)
            with Counting(r.ctx) as count:
                status, got = r.client.get_json(run_query("flow-stats", []))
                self.assertEqual(status, 200)
                self.assertTrue(got["not_run"])
                self.assertEqual(got["facts"], {})
                self.assertEqual(count.calls, [])
                self.assertTrue(figures.fact(r.ctx, "flow-stats", [], FACT, allow_run=False)["not_run"])
                self.assertEqual(count.calls, [])
                # An explicit run is always allowed; after it, GET shows the cache without running.
                status, _, body = r.client.request("POST", "/api/figures/run", body={"script": "flow-stats", "args": []})
                self.assertEqual(status, 200)
                ran = json.loads(body)
                self.assertIn(FACT, ran["facts"])
                self.assertEqual(len(count.calls), 1)
                status, got = r.client.get_json(run_query("flow-stats", []))
                self.assertTrue(got["cached"])
                self.assertEqual(got["facts"], ran["facts"])
                # Even a stale cache is served, not re-run.
                stale = figures.run(r.ctx, "flow-stats", [], allow_run=False, ttl=0)
                self.assertTrue(stale["cached"] and stale["stale"])
                self.assertEqual(len(count.calls), 1)


def report(title, as_of, value, fact="demo.count", tier="internal"):
    head = f"Config: example · As of: {as_of} · Tier: {tier}" if as_of else f"Config: example · Tier: {tier}"
    return (f"# {title}\n\n{head}\nSources: `work.tickets`\n\n## Summary\n\nText.\n\n## Figures\n\n"
            "| Fact id | Figure | Value | Source | Check |\n|---|---|---|---|---|\n"
            f"| `{fact}` | demo count | {value} | `work.tickets` | `python scripts/flow-stats.py --fact {fact}` |\n")


class History(unittest.TestCase):
    def test_baselines_citing_one_fact(self):
        fact = "release.auth-v2-cutover.go-no-go"
        expected = {}
        for f in sorted(BASELINE.glob("*.md")):
            parsed = rp.read_report(f)
            rows = [r for r in parsed["figures"] if r.get("fact_id") == fact]
            if rows:
                expected[f.name] = (parsed["as_of"], rows[0]["value"])
        self.assertGreaterEqual(len(expected), 2)
        with Running() as r:
            status, data = r.client.get_json(f"/api/facts/{urllib.parse.quote(fact)}")
            self.assertEqual(status, 200)
            got = {h["report"]: (h["as_of"], h["value"]) for h in data["history"]}
            self.assertEqual(got, expected)
            self.assertEqual({c["report"] for c in data["citing"]}, set(expected))
            for h in data["history"]:
                self.assertEqual(h["explore"]["script"], "release-readiness")

    def assert_agrees_with_drift_check(self, r, fact):
        """Each history entry lists exactly what drift-check.compare() lists for that report and fact,
        and drift-check.py's exit code agrees with the CONTRADICTION badge."""
        status, data = r.client.get_json(f"/api/facts/{fact}")
        self.assertEqual(status, 200)
        hist = {h["report"]: h for h in data["history"]}
        for rel, h in hist.items():
            with self.subTest(rel):
                contra, changes = drift.compare(r.out / rel, r.out)
                pick = lambda hits: sorted((r.ctx.rel(p), b, before)  # noqa: E731
                                           for f, _now, before, p, b in hits if f == fact)
                self.assertEqual(sorted((o["report"], o["as_of"], o["value"]) for o in h["contradictions"]),
                                 pick(contra))
                self.assertEqual(sorted((o["report"], o["as_of"], o["value"]) for o in h["changes"]), pick(changes))
                self.assertEqual(h["status"], "CONTRADICTION" if pick(contra) else "CHANGED" if pick(changes) else None)
                cli = subprocess.run([sys.executable, str(REPO / "scripts" / "drift-check.py"), str(r.out / rel),
                                      "--dir", str(r.out)], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(cli.returncode == 1, h["status"] == "CONTRADICTION", cli.stdout)
        return data, hist

    def test_contradiction_and_change_agree_with_drift_check(self):
        with Running(reports=[]) as r:
            (r.out / "sub").mkdir()
            files = {
                "a-2026-09-01.md": report("A", "2026-09-01", "5"),
                "b-2026-09-01.md": report("B", "2026-09-01", "7"),       # same as-of as A, different value
                "sub/c-2026-08-01.md": report("C", "2026-08-01", "3"),   # earlier, at any depth
                "d-2026-08-15.md": report("D", "2026-08-15", "3.0"),     # later than C, same number
                "f-2026-08-20.md": report("F", "2026-08-20", "4"),       # later than C and D, moved
                "other.md": report("Other", "2026-09-01", "9", fact="demo.other"),
            }
            for name, text in files.items():
                (r.out / name).write_text(text, encoding="utf-8")
            data, hist = self.assert_agrees_with_drift_check(r, "demo.count")
            self.assertEqual(set(hist), {n for n in files if n != "other.md"})
            self.assertEqual(hist["a-2026-09-01.md"]["value"], "5")
            self.assertEqual(hist["sub/c-2026-08-01.md"]["as_of"], "2026-08-01")
            self.assertEqual(hist["a-2026-09-01.md"]["status"], "CONTRADICTION")
            self.assertEqual(hist["b-2026-09-01.md"]["status"], "CONTRADICTION")
            self.assertEqual(hist["f-2026-08-20.md"]["status"], "CHANGED")
            self.assertEqual(hist["d-2026-08-15.md"]["status"], None)  # 3.0 == 3: numbers compare as numbers
            self.assertEqual(hist["sub/c-2026-08-01.md"]["status"], None)  # nothing earlier than it
            self.assertEqual([h["as_of"] for h in data["history"]],
                             ["2026-09-01", "2026-09-01", "2026-08-20", "2026-08-15", "2026-08-01"])
            # A report with no As of: compare() calls any different value a contradiction.
            (r.out / "e-no-date.md").write_text(report("E", None, "5"), encoding="utf-8")
            _, hist = self.assert_agrees_with_drift_check(r, "demo.count")
            self.assertEqual(hist["e-no-date.md"]["status"], "CONTRADICTION")
            # Nothing under .helm-ui/ counts (the UI never writes .md there; this proves it isn't read).
            r.ctx.state_dir.mkdir(parents=True, exist_ok=True)
            (r.ctx.state_dir / "x.md").write_text(report("X", "2026-09-01", "99"), encoding="utf-8")
            status, again = r.client.get_json("/api/facts/demo.count")
            self.assertNotIn(".helm-ui/x.md", {h["report"] for h in again["history"]})

    def test_a_link_out_of_output_dir_is_not_read(self):
        # security.md #8: a junction in output_dir to an outside folder was read, and its fact gave a 500
        with Running(reports=[]) as r:
            outside = r.tmp / "outside"
            outside.mkdir()
            (outside / "secret2.md").write_text(report("Secret", "2026-09-01", "42", fact="demo.secret"),
                                                encoding="utf-8")
            (r.out / "inside.md").write_text(report("Inside", "2026-09-01", "1", fact="demo.inside"), encoding="utf-8")
            link = r.out / "j"
            if os.name == "nt":
                subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)], capture_output=True)
            else:
                os.symlink(outside, link, target_is_directory=True)
            if not (link / "secret2.md").is_file():
                self.skipTest("could not make a junction or symlink here")
            status, data = r.client.get_json("/api/facts/demo.secret")
            self.assertEqual(status, 200, data)
            self.assertEqual(data["history"], [])
            self.assertEqual(data["citing"], [])
            status, data = r.client.get_json("/api/facts/demo.inside")
            self.assertEqual([h["report"] for h in data["history"]], ["inside.md"])
            link.rmdir() if os.name == "nt" else link.unlink()  # remove the link, not the folder it points at

    def test_unknown_fact_is_empty_not_an_error(self):
        with Running() as r:
            status, data = r.client.get_json("/api/facts/no.such-fact")
            self.assertEqual(status, 200)
            self.assertEqual(data["history"], [])
            self.assertEqual(data["citing"], [])


class Smoke(unittest.TestCase):
    def test_smoke_still_passes(self):
        r = subprocess.run([sys.executable, str(REPO / "ui" / "server.py"), "--smoke"], cwd=REPO,
                           capture_output=True, text=True, encoding="utf-8", timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
        for path in ("GET /api/figures ", "GET /api/figures/run ", "GET /api/facts/"):
            self.assertIn(path, r.stdout)


if __name__ == "__main__":
    unittest.main()
