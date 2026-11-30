"""UI tasks 2.1-2.4: the Phase 2 runner, with a fake `claude` (tests/ui/fake_claude.py). No model, no network."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import REPO, Running  # noqa: E402

from helm_ui import runs  # noqa: E402

FAKE = str(Path(__file__).resolve().parent / "fake_claude.py")


def set_mode(mode, **extra):
    os.environ[runs.FAKE_ENV] = FAKE
    os.environ["FAKE_CLAUDE_MODE"] = mode
    for k, v in extra.items():
        os.environ[k] = v


def wait_done(rec_id, timeout=300):
    end = time.time() + timeout
    while time.time() < end:
        if rec_id not in runs._active:
            return
        time.sleep(0.2)
    raise AssertionError("run did not finish")


class Runner(unittest.TestCase):
    def tearDown(self):
        for k in (runs.FAKE_ENV, "FAKE_CLAUDE_MODE", "FAKE_CLAUDE_ARGV", "FAKE_CLAUDE_PIDS"):
            os.environ.pop(k, None)

    def go(self, mode, skill="ops-calendar", args="", settings=None, **extra):
        set_mode(mode, **extra)
        with Running(reports=[]) as r:
            if settings:
                r.ctx.write_state("settings.json", {"runs": settings})
            p = runs.plan(r.ctx, skill, args)
            self.assertFalse(p["refused"], p.get("reasons"))
            rec = runs.start(r.ctx, p["plan_id"])
            wait_done(rec["id"])
            final = runs.record(r.ctx, rec["id"])
            log = (r.ctx.state_dir / "runs" / f"{rec['id']}.jsonl")
            return final, log.read_text(encoding="utf-8") if log.exists() else "", r

    def test_success(self):
        rec, log, _ = self.go("success")
        self.assertEqual(rec["status"], "done", rec)
        self.assertEqual(rec["files"], ["ops-calendar.md"])
        self.assertTrue(rec["checks"]["ops-calendar.md"]["claims"]["ok"], rec["checks"])
        self.assertTrue(rec["checks"]["ops-calendar.md"]["drift"]["ok"])
        self.assertEqual(rec["cost_usd"], 0.42)
        self.assertIn('"type": "result"', log)
        self.assertTrue(rec["resume"].startswith("claude --resume "))

    def test_denial(self):
        rec, _, _ = self.go("denial")
        self.assertEqual(rec["status"], "finished with denials")
        self.assertEqual(rec["denials"][0]["tool"], "Write")

    def test_no_report(self):
        rec, _, _ = self.go("no-report")
        self.assertEqual(rec["status"], "no report")
        self.assertEqual(rec["last_text"], "done")

    def test_check_failure(self):
        rec, _, _ = self.go("check-failure")
        self.assertEqual(rec["status"], "report has check failures")
        self.assertFalse(rec["checks"]["quality-review-flaky.md"]["claims"]["ok"])

    def test_budget(self):
        rec, _, _ = self.go("budget")
        self.assertEqual(rec["status"], "budget reached")
        self.assertEqual(rec["cost_usd"], 3.07)

    def test_share_run_is_share_checked(self):
        rec, _, _ = self.go("success", args="--share leads")
        self.assertIn("share", rec["checks"]["ops-calendar.md"])
        self.assertEqual(rec["checks"]["ops-calendar.md"]["share"]["audience"], "leads")

    def test_timeout_kills_the_process_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            pids = Path(tmp) / "pids.json"
            rec, _, _ = self.go("slow", settings={"timeout_minutes": 0.05}, FAKE_CLAUDE_PIDS=str(pids))
            self.assertEqual(rec["status"], "timed out")
            for pid in json.loads(pids.read_text(encoding="utf-8")):
                self.assertFalse(runs.pid_alive(pid), f"pid {pid} still alive")

    def test_cancel_kills_the_process_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            pids = Path(tmp) / "pids.json"
            set_mode("slow", FAKE_CLAUDE_PIDS=str(pids))
            with Running(reports=[]) as r:
                p = runs.plan(r.ctx, "ops-calendar")
                rec = runs.start(r.ctx, p["plan_id"])
                end = time.time() + 60
                while not pids.exists() and time.time() < end:
                    time.sleep(0.2)
                status, _, _ = r.client.request("POST", f"/api/runs/{rec['id']}/cancel", body={})
                self.assertEqual(status, 200)
                wait_done(rec["id"])
                self.assertEqual(runs.record(r.ctx, rec["id"])["status"], "cancelled")
                for pid in json.loads(pids.read_text(encoding="utf-8")):
                    self.assertFalse(runs.pid_alive(pid), f"pid {pid} still alive")

    def test_one_run_at_a_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            set_mode("slow", FAKE_CLAUDE_PIDS=str(Path(tmp) / "p.json"))
            with Running(reports=[]) as r:
                rec = runs.start(r.ctx, runs.plan(r.ctx, "ops-calendar")["plan_id"])
                second = runs.plan(r.ctx, "ops-calendar")
                self.assertTrue(second["refused"])
                self.assertTrue(any("one run at a time" in x for x in second["reasons"]))
                runs._active[rec["id"]].stop("cancelled")
                wait_done(rec["id"])

    def test_restart_marks_running_record_interrupted(self):
        with Running(reports=[]) as r:
            dead = subprocess.Popen([sys.executable, "-c", "pass"])
            dead.wait()
            r.ctx.write_state("runs/20260101-000000-abcdef.json",
                              {"id": "20260101-000000-abcdef", "status": "running", "pid": dead.pid, "skill": "x"})
            self.assertEqual(runs.record(r.ctx, "20260101-000000-abcdef")["status"], "interrupted")


class Planning(unittest.TestCase):
    def tearDown(self):
        for k in (runs.FAKE_ENV, "FAKE_CLAUDE_MODE", "FAKE_CLAUDE_ARGV"):
            os.environ.pop(k, None)

    def test_command_shape(self):
        set_mode("success")
        with Running(reports=[]) as r:
            p = runs.plan(r.ctx, "flow-audit", "all")
            self.assertFalse(p["refused"], p.get("reasons"))
            cmd = runs._plans[p["plan_id"]]["cmd"]
        self.assertEqual(cmd[cmd.index("-p") + 1], "/flow-audit all")
        for flag, value in (("--output-format", "stream-json"), ("--permission-mode", "dontAsk"),
                            ("--permission-prompts", "none"), ("--setting-sources", "project"),
                            ("--max-budget-usd", "3"), ("--model", "opus")):
            self.assertEqual(cmd[cmd.index(flag) + 1], value, flag)
        for flag in ("--verbose", "--strict-mcp-config", "--session-id"):
            self.assertIn(flag, cmd)
        allowed = cmd[cmd.index("--allowedTools") + 1:cmd.index("--disallowedTools")]
        # One Bash rule per script, never the wildcard: Bash(python scripts/*) let
        # `python scripts/../x.py` run in a real Claude Code 2.1.332 run (ROADMAP item 2, 2026-11-30).
        self.assertNotIn("Bash(python scripts/*)", allowed)
        bash = [a for a in allowed if a.startswith("Bash(")]
        names = sorted(p.name for p in (REPO / "scripts").glob("*.py"))
        self.assertEqual(bash, [f"Bash(python scripts/{n} *)" for n in names])
        self.assertTrue(all("*" not in a[:-3] for a in bash), "the only wildcard is the trailing ' *'")
        rule = [a for a in allowed if a.startswith("Edit(")]
        self.assertEqual(len(rule), 1)
        self.assertTrue(rule[0].startswith("Edit(//") and rule[0].endswith("/out/**)"), rule)
        self.assertIn("--add-dir", cmd)  # the temp output_dir is outside the repo
        self.assertEqual(cmd[cmd.index("--disallowedTools") + 1:cmd.index("--disallowedTools") + 4],
                         ["WebFetch", "WebSearch", "PowerShell"])
        rules = cmd[cmd.index("--append-system-prompt") + 1]
        self.assertEqual(rules, runs.RUN_RULES)
        self.assertNotIn(str(REPO), rules)  # fixed text: no path, no data
        self.assertNotIn("--bare", cmd)

    def test_script_rules_come_from_the_folder(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("b-two.py", "a_one.py", "x) Bash(y.py", "with space.py", "notes.txt"):
                (Path(d) / name).write_text("", encoding="utf-8")
            (Path(d) / "sub.py").mkdir()
            self.assertEqual(runs.script_rules(d),
                             ["Bash(python scripts/a_one.py *)", "Bash(python scripts/b-two.py *)"])

    def test_edit_rule_inside_repo(self):
        set_mode("success")
        with Running(config_text=(REPO / "helm.config.example.toml").read_text(encoding="utf-8")) as r:
            self.assertEqual(runs.edit_rule(r.ctx), ("Edit(/.untracked/**)", False))

    def test_prompt_is_only_skill_and_args(self):
        set_mode("success")
        with Running(reports=[]) as r:
            p = runs.plan(r.ctx, "ops-calendar", "--horizon 14")
            cmd = runs._plans[p["plan_id"]]["cmd"]
        self.assertEqual(cmd[cmd.index("-p") + 1], "/ops-calendar --horizon 14")

    def test_refuses_mcp_sources(self):
        set_mode("success")
        text = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
        with Running() as base:
            out = base.out.as_posix()
        text = text.replace('output_dir = ".untracked/"', f"output_dir = '{out}'")
        import re
        text = re.sub(r'^"okrs"\s*=.*$', '"okrs" = { kind = "mcp", server = "sheets", notes = "read only" }',
                      text, flags=re.MULTILINE)
        with Running(config_text=text) as r:
            p = runs.plan(r.ctx, "okr-review", "review")
        self.assertTrue(p["refused"])
        self.assertTrue(any("MCP" in x for x in p["reasons"]), p["reasons"])

    def test_refuses_w1_on_a_source_the_skill_reads(self):
        set_mode("success")
        text = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
        with Running() as base:
            out = base.out.as_posix()
        text = text.replace('output_dir = ".untracked/"', f"output_dir = '{out}'")
        import re
        text = re.sub(r'^"hiring\.pipeline"\s*=.*$',
                      '"hiring.pipeline" = { kind = "command", run = "ats export --reqs open --confirm" }',
                      text, flags=re.MULTILINE)
        with Running(config_text=text) as r:
            p = runs.plan(r.ctx, "hiring-kit", "pipeline")
            other = runs.plan(r.ctx, "ops-calendar")
        self.assertTrue(p["refused"])
        self.assertTrue(any("W1" in x and "hiring.pipeline" in x for x in p["reasons"]), p["reasons"])
        self.assertFalse(any("W1" in x for x in other.get("reasons") or []), "W1 on a key ops-calendar doesn't read")

    def test_refuses_when_signed_out(self):
        set_mode("signed-out")
        with Running(reports=[]) as r:
            p = runs.plan(r.ctx, "ops-calendar")
        self.assertTrue(p["refused"])
        self.assertTrue(any("not signed in" in x for x in p["reasons"]))

    def test_refuses_without_claude(self):
        os.environ.pop(runs.FAKE_ENV, None)
        old = os.environ.get("PATH", "")
        os.environ["PATH"] = ""
        try:
            with Running(reports=[]) as r:
                p = runs.plan(r.ctx, "ops-calendar")
        finally:
            os.environ["PATH"] = old
        self.assertTrue(p["refused"])

    def test_bad_input(self):
        set_mode("success")
        with Running(reports=[]) as r:
            for skill, args in (("../x", ""), ("no-such-skill", ""), ("ops-calendar", "a\nb")):
                with self.assertRaises(runs.HttpError):
                    runs.plan(r.ctx, skill, args)
            with self.assertRaises(runs.HttpError):
                runs.plan(r.ctx, "ops-calendar", "", model="opus; rm -rf /")
            with self.assertRaises(runs.HttpError):
                runs.start(r.ctx, "nope")

    def test_end_to_end_over_http(self):
        set_mode("success")
        with Running(reports=[]) as r:
            status, _, body = r.client.request("POST", "/api/runs/plan", body={"skill": "ops-calendar", "args": ""})
            self.assertEqual(status, 200)
            p = json.loads(body)
            self.assertEqual(p["model"], "opus")
            self.assertEqual(p["budget_usd"], 3.0)
            status, _, body = r.client.request("POST", "/api/runs", body={"plan_id": p["plan_id"]})
            self.assertEqual(status, 200)
            rid = json.loads(body)["id"]
            status, headers, body = r.client.request("GET", f"/api/runs/{rid}/events")
            self.assertEqual(status, 200)
            self.assertTrue(headers["Content-Type"].startswith("text/event-stream"))
            text = body.decode("utf-8")
            self.assertIn("event: done", text)
            self.assertIn('"status": "done"', text)
            status, data = r.client.get_json("/api/runs")
            self.assertEqual(data["runs"][0]["id"], rid)
            status, data = r.client.get_json(f"/api/runs/{rid}")
            self.assertEqual(data["record"]["files"], ["ops-calendar.md"])
            self.assertTrue(any(e["kind"] == "tool" for e in data["events"]))


if __name__ == "__main__":
    unittest.main()
