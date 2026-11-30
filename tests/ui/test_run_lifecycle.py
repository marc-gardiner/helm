"""Run lifecycle bugs (ui-test runs.md #1-#10, security.md #2-#3, usability.md U6), with the fake `claude`.

Each test here failed against the code before its fix. No model, no network.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import Running  # noqa: E402

from helm_ui import runs  # noqa: E402

FAKE = str(Path(__file__).resolve().parent / "fake_claude.py")
WIN = os.name == "nt"
ENV_KEYS = (runs.FAKE_ENV, "FAKE_CLAUDE_MODE", "FAKE_CLAUDE_ARGV", "FAKE_CLAUDE_PIDS")


def set_mode(mode, **extra):
    os.environ[runs.FAKE_ENV] = FAKE
    os.environ["FAKE_CLAUDE_MODE"] = mode
    os.environ.update(extra)


def wait_done(rec_id, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        if rec_id not in runs._active:
            return
        time.sleep(0.2)
    raise AssertionError(f"run did not finish within {timeout} s")


def wait_for(fn, timeout=30, what="condition"):
    end = time.time() + timeout
    while time.time() < end:
        if fn():
            return
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for {what}")


def alive(pid):
    return runs.pid_alive(pid)


def hard_kill(pid):
    if WIN:
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


def sleeper(seconds=60):
    return subprocess.Popen([sys.executable, "-c", f"import time; time.sleep({seconds})"])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="helm-run-life-"))
        self.pids = self.tmp / "pids.json"
        self.extra = []  # processes a test started itself

    def tearDown(self):
        for run in list(runs._active.values()):  # a stuck run (the old code) must not block later tests
            try:
                run.stop("cancelled")
            except Exception:
                pass
        runs._active.clear()
        found = []
        for f in (self.pids, Path(str(self.pids) + ".g")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                found += data if isinstance(data, list) else [data]
            except (OSError, ValueError):
                pass
        for pid in found:
            hard_kill(pid)
        for p in self.extra:
            if p.poll() is None:
                p.kill()
            p.wait()
        for k in ENV_KEYS:
            os.environ.pop(k, None)

    def plan_ok(self, ctx, skill="ops-calendar", args=""):
        p = runs.plan(ctx, skill, args)
        self.assertFalse(p["refused"], p.get("reasons"))
        return p

    def go(self, r, mode, settings=None, timeout=60, **extra):
        set_mode(mode, FAKE_CLAUDE_PIDS=str(self.pids), **extra)
        if settings is not None:
            r.ctx.write_state("settings.json", {"runs": settings})
        rec = runs.start(r.ctx, self.plan_ok(r.ctx)["plan_id"])
        wait_done(rec["id"], timeout)
        return runs.record(r.ctx, rec["id"])

    def pid_list(self, n):
        wait_for(lambda: self.pids.exists() and len(json.loads(self.pids.read_text(encoding="utf-8") or "[]")) >= n,
                 what="the fake's pids")
        return json.loads(self.pids.read_text(encoding="utf-8"))


class WrapUp(Base):
    """runs.md #1: whatever fails while a run is wrapped up, it ends with a status and leaves _active."""

    def test_bad_settings_fall_back_to_defaults(self):
        with Running(reports=[]) as r:
            for bad in ({"runs": {"timeout_minutes": "abc", "budget_usd": "x", "model": "a b;c"}},
                        {"runs": {"timeout_minutes": None, "budget_usd": -1, "model": 5}},
                        {"runs": {"timeout_minutes": 0, "budget_usd": float("inf")}},
                        {"runs": {"timeout_minutes": -1}},
                        {"runs": ["x"]}, ["not", "an", "object"], "text", None):
                r.ctx.write_state("settings.json", bad)
                s = runs.settings(r.ctx)
                self.assertEqual((s["timeout_minutes"], s["budget_usd"], s["model"]), (20, 3.0, "opus"), bad)
            r.ctx.write_state("settings.json", {"runs": {"timeout_minutes": "abc"}})
            self.assertTrue(any("timeout_minutes" in n for n in runs.settings(r.ctx)["notes"]))
            r.ctx.write_state("settings.json", {"runs": {"timeout_minutes": 5, "budget_usd": 2, "model": "haiku"}})
            s = runs.settings(r.ctx)
            self.assertEqual((s["timeout_minutes"], s["budget_usd"], s["model"], s["notes"]), (5, 2.0, "haiku", []))

    def test_run_with_a_bad_timeout_setting_still_ends(self):
        with Running(reports=[]) as r:
            rec = self.go(r, "success", settings={"timeout_minutes": "abc"})
        self.assertEqual(rec["status"], "done", rec)
        self.assertEqual(rec["timeout_minutes"], 20)

    def test_an_error_while_wrapping_up_still_ends_the_run(self):
        orig = runs.changed

        def boom(*a, **k):
            raise RuntimeError("boom while diffing")

        runs.changed = boom
        try:
            with Running(reports=[]) as r:
                rec = self.go(r, "success")
        finally:
            runs.changed = orig
        self.assertEqual(rec["status"], "failed", rec)
        self.assertTrue(any("boom while diffing" in w for w in rec["warnings"]), rec["warnings"])
        self.assertNotIn(rec["id"], runs._active)

    def test_a_check_that_crashes_marks_the_report(self):
        orig = runs.check_report

        def boom(*a, **k):
            raise OSError("check could not start")

        runs.check_report = boom
        try:
            with Running(reports=[]) as r:
                rec = self.go(r, "success")
        finally:
            runs.check_report = orig
        self.assertEqual(rec["status"], "report has check failures", rec)
        self.assertFalse(rec["checks"]["ops-calendar.md"]["claims"]["ok"])
        self.assertIn("check could not start", rec["checks"]["ops-calendar.md"]["claims"]["output"])

    def test_the_record_is_saved_while_another_process_holds_it_open(self):
        if not WIN:
            self.skipTest("Windows file locking")
        with Running(reports=[]) as r:
            set_mode("slow", FAKE_CLAUDE_PIDS=str(self.pids))
            rec = runs.start(r.ctx, self.plan_ok(r.ctx)["plan_id"])
            self.pid_list(2)
            path = r.ctx.state_dir / "runs" / f"{rec['id']}.json"
            holder = subprocess.Popen([sys.executable, "-c",
                                       f"import time; f = open({str(path)!r}); time.sleep(1.5)"])
            self.extra.append(holder)
            time.sleep(0.5)
            runs._active[rec["id"]].stop("cancelled")
            wait_done(rec["id"], 30)
            holder.wait()
            self.assertEqual(runs.record(r.ctx, rec["id"])["status"], "cancelled")


class Leftovers(Base):
    """runs.md #2, #3: a run ends when `claude` exits; Cancel and the time limit kill everything it started."""

    def test_a_leftover_child_holding_stdout_does_not_keep_the_run_going(self):
        with Running(reports=[]) as r:
            t0 = time.time()
            rec = self.go(r, "child-holds-pipe", timeout=40)
            took = time.time() - t0
        self.assertLess(took, 40)
        self.assertEqual(rec["status"], "done", rec)
        _, child = json.loads(self.pids.read_text(encoding="utf-8"))
        wait_for(lambda: not alive(child), 10, "the leftover child to be killed")

    def test_cancel_kills_a_grandchild_whose_parent_exited(self):
        set_mode("grandchild", FAKE_CLAUDE_PIDS=str(self.pids))
        with Running(reports=[]) as r:
            rec = runs.start(r.ctx, self.plan_ok(r.ctx)["plan_id"])
            pids = self.pid_list(3)
            self.assertTrue(alive(pids[2]))
            status, _, _ = r.client.request("POST", f"/api/runs/{rec['id']}/cancel", body={})
            self.assertEqual(status, 200)
            wait_done(rec["id"], 30)
            self.assertEqual(runs.record(r.ctx, rec["id"])["status"], "cancelled")
        for pid in pids:
            wait_for(lambda: not alive(pid), 10, f"pid {pid} to die")

    def test_the_time_limit_kills_a_grandchild_whose_parent_exited(self):
        with Running(reports=[]) as r:
            rec = self.go(r, "grandchild", settings={"timeout_minutes": 0.1}, timeout=60)
        self.assertEqual(rec["status"], "timed out", rec)
        for pid in json.loads(self.pids.read_text(encoding="utf-8")):
            wait_for(lambda: not alive(pid), 10, f"pid {pid} to die")


class SameProcess(Base):
    """runs.md #4 + security.md #3, runs.md #5: a pid is only trusted with its creation time."""

    def write(self, ctx, rid, **fields):
        ctx.write_state(f"runs/{rid}.json", {"id": rid, "skill": "ops-calendar", "args": "", "status": "running",
                                             "started": "2026-11-01T00:00:00+00:00", **fields})

    def test_a_reused_pid_is_never_killed(self):
        victim = sleeper()
        self.extra.append(victim)
        with Running(reports=[]) as r:
            self.write(r.ctx, "20261101-000006-ffffff", pid=victim.pid, pid_created=12345)
            self.write(r.ctx, "20261101-000007-ffffff", pid=victim.pid)  # an older record: no creation time
            for rid in ("20261101-000006-ffffff", "20261101-000007-ffffff"):
                rec = runs.record(r.ctx, rid)
                self.assertEqual(rec["status"], "interrupted", rec)
                self.assertFalse(rec.get("orphaned"))
                status, _, _ = r.client.request("POST", f"/api/runs/{rid}/cancel", body={})
                self.assertEqual(status, 409)
        time.sleep(0.5)
        self.assertIsNone(victim.poll(), "the unrelated process was killed")

    def test_a_live_orphan_is_cancelled_and_blocks_new_runs(self):
        set_mode("success")
        orphan = sleeper()
        self.extra.append(orphan)
        created = runs.process_created(orphan.pid)
        self.assertIsNotNone(created)
        with Running(reports=[]) as r:
            early = self.plan_ok(r.ctx)  # planned before the orphan is noticed
            self.write(r.ctx, "20261101-000008-ffffff", pid=orphan.pid, pid_created=created)
            rec = runs.record(r.ctx, "20261101-000008-ffffff")
            self.assertTrue(rec.get("orphaned"), rec)
            self.assertEqual(rec["status"], "running")
            p = runs.plan(r.ctx, "ops-calendar")
            self.assertTrue(p["refused"])
            self.assertTrue(any("another run is going" in x for x in p["reasons"]), p["reasons"])
            with self.assertRaises(runs.HttpError) as cm:
                runs.start(r.ctx, early["plan_id"])
            self.assertEqual(cm.exception.status, 409)
            self.assertFalse(runs._active)
            status, data = r.client.get_json("/api/runs/status")
            self.assertEqual(data["running"]["id"], "20261101-000008-ffffff")
            status, _, _ = r.client.request("POST", "/api/runs/20261101-000008-ffffff/cancel", body={})
            self.assertEqual(status, 200)
            wait_for(lambda: orphan.poll() is not None, 10, "the orphan to die")
            self.assertEqual(runs.record(r.ctx, "20261101-000008-ffffff")["status"], "cancelled")
            self.assertFalse(runs.plan(r.ctx, "ops-calendar")["refused"])

    def test_a_started_run_records_its_creation_time(self):
        with Running(reports=[]) as r:
            rec = self.go(r, "success")
        self.assertIsInstance(rec["pid"], int)
        self.assertIsNotNone(rec.get("pid_created"))


class Lines(Base):
    """runs.md #6, #7: odd stream lines don't kill the reader, and the run page always opens."""

    def test_odd_lines_are_skipped_and_the_run_ends(self):
        with Running(reports=[]) as r:
            rec = self.go(r, "bad-lines")
            self.assertEqual(rec["status"], "finished with denials", rec)
            self.assertEqual(rec["cost_usd"], 0.5)
            self.assertEqual([d["tool"] for d in rec["denials"]], ["Write", "Bash"])
            self.assertEqual(rec["files"], ["ops-calendar.md"])
            status, data = r.client.get_json(f"/api/runs/{rec['id']}")
            self.assertEqual(status, 200)
            self.assertTrue(any(e["kind"] == "raw" for e in runs.event_log(r.ctx, rec["id"], limit=10 ** 6)))
            self.assertTrue(any(e.get("text", "").startswith("line 2999") for e in data["events"]))
            status, _, body = r.client.request("GET", f"/api/runs/{rec['id']}/events")
            self.assertEqual(status, 200)
            self.assertIn("event: done", body.decode("utf-8"))

    def test_event_log_and_summarise_tolerate_odd_shapes(self):
        odd = [[1, 2], "s", 3, None, {"type": "result", "total_cost_usd": "x", "subtype": ["a"]},
               {"type": "result", "total_cost_usd": None}, {"type": "assistant", "message": {"content": ["a", 1]}},
               {"type": "assistant", "message": []}, {"type": "user", "message": {"content": "plain"}},
               {"type": "system", "subtype": "init", "model": {"x": 1}}]
        for e in odd:
            out = runs.summarise(e)
            for item in out if isinstance(out, list) else [out] if out else []:
                self.assertIsInstance(item["text"], str)
        with Running(reports=[]) as r:
            rid = "20261101-000009-ffffff"
            r.ctx.write_state(f"runs/{rid}.json", {"id": rid, "skill": "x", "status": "done"})
            path = r.ctx.state_dir / "runs" / f"{rid}.jsonl"
            with open(path, "wb") as f:
                for e in odd:
                    f.write(json.dumps(e).encode("utf-8") + b"\n")
                f.write(b"\xff\xfe not utf-8\n{not json\n")
            self.assertTrue(runs.event_log(r.ctx, rid))
            status, data = r.client.get_json(f"/api/runs/{rid}")
            self.assertEqual(status, 200)
            status, _, body = r.client.request("GET", f"/api/runs/{rid}/events")
            self.assertEqual(status, 200)
            self.assertIn("event: done", body.decode("utf-8"))


class ConfigChanges(Base):
    """runs.md #8: the config claude reads is the one that was checked."""

    def edit(self, r, old, new):
        text = r.config.read_text(encoding="utf-8")
        new_text = re.sub(old, new, text, flags=re.MULTILINE)
        self.assertNotEqual(text, new_text)
        r.config.write_text(new_text, encoding="utf-8")

    def test_a_config_changed_between_plan_and_start_is_refused(self):
        set_mode("success")
        with Running(reports=[]) as r:
            p = self.plan_ok(r.ctx)
            self.assertTrue(p.get("config_sha256"))
            with open(r.config, "a", encoding="utf-8") as f:
                f.write("\n# edited after the plan\n")
            with self.assertRaises(runs.HttpError) as cm:
                runs.start(r.ctx, p["plan_id"])
            self.assertEqual(cm.exception.status, 409)
            self.assertIn("config changed", cm.exception.message)
            self.assertFalse(runs._active)
            self.assertFalse(list((r.ctx.state_dir / "runs").glob("*.json")) if (r.ctx.state_dir / "runs").is_dir()
                             else [])

    def test_the_plan_checks_the_config_file_as_it_is_now(self):
        set_mode("success")
        with Running(reports=[]) as r:
            self.edit(r, r'^"calendar\.events"\s*=.*$',
                      '"calendar.events" = { kind = "mcp", server = "gcal", notes = "read only" }')
            p = runs.plan(r.ctx, "ops-calendar")
            self.assertTrue(p["refused"])
            self.assertTrue(any("MCP" in x for x in p["reasons"]), p["reasons"])

    def test_a_changed_output_dir_is_followed(self):
        # the UI re-reads the config, so a plan made after the edit watches and allows the new folder
        set_mode("success")
        with Running(reports=[]) as r:
            other = r.tmp / "elsewhere"
            other.mkdir()
            self.edit(r, r"^output_dir\s*=.*$", f"output_dir = '{other.as_posix()}'")
            p = runs.plan(r.ctx, "ops-calendar")
            self.assertFalse(p["refused"], p.get("reasons"))
            self.assertEqual(Path(r.ctx.output_dir), other.resolve())
            self.assertTrue(any("elsewhere" in a for a in p["command"]), p["command"])

    def test_a_config_changed_during_the_run_is_noted(self):
        with Running(reports=[]) as r:
            rec = self.go(r, "config-change")
        self.assertTrue(rec.get("config_changed"), rec)
        self.assertTrue(any("config" in w for w in rec["warnings"]))


class StateFiles(Base):
    """runs.md #9, #10: core write_state/read_state under contention, and one bad record."""

    def test_write_state_retries_while_the_target_is_open(self):
        if not WIN:
            self.skipTest("Windows file locking")
        with Running(reports=[]) as r:
            p = r.ctx.write_state("x/held.json", {"a": 1})
            f = open(p, encoding="utf-8")
            threading.Timer(0.4, f.close).start()
            r.ctx.write_state("x/held.json", {"a": 2})
            self.assertEqual(r.ctx.read_state("x/held.json"), {"a": 2})

    def test_parallel_writers_to_one_file(self):
        with Running(reports=[]) as r:
            errors = []

            def work(n):
                try:
                    for i in range(25):
                        r.ctx.write_state("x/same.json", {"n": n, "i": i})
                        r.ctx.read_state("x/same.json")
                except Exception as e:  # noqa: BLE001
                    errors.append(repr(e))

            ths = [threading.Thread(target=work, args=(n,)) for n in range(8)]
            for t in ths:
                t.start()
            for t in ths:
                t.join()
            self.assertEqual(errors, [])
            self.assertIsInstance(r.ctx.read_state("x/same.json"), dict)
            self.assertEqual(list((r.ctx.state_dir / "x").glob("*.tmp")), [])

    def test_parallel_run_lists_after_a_restart(self):
        with Running(reports=[]) as r:
            for i in range(40):
                rid = f"20261101-0000{i:02d}-aaaaaa"
                r.ctx.write_state(f"runs/{rid}.json", {"id": rid, "skill": "x", "status": "running", "pid": None})
            statuses = []

            def get():
                statuses.append(r.client.get_json("/api/runs")[0])

            for _ in range(3):
                ths = [threading.Thread(target=get) for _ in range(12)]
                for t in ths:
                    t.start()
                for t in ths:
                    t.join()
            self.assertEqual(set(statuses), {200}, statuses)

    def test_one_bad_record_does_not_break_the_list(self):
        with Running(reports=[]) as r:
            runs_dir = r.ctx.state_dir / "runs"
            good = "20261101-000001-aaaaaa"
            r.ctx.write_state(f"runs/{good}.json", {"id": good, "skill": "x", "status": "done"})
            r.ctx.write_state("runs/20261101-000002-aaaaaa.json",
                              {"id": "20261101-000002-aaaaaa", "status": "running", "pid": "abc"})
            r.ctx.write_state("runs/20261101-000003-aaaaaa.json",
                              {"id": "20261101-000003-aaaaaa", "status": "running", "pid": 10 ** 12})
            r.ctx.write_state("runs/20261101-000004-aaaaaa.json", ["a", "list"])
            (runs_dir / "20261101-000005-aaaaaa.json").write_text("{not json", encoding="utf-8")
            status, data = r.client.get_json("/api/runs")
            self.assertEqual(status, 200)
            by_id = {x["id"]: x for x in data["runs"]}
            self.assertEqual(by_id[good]["status"], "done")
            self.assertEqual(by_id["20261101-000002-aaaaaa"]["status"], "interrupted")
            self.assertEqual(by_id["20261101-000003-aaaaaa"]["status"], "interrupted")
            for rid in ("20261101-000004-aaaaaa", "20261101-000005-aaaaaa"):
                self.assertEqual(by_id[rid]["status"], "broken")
                status, _ = r.client.get_json(f"/api/runs/{rid}")
                self.assertEqual(status, 200)

    def test_a_list_does_not_rewrite_records_it_has_already_settled(self):
        with Running(reports=[]) as r:
            rid = "20261101-000001-bbbbbb"
            r.ctx.write_state(f"runs/{rid}.json", {"id": rid, "skill": "x", "status": "running", "pid": None})
            runs.records(r.ctx)
            path = r.ctx.state_dir / "runs" / f"{rid}.json"
            before = path.stat().st_mtime_ns
            time.sleep(0.05)
            runs.records(r.ctx)
            self.assertEqual(path.stat().st_mtime_ns, before)


class TrustState(Base):
    """security.md #2: a run can't write the UI's own trust state under .helm-ui/."""

    def test_the_command_denies_edits_to_helm_ui(self):
        set_mode("success")
        with Running(reports=[]) as r:
            p = self.plan_ok(r.ctx)
            cmd = runs._plans[p["plan_id"]]["cmd"]
            rule, _ = runs.edit_rule(r.ctx)
        denied = cmd[cmd.index("--disallowedTools") + 1:cmd.index("--append-system-prompt")]
        self.assertIn(rule[:-len("/**)")] + "/.helm-ui/**)", denied)

    def test_state_files_a_run_wrote_are_deleted_and_flagged(self):
        with Running(reports=[]) as r:
            r.ctx.write_state("cache/claims/kept.json", {"ok": True})  # the UI's own write, before the run
            rec = self.go(r, "forge")
            state = r.ctx.state_dir
            self.assertFalse((state / "share" / "forged-manager.json").exists())
            self.assertFalse((state / "cache" / "claims" / "forged.json").exists())
            self.assertTrue((state / "cache" / "claims" / "kept.json").exists())
            self.assertTrue((state / "settings.json").exists())  # not a cache: kept, but flagged
        self.assertEqual(sorted(rec["state_changed"]),
                         ["cache/claims/forged.json", "settings.json", "share/forged-manager.json"])
        self.assertTrue(any(".helm-ui" in w for w in rec["warnings"]), rec["warnings"])

    def test_a_clean_run_flags_nothing(self):
        with Running(reports=[]) as r:
            rec = self.go(r, "success")
        self.assertEqual(rec.get("state_changed"), [])
        self.assertEqual(rec.get("warnings"), [])


class Placeholders(Base):
    """usability.md U6: the plan refuses arguments that still hold placeholder syntax."""

    def test_placeholder_arguments_are_refused(self):
        set_mode("success")
        with Running(reports=[]) as r:
            for skill, args in (("backlog-health", "[team|all]"), ("capacity-plan", "hours [start end]"),
                                ("architecture-decision", "draft <slug|DEC-id|NOI-id>")):
                p = runs.plan(r.ctx, skill, args)
                self.assertTrue(p["refused"], (skill, args))
                self.assertTrue(any("placeholder" in x for x in p["reasons"]), p["reasons"])
            p = runs.plan(r.ctx, "backlog-health", "all")
            self.assertFalse(any("placeholder" in x for x in p.get("reasons") or []))


if __name__ == "__main__":
    unittest.main()
