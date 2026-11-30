"""A fake `claude` for the Phase 2 runner tests (set HELM_UI_CLAUDE to this file). No model, no network.

FAKE_CLAUDE_MODE picks what a run does:
    success        writes ops-calendar.md (a copy of the baseline) into output_dir, exit 0
    denial         the same, and the result lists a denied Write
    no-report      writes nothing, exit 0
    check-failure  writes quality-review-flaky.md with one Figures value changed, so claims-check fails
    budget         the result says the budget ran out, exit 1
    slow           starts a child process, writes both pids to FAKE_CLAUDE_PIDS, then sleeps
    signed-out     `auth status` says loggedIn false (exit 1)
FAKE_CLAUDE_ARGV=<file> records the argv it was given (JSON). output_dir comes from the
config in HELM_CONFIG, as the real skill's would.
"""

import json
import os
import shutil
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
    if MODE == "budget":
        result("error_max_budget_usd", True, 3.07, reason="budget_exhausted", text=None)
        return 1
    if MODE in ("success", "denial"):
        shutil.copy2(REPO / "tests" / "baseline" / "ops-calendar.md", out / "ops-calendar.md")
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
        (out / "quality-review-flaky.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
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
