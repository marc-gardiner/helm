"""Bug-hunt repros, lane B batch 1 (fixer lead): team_data.load and the placeholders the loader gives
for a source it can't read as JSON.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md.
Every test builds its config in a temporary folder; nothing is written inside the repo.
"""

import importlib.util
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


def config(folder, sources):
    text = EXAMPLE
    for key, entry in sources.items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        text, n = pat.subn(lambda _m: f'"{key}" = {entry}', text)
        assert n == 1, key
    p = Path(folder) / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def team_data():
    sys.path.insert(0, str(REPO / "scripts"))
    spec = importlib.util.spec_from_file_location("team_data_hb", REPO / "scripts" / "team_data.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestHB210(unittest.TestCase):
    def test_mcp_source_gives_no_data_not_zero(self):  # HB-210: an mcp source reads as an empty list -> knowledge.hard-bf1 = 0
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, {"knowledge.ownership": '{ kind = "mcp", server = "x", notes = "y" }'})
            r = subprocess.run([sys.executable, str(REPO / "scripts" / "bus-factor.py"), "--config", str(cfg),
                                "--fact", "knowledge.hard-bf1"], cwd=REPO, capture_output=True, env=ENV)
            # With the JSON file the figure is 2; read from an mcp server the script can't compute it,
            # so --fact must exit 1 (as it does for a `docs` source), never print 0.
            self.assertEqual(r.returncode, 1, r.stdout.decode("utf-8", "replace"))
            r = subprocess.run([sys.executable, str(REPO / "scripts" / "bus-factor.py"), "--config", str(cfg)],
                               cwd=REPO, capture_output=True, env=ENV)
            self.assertIn("no data for knowledge.ownership", r.stdout.decode("utf-8", "replace"))

    def test_non_json_command_output_is_not_data(self):  # HB-210: a command's non-JSON stdout placeholder is read as data
        td = team_data()
        stand_ins = [
            {"stdout": "id,squad\n", "fields": {}, "drop_fields": [], "note": "not JSON"},
            {"mcp": "x", "notes": "y", "fields": {}, "drop_fields": [], "note": "read operations only"},
        ]
        for data in stand_ins:
            td.ls.load = lambda key, cfg, _d=data: _d
            self.assertIsNone(td.load("knowledge.ownership", {}), data)


if __name__ == "__main__":
    unittest.main()
