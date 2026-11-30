"""Bug-hunt repros, lane B batch 2: ops-dates (ops-calendar E15).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md.
Every test builds its config in a temporary folder; nothing is written inside the repo.
"""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

REPO = Path(__file__).resolve().parents[2]
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)

NONE = '{ kind = "none" }'


def config(folder, sources):
    text = EXAMPLE
    for key, entry in sources.items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        text, n = pat.subn(lambda _m: f'"{key}" = {entry}', text)
        assert n == 1, key
    p = Path(folder) / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(*args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "ops-dates.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


class TestHB215(unittest.TestCase):
    @bughunt
    def test_a_key_with_no_data_leaves_its_figures_out(self):  # HB-215: a none (or docs) key still gives its count as 0, exit 0
        cases = {
            # key with no data -> the figure that depends on it (each is 1 with the fixtures)
            "credentials.expiry": "ops.credentials-in-window.90d",           # planted CRED-02
            "incidents.oncall-rota": "ops.unassigned-oncall-weeks.90d",      # planted week of 2026-09-15
            "people.dates": "ops.anniversaries-in-window.90d",               # planted lee-park, 5 years
            "commitments.todo": "ops.todo-due-in-window.90d",                # 12 open items due
        }
        for entry in (NONE, '{ kind = "docs", path = "mock-data/credentials/expiry.json", notes = "x" }'):
            for key, fact in cases.items():
                if entry != NONE and key != "credentials.expiry":
                    continue
                with self.subTest(key=key, entry=entry), tempfile.TemporaryDirectory() as t:
                    cfg = config(t, {key: entry})
                    code, out, _ = run("--config", cfg)
                    self.assertIn(f"no data for {key}", out)
                    code, out, err = run("--config", cfg, "--fact", fact)
                    # The ops-calendar SKILL: a none key's rows are skipped. A figure the script could
                    # not compute must not be printed as 0 (claims-check would confirm "0 expiring").
                    self.assertEqual(code, 1, f"{fact} printed {out.strip()!r} with {key} = {entry}")

    @bughunt
    def test_shout_out_draft_without_people_dates_is_not_nothing_to_celebrate(self):  # HB-215: --shout-outs says "Nothing to celebrate" with no people.dates
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"people.dates": NONE})
            code, out, err = run("--config", cfg, "--shout-outs")
            self.assertNotIn("Nothing to celebrate", out)
            self.assertIn("no data for people.dates", out + err)


if __name__ == "__main__":
    unittest.main()
