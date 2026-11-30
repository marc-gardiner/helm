"""Bug-hunt repros, lane B batch 2: timeline-check (retro E1 timeline mode).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md.
Every test writes its report and chat export in a temporary folder; nothing is written inside the repo.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)

CHAT = "[09:15] ops: crash rate up on 4.2.0\n[09:40] lead: halting the rollout\n"


def report(folder, cite):
    p = Path(folder) / "retro.md"
    p.write_text("# Retro\n\n## Timeline\n\n| Time | Event | Source |\n|---|---|---|\n"
                 f"| 09:15 | Crash rate up | `{cite}:1` |\n", encoding="utf-8")
    return p


def run(*args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "timeline-check.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")


class TestHB220(unittest.TestCase):
    @bughunt
    def test_a_source_it_cannot_read_gives_a_message_not_a_traceback(self):  # HB-220: a UTF-16 or missing --source file crashes timeline-check
        with tempfile.TemporaryDirectory() as t:
            ok = Path(t) / "chat.txt"
            ok.write_text(CHAT, encoding="utf-8")
            code, out = run(report(t, "chat.txt"), "--source", ok)
            self.assertEqual(code, 0, out)  # the same export as UTF-8 passes
            cases = {"utf16.txt": lambda p: p.write_text(CHAT, encoding="utf-16"),  # a Teams / Windows export
                     "gone.txt": lambda p: None}                                     # a mistyped --source path
            for name, make in cases.items():
                with self.subTest(source=name):
                    src = Path(t) / name
                    make(src)
                    code, out = run(report(t, name), "--source", src)
                    self.assertEqual(code, 1, out)
                    self.assertNotIn("Traceback", out)
                    self.assertIn(name, out)


if __name__ == "__main__":
    unittest.main()
