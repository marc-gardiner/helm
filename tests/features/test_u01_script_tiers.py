"""U0.1 (plans/helm-ui.md task 0.1): every figure script's --json states `tier` and `sources_read`.

A figure script is any script in scripts/ whose --help offers --json (check-config.py,
which checks a config and reads no source data, is the one exception). Its --json must
carry `sources_read` (the keys the run actually read, every one a key in
docs/SOURCES.md) and `tier`: the strictest Tier of those keys (CLAUDE.md rule 7), or
null when nothing was read. A new script is picked up with no change here; one that
needs arguments gets them in ARGS, and a missing entry fails with that advice.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helm_test_support import ENV, REPO, clean_config, load_script, run_script, write_config  # noqa: E402

cc = load_script("check-config")
sys.path.insert(0, str(REPO / "scripts"))
import read_log  # noqa: E402

BASELINE = REPO / "tests" / "baseline"
NOT_FIGURE = {"check-config"}  # validates a config and the skills; reads no source data
ARGS = {  # scripts that need arguments to run at all
    "agenda-items": ["--person", "priya-raman"],
    "charter-check": [BASELINE / "project-charter-unified-checkout.md", "--initiative", "unified-checkout"],
    "code-pain-match": ["--map", "payments-api/src/webhooks/=TICK-PAY-01,web-checkout/src/decline/=TICK-CHK-01"],
    "evidence-pack": ["priya-raman", "--since", "2026-03-01"],
    "goal-check": [BASELINE / "growth-plan-goal.md"],
    "principles-gate": [BASELINE / "architecture-decision-draft.md"],
}


def figure_scripts():
    out = []
    for path in sorted((REPO / "scripts").glob("*.py")):
        name = path.stem
        if name in NOT_FIGURE or "_" in name:  # snake_case files are imported helpers, not commands
            continue
        r = subprocess.run([sys.executable, str(path), "--help"], cwd=REPO, capture_output=True, text=True,
                           encoding="utf-8", env=ENV, timeout=120)
        if "--json" in r.stdout:
            out.append(name)
    return out


class FigureScriptTiers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scripts = figure_scripts()
        cls.keys = set(cc.load_source_keys())
        cls.config = clean_config()

    def test_found_the_figure_scripts(self):
        # Not a fixed count: just proof the discovery works and sees the three that already had a tier.
        for name in ("ops-dates", "security-findings", "leads-note-inputs", "flow-stats"):
            self.assertIn(name, self.scripts)

    def test_every_json_states_tier_and_sources_read(self):
        for name in self.scripts:
            with self.subTest(script=name):
                code, out, err = run_script(name, *ARGS.get(name, []), "--json", "--config", self.config)
                self.assertNotEqual(code, 2, f"{name} needs arguments: add them to ARGS in this test ({err[-300:]})")
                try:
                    data = json.loads(out)
                except json.JSONDecodeError:
                    self.fail(f"{name} --json printed no JSON (exit {code}): {err[-300:]}")
                self.assertIn("tier", data, f"{name} --json has no `tier`")
                self.assertIn("sources_read", data, f"{name} --json has no `sources_read`")
                read = data["sources_read"]
                self.assertIsInstance(read, list)
                self.assertFalse(set(read) - self.keys, f"{name}: sources_read names keys not in docs/SOURCES.md")
                if read:
                    self.assertIn(data["tier"], read_log.TIERS)
                else:
                    self.assertIsNone(data["tier"])
                self.assertEqual(data["tier"], read_log.tier_of(read),
                                 f"{name}: tier is not the strictest tier of the keys it read")

    def test_a_key_with_no_data_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = write_config(tmp, {"tools.ai-adoption": '{ kind = "none" }'})
            code, out, _ = run_script("ai-adoption", "--json", "--config", cfg)
        data = json.loads(out)
        self.assertEqual(data["sources_read"], [])
        self.assertIsNone(data["tier"])

    def test_tier_follows_what_the_run_read(self):
        # The same script, two runs: with private keys the output is private; without them it isn't.
        _, out, _ = run_script("ops-dates", "--json", "--config", self.config)
        self.assertEqual(json.loads(out)["tier"], "private")
        _, out, _ = run_script("ops-dates", "--json", "--max-tier", "internal", "--config", self.config)
        data = json.loads(out)
        self.assertEqual(data["tier"], "internal")
        self.assertNotIn("people.dates", data["sources_read"])

    def test_stamp_keeps_a_scripts_own_values(self):
        read_log.reset()
        read_log.note("people.dates")
        self.assertEqual(read_log.stamp({"tier": "private", "sources_read": ["x"]}),
                         {"tier": "private", "sources_read": ["x"]})
        self.assertEqual(read_log.stamp({})["tier"], "private")
        read_log.reset()

    def test_unknown_tier_counts_as_private(self):
        self.assertEqual(read_log.tier_of(["no.such-key"]), "private")


if __name__ == "__main__":
    unittest.main()
