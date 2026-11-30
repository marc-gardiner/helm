"""Bug-hunt repros: scripts/check-config.py read-only gate (W1) still passes obvious writes (batch 2).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION.md.
Configs are written to a temporary folder; nothing is written inside the repo.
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
SCRIPT = REPO / "scripts" / "check-config.py"
# Output outside the repo: these configs read commands or paths outside mock-data/, which
# makes them "real" for check-config E9 (change A), and E9 is not what they test.
EXAMPLE = (REPO / "helm.config.example.toml").read_text(encoding="utf-8").replace(
    'output_dir = ".untracked/"', 'output_dir = "~/.helm-test-output/"')
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}
ENV.pop("HELM_CONFIG", None)


def strict_check_with_command(run):
    """--strict on the example config with hiring.pipeline as a `command` source."""
    lit = "'''" + run + "'''"  # TOML multi-line literal: no escaping needed
    entry = f'"hiring.pipeline" = {{ kind = "command", run = {lit}, notes = "open reqs as JSON" }}'
    pat = re.compile(r'^"hiring\.pipeline"\s*=.*$', re.MULTILINE)
    cfg, n = pat.subn(lambda _m: entry, EXAMPLE)
    assert n == 1
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "c.toml"
        p.write_text(cfg, encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPT), "--quiet", "--strict", "--config", str(p)],
                           cwd=REPO, capture_output=True, env=ENV)
    return r.returncode, r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")


WRITES = [
    # SQL that changes or destroys data
    'psql "$HIRING_DB" -c "DROP TABLE open_reqs"',
    'psql "$HIRING_DB" -c "INSERT INTO audit_log VALUES (1)"',
    'psql "$HIRING_DB" -c "TRUNCATE open_reqs"',
    # curl with a request body is a POST (or PUT for -T) even with no -X
    "curl -s -d '{\"state\":\"closed\"}' https://tickets.example.com/api/cards/12",
    "curl -s --data @reqs.json https://tickets.example.com/api/cards",
    "curl -s -F file=@reqs.csv https://files.example.com/upload",
    "curl -s -T reqs.csv https://files.example.com/reqs/",
    # gh: a field flag makes `gh api` a POST; comment / secret set write
    "gh api repos/acme/hiring/issues/4 -f state=closed",
    'gh issue comment 12 --body "seen by Helm"',
    "gh secret set HIRING_TOKEN --body x",
]

READ_ONLY = [
    'psql "$HIRING_DB" -c "SELECT * FROM open_reqs"',
    'curl -s https://tickets.example.com/api/cards --write-out "%{http_code}"',
    "gh pr list --state=closed --json number,title",
]


class TestHB020(unittest.TestCase):
    @bughunt
    def test_obvious_write_commands_warn_w1(self):  # HB-020: W1 passes SQL DROP/INSERT/TRUNCATE, curl -d/--data/-F/-T, gh api -f, gh issue comment, gh secret set
        for run in WRITES:
            with self.subTest(run=run):
                code, out = strict_check_with_command(run)
                self.assertIn("WARN  [W1] source 'hiring.pipeline'", out)
                self.assertEqual(code, 1, out)
        for run in READ_ONLY:  # the fix must not start warning on reads
            with self.subTest(read_only=run):
                code, out = strict_check_with_command(run)
                self.assertNotIn("[W1]", out)
                self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
