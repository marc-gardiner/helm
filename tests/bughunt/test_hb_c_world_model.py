"""Bug-hunt repros, lane C batch 1: world-model.py and the shared script_kit.py.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-c.md.
Every temp config, output_dir and snapshot lives in a TemporaryDirectory; nothing is
written in the repo.
"""

import datetime as dt
import importlib.util
import json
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


def config(folder, out_dir, sources=None, today=None):
    text = EXAMPLE.replace('output_dir = ".untracked/"', f"output_dir = '{Path(out_dir).as_posix()}'")
    for key, entry in (sources or {}).items():
        text, n = re.subn(r'^"' + re.escape(key) + r'"\s*=.*$', lambda _m: f'"{key}" = {entry}', text, flags=re.M)
        assert n == 1, key
    if today is not None:
        text, n = re.subn(r"^today = .*$", f"today = {today}", text, flags=re.M)
        assert n == 1
    p = Path(folder) / "c.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout, r.stderr


def import_script(name):
    spec = importlib.util.spec_from_file_location(name + "_hb_c", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestHB305(unittest.TestCase):
    @bughunt
    def test_toml_date_today_is_used(self):  # HB-305: script_kit.today ignores `today = 2001-02-03` and uses the real date
        kit = import_script("script_kit")
        ft = import_script("fact_tool")
        cfg = {"today": dt.date(2001, 2, 3)}  # what tomllib gives for an unquoted TOML date
        self.assertEqual(ft.today(cfg), dt.date(2001, 2, 3))  # the other shared helper gets it right
        self.assertEqual(kit.today(cfg), dt.date(2001, 2, 3))

    @bughunt
    def test_world_model_as_of_follows_a_toml_date(self):  # HB-305: end to end, the snapshot's as_of and file name
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            cfg = config(t, out, today="2001-02-03")
            code, cc_out, _ = run("check-config", "--config", cfg)
            self.assertNotIn("'today'", cc_out, "check-config accepts a TOML date for today")
            code, o, err = run("world-model", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(o)["as_of"], "2001-02-03")


class TestHB306(unittest.TestCase):
    @bughunt
    def test_unreadable_hand_edited_snapshot_is_not_silently_overwritten(self):  # HB-306: answers lost without a word
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            out.mkdir()
            cfg = config(t, out)
            code, _o, err = run("world-model", "--config", cfg, "--write")
            self.assertEqual(code, 0, err)
            snap_path = out / "world-model-2026-09-01.json"
            snap = json.loads(snap_path.read_text(encoding="utf-8"))
            for u in snap["units"]:
                if u["id"] == "repo:payments-api":
                    u["answer"] = {"owner_team": "ledger", "source": "1:1 with both leads", "date": "2026-09-01"}
            # Marc's hand edit, as the skill's `answer` mode tells him to make it, with one stray comma
            edited = json.dumps(snap, indent=2).replace('"date": "2026-09-01"\n', '"date": "2026-09-01",\n', 1)
            with self.assertRaises(json.JSONDecodeError):
                json.loads(edited)
            snap_path.write_text(edited, encoding="utf-8")
            code, o, err = run("world-model", "--config", cfg, "--write")  # "re-run build"
            after = snap_path.read_text(encoding="utf-8")
        self.assertEqual(after, edited, "the hand-edited snapshot (with the recorded answer) was overwritten")
        self.assertIn("world-model-2026-09-01.json", o + err, "the run must say which earlier snapshot it can't read")


class TestHB307(unittest.TestCase):
    @bughunt
    def test_org_none_does_not_leave_a_bad_snapshot(self):  # HB-307: org none -> a snapshot check-snapshot rejects, exit 0
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            out.mkdir()
            cfg = config(t, out, {"org": '{ kind = "none" }'})
            code, o, err = run("world-model", "--config", cfg, "--write")
            bad = []
            for f in sorted(out.glob("world-model-*.json")):
                c2, o2, e2 = run("check-snapshot", f)
                if c2 != 0:
                    bad.append((f.name, (o2 + e2).strip().splitlines()[-1]))
        self.assertEqual(bad, [], "world-model wrote a snapshot that other skills will read as the latest")


if __name__ == "__main__":
    unittest.main()
