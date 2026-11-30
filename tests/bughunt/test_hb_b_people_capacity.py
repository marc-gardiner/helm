"""Bug-hunt repros, lane B batch 3: capacity-hours, bus-factor, paydown-check and goal-check.

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-b.md (Batch 3).
Every test builds its config and fixtures in a temporary folder; nothing is written inside the repo.
"""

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


def fixture(rel):
    return json.loads((REPO / "mock-data" / rel).read_text(encoding="utf-8-sig"))


def config(folder, files=None, sources=None):
    """The example config with output_dir set to an empty temp folder; each key in `files`
    pointed at a temp file holding that object (JSON) or bytes, each key in `sources` set as given."""
    text = EXAMPLE
    entries = dict(sources or {})
    for key, obj in (files or {}).items():
        p = Path(folder) / (key.replace(".", "_") + (".md" if isinstance(obj, bytes) else ".json"))
        if isinstance(obj, bytes):
            p.write_bytes(obj)
        else:
            p.write_text(json.dumps(obj), encoding="utf-8")
        entries[key] = "{ kind = \"file\", path = '" + p.as_posix() + "' }"
    for key, entry in entries.items():
        pat = re.compile(r'^"' + re.escape(key) + r'"\s*=.*$', re.MULTILINE)
        text, n = pat.subn(lambda _m: f'"{key}" = {entry}', text)
        assert n == 1, key
    out = Path(folder) / "out"
    out.mkdir(exist_ok=True)
    text = text.replace('output_dir = ".untracked/"', f"output_dir = '{out.as_posix()}'")
    p = Path(folder) / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
    return r.returncode, r.stdout, r.stderr


class TestHB221(unittest.TestCase):
    @bughunt
    def test_duty_move_that_names_nothing_is_refused(self):  # HB-221: --move duty:PKG-99=mobile is silently ignored
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t)
            code, out, err = run("capacity-hours", "--config", cfg, "--move", "duty:PKG-99=mobile")
            # No package, dedicated item, rota week or team is called PKG-99. Today the custom
            # scenario prints "move duty PKG-99 -> mobile" over numbers identical to as-is, exit 0.
            self.assertNotEqual(code, 0, out[-400:])
            self.assertIn("PKG-99", err)

    @bughunt
    def test_scenario_id_that_names_nothing_is_refused(self):  # HB-221: --scenario borow-mobile prints no scenario, exit 0
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t)
            code, out, err = run("capacity-hours", "--config", cfg, "--scenario", "borow-mobile")
            self.assertNotEqual(code, 0, out[-400:])
            self.assertIn("borow-mobile", err)


def ownership_with(change):
    k = fixture("knowledge/ownership.json")
    change(k)
    return k


def bus_json(cfg):
    code, out, err = run("bus-factor", "--config", cfg, "--json")
    assert code == 0, err
    return json.loads(out)


class TestHB222(unittest.TestCase):
    @bughunt
    def test_system_with_no_owner_is_not_one_departure_away(self):  # HB-222: raw bus factor 0 reads as "one-away", no pair, no gap
        def add(k):
            k["systems"].append({"id": "orphan-svc", "squad": "ledger", "criticality": "critical",
                                 "primary": [], "secondary": [], "bus_factor": 0, "source": "export:9"})
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, files={"knowledge.ownership": ownership_with(add)})
            res = bus_json(cfg)
            rows = res["systems"]
            orphan = next(r for r in rows if r["id"] == "orphan-svc")
            # Nobody can change it: that is worse than bus factor 1, not "one departure away".
            self.assertNotIn(orphan["tier"], ("one-away", "ok"), orphan)
            first_one_away = min(i for i, r in enumerate(rows) if r["tier"] == "one-away")
            self.assertLess(rows.index(orphan), first_one_away, "an orphaned critical system must rank above one-away ones")
            # An at-risk system always has a pair or "gap" (knowledge-map SKILL, Definition of done).
            pair = {k: v for k, v in res["facts"].items() if k in ("knowledge.teacher.orphan-svc", "knowledge.learner.orphan-svc")}
            self.assertIn("gap", pair.values(), pair)


class TestHB223(unittest.TestCase):
    @bughunt
    def test_source_learner_who_is_high_flight_risk_is_not_kept(self):  # HB-223: systems[].learner kept even when high flight risk
        def pair(k):
            dw = next(s for s in k["systems"] if s["id"] == "data-warehouse-and-pipelines")
            dw["learner"] = "bella-cruz"  # high flight risk in career.retention-signals
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, files={"knowledge.ownership": ownership_with(pair)})
            facts = bus_json(cfg)["facts"]
            # House rule: "A pair whose learner is high flight risk is not a pair."
            self.assertNotEqual(facts.get("knowledge.learner.data-warehouse-and-pipelines"), "bella-cruz")

    @bughunt
    def test_source_learner_who_is_the_teacher_is_not_kept(self):  # HB-223: the teacher paired with themselves
        def pair(k):
            ep = next(s for s in k["systems"] if s["id"] == "experimentation-platform")
            ep["learner"] = "bella-cruz"  # also the system's teacher (the high-flight-risk primary)
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, files={"knowledge.ownership": ownership_with(pair)})
            facts = bus_json(cfg)["facts"]
            teacher = facts.get("knowledge.teacher.experimentation-platform")
            self.assertEqual(teacher, "bella-cruz")
            self.assertNotEqual(facts.get("knowledge.learner.experimentation-platform"), teacher)


class TestHB224(unittest.TestCase):
    @bughunt
    def test_lead_not_on_the_roster_is_unknown_not_no(self):  # HB-224: an unknown lead id gets "most senior: no", so no cover is required
        with tempfile.TemporaryDirectory() as t:
            debt = fixture("quality/tech-debt.json")
            pd03 = next(p for p in debt["paydown"]["packages"] if p["id"] == "PD-03")
            pd03["lead_id"] = "owen-blak"  # a typo, or someone who has left: on no roster
            cfg = config(t, files={"quality.tech-debt": debt})
            code, out, err = run("paydown-check", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            # The script can't know this person's level: "unknown", never a confident "no".
            self.assertEqual(res["facts"]["paydown.PD-03.most-senior"], "unknown")
            row = next(r for r in res["packages"] if r["id"] == "PD-03")
            self.assertTrue(row["flags"], "a lead who is on no roster must be flagged")


class TestHB225(unittest.TestCase):
    @bughunt
    def test_cp1252_ladder_gives_a_message_not_a_traceback(self):  # HB-225: goal-check crashes on a non-UTF-8 ladder file
        with tempfile.TemporaryDirectory() as t:
            ladder = (REPO / "mock-data" / "career" / "lead-ladder.md").read_text(encoding="utf-8")
            cfg = config(t, files={"career.lead-ladder": ladder.encode("cp1252", "replace")})
            code, out, err = run("goal-check", REPO / "tests" / "baseline" / "growth-plan-goal.md", "--config", cfg)
            self.assertNotIn("Traceback", err)
            self.assertEqual(code, 1)
            self.assertIn("utf-8", (out + err).lower())

    @bughunt
    def test_utf16_hand_run_report_gives_a_message_not_a_traceback(self):  # HB-225: bus-factor --compare crashes on a UTF-16 report
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t)
            hand = Path(t) / "hand-run.md"
            hand.write_bytes("payment-intents-api: bus factor 1\n".encode("utf-16"))
            code, out, err = run("bus-factor", "--config", cfg, "--compare", hand)
            self.assertNotIn("Traceback", err)
            self.assertEqual(code, 1)
            self.assertTrue(err.startswith("bus-factor:"), err[-300:])


if __name__ == "__main__":
    unittest.main()
