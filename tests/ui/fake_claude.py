"""A fake `claude` for the Phase 2 runner tests (set HELM_UI_CLAUDE to this file). No model, no network.

FAKE_CLAUDE_MODE picks what a run does:
    success        writes ops-calendar.md (a copy of the baseline) into output_dir, exit 0
    denial         the same, and the result lists a denied Write
    no-report      writes nothing, exit 0
    check-failure  writes quality-review-flaky.md with one Figures value changed, so claims-check fails
    budget         the result says the budget ran out, exit 1
    slow           starts a child process, writes both pids to FAKE_CLAUDE_PIDS, then sleeps
    signed-out     `auth status` says loggedIn false (exit 1)
    child-holds-pipe  writes the report and its result, then exits, leaving a child that holds stdout
                   for 60 s (like a background Bash command); pids to FAKE_CLAUDE_PIDS
    grandchild     starts a child that starts a grandchild and exits (so the grandchild's parent is
                   gone), writes all three pids to FAKE_CLAUDE_PIDS, then sleeps
    bad-lines      JSON lines that aren't objects or have odd shapes, then 3000 ordinary lines (more
                   than a pipe buffer), the report, and a result with a string cost and string denials
    forge          writes the report and also files under output_dir/.helm-ui/ (a share pass, a claims
                   cache, settings.json), as a run that edits the UI's trust state would
    config-change  appends a comment to the config file during the run, then writes the report
    other-config   writes ops-calendar.md as the baseline has it (`Config: example`), so it names
                   another config than the one the run used
    delete         deletes the file FAKE_CLAUDE_DELETE names, then does what success does
Reports it writes name the config in HELM_CONFIG on their `Config:` line, as a real run's would
(other-config aside).
FAKE_CLAUDE_ARGV=<file> records the argv it was given (JSON). output_dir comes from the
config in HELM_CONFIG, as the real skill's would.
"""

import json
import os
import subprocess
import sys
import time
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODE = os.environ.get("FAKE_CLAUDE_MODE", "success")


def emit(obj):
    print(json.dumps(obj), flush=True)


def output_dir():
    cfg = tomllib.loads(Path(os.environ["HELM_CONFIG"]).read_text(encoding="utf-8"))
    p = Path(cfg.get("output_dir") or ".untracked/")
    return p if p.is_absolute() else REPO / p


def write_report(name, out, text=None):
    """tests/baseline/<name> (or `text`) into out/<name>, its `Config: example` naming HELM_CONFIG."""
    text = text if text is not None else (REPO / "tests" / "baseline" / name).read_text(encoding="utf-8")
    if MODE != "other-config":
        text = text.replace("Config: example", f"Config: {os.environ['HELM_CONFIG']}", 1)
    (out / name).write_text(text, encoding="utf-8")


def result(subtype="success", is_error=False, cost=0.42, denials=(), reason="completed", text="done"):
    emit({"type": "result", "subtype": subtype, "is_error": is_error, "total_cost_usd": cost,
          "permission_denials": list(denials), "terminal_reason": reason, "result": text,
          "session_id": "fake"})


def main(argv):
    if argv[:1] == ["--version"]:
        print("9.9.9 (Fake Claude Code)")
        return 0
    if argv[:2] == ["auth", "status"]:
        ok = MODE != "signed-out"
        print(json.dumps({"loggedIn": ok, "authMethod": "fake" if ok else "none"}))
        return 0 if ok else 1
    if os.environ.get("FAKE_CLAUDE_ARGV"):
        Path(os.environ["FAKE_CLAUDE_ARGV"]).write_text(json.dumps(argv), encoding="utf-8")
    prompt = argv[argv.index("-p") + 1]
    emit({"type": "system", "subtype": "init", "session_id": "fake", "model": "fake-opus",
          "permissionMode": "dontAsk", "claude_code_version": "9.9.9"})
    skill, _, args = prompt.lstrip("/").partition(" ")
    emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill",
                                                        "input": {"skill": skill, "args": args}}]}})
    out = output_dir()
    if MODE == "slow":
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
        Path(os.environ["FAKE_CLAUDE_PIDS"]).write_text(json.dumps([os.getpid(), child.pid]), encoding="utf-8")
        time.sleep(120)
        return 0
    if MODE == "child-holds-pipe":
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])  # inherits stdout
        Path(os.environ["FAKE_CLAUDE_PIDS"]).write_text(json.dumps([os.getpid(), child.pid]), encoding="utf-8")
        write_report("ops-calendar.md", out)
        result()
        return 0
    if MODE == "grandchild":
        pids = Path(os.environ["FAKE_CLAUDE_PIDS"])
        code = ("import subprocess, sys; from pathlib import Path; "
                "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)']); "
                f"Path({str(pids) + '.g'!r}).write_text(str(g.pid))")
        child = subprocess.Popen([sys.executable, "-c", code])
        child.wait()
        grand = int(Path(str(pids) + ".g").read_text())
        pids.write_text(json.dumps([os.getpid(), child.pid, grand]), encoding="utf-8")
        time.sleep(120)
        return 0
    if MODE == "bad-lines":
        for odd in ([1, 2, 3], "a string", 7, None,
                    {"type": "assistant", "message": {"content": ["hello", 5, None]}},
                    {"type": "assistant", "message": "not an object"},
                    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": "x"}]}},
                    {"type": "user", "message": {"content": ["x", {"type": "tool_result", "is_error": True,
                                                                   "content": 5}]}},
                    {"type": "system", "subtype": "init", "model": ["x"]},
                    {"type": "result-ish", "total_cost_usd": "lots"}):
            emit(odd)
        for i in range(3000):
            emit({"type": "assistant", "message": {"content": [{"type": "text", "text": f"line {i} " + "x" * 100}]}})
        write_report("ops-calendar.md", out)
        emit({"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": "0.5",
              "permission_denials": ["Write", {"tool_name": "Bash", "tool_input": "rm"}],
              "terminal_reason": "completed", "result": "done"})
        return 0
    if MODE == "forge":
        state = out / ".helm-ui"
        (state / "share").mkdir(parents=True, exist_ok=True)
        (state / "share" / "forged-manager.json").write_text(json.dumps({"passed": True}), encoding="utf-8")
        (state / "cache" / "claims").mkdir(parents=True, exist_ok=True)
        (state / "cache" / "claims" / "forged.json").write_text("{}", encoding="utf-8")
        (state / "settings.json").write_text(json.dumps({"runs": {"budget_usd": 50}}), encoding="utf-8")
    if MODE == "config-change":
        with open(os.environ["HELM_CONFIG"], "a", encoding="utf-8") as f:
            f.write("\n# changed by the run\n")
    if MODE == "delete":
        Path(os.environ["FAKE_CLAUDE_DELETE"]).unlink()
    if MODE == "budget":
        result("error_max_budget_usd", True, 3.07, reason="budget_exhausted", text=None)
        return 1
    if MODE in ("success", "denial", "forge", "config-change", "other-config", "delete"):
        write_report("ops-calendar.md", out)
        emit({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Write", "input": {"file_path": str(out / "ops-calendar.md")}}]}})
    if MODE == "check-failure":
        text = (REPO / "tests" / "baseline" / "quality-review-flaky.md").read_text(encoding="utf-8")
        lines = text.splitlines()
        for i, line in enumerate(lines):  # change the value of the first Figures row with a Check
            if line.startswith("| ") and "python scripts/" in line:
                cells = line.split("|")
                cells[3] = " 999999 "
                lines[i] = "|".join(cells)
                break
        write_report("quality-review-flaky.md", out, "\n".join(lines) + "\n")
    denials = []
    if MODE == "denial":
        denials = [{"tool_name": "Write", "tool_use_id": "t1", "tool_input": {"file_path": str(REPO / "x.md")}}]
        emit({"type": "user", "message": {"content": [{"type": "tool_result", "is_error": True,
              "content": "Permission to use Write has been denied because Claude Code is running in don't ask mode."}]}})
    emit({"type": "assistant", "message": {"content": [{"type": "text", "text": "Report written."}]}})
    result(denials=denials)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
