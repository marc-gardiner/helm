"""Bug-hunt repros, lane C batch 2: the rest of ownership (world-model.py, org-move.py).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-c.md, Batch 2.
Every temp config, fixture copy, output_dir and snapshot lives in a TemporaryDirectory;
nothing is written in the repo.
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
NONE = '{ kind = "none" }'


def config(folder, out_dir=None, sources=None):
    """The example config with output_dir moved into `folder` and some source entries replaced."""
    out_dir = out_dir or (Path(folder) / "out")
    text = EXAMPLE.replace('output_dir = ".untracked/"', f"output_dir = '{Path(out_dir).as_posix()}'")
    for key, entry in (sources or {}).items():
        text, n = re.subn(r'^"' + re.escape(key) + r'"\s*=.*$', lambda _m: f'"{key}" = {entry}', text, flags=re.M)
        assert n == 1, key
    p = Path(folder) / "c.toml"
    p.write_text(text, encoding="utf-8")
    return p


def file_source(path):
    return "{ kind = \"file\", path = '" + Path(path).as_posix() + "' }"


def fixture_copy(folder, rel, change):
    """A copy of mock-data/<rel> with `change(data)` applied; returns its path."""
    data = json.loads((REPO / "mock-data" / rel).read_text(encoding="utf-8-sig"))
    change(data)
    p = Path(folder) / Path(rel).name
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout, r.stderr


def fact(script, cfg, fact_id, *extra):
    code, out, err = run(script, "--config", cfg, *extra, "--fact", fact_id)
    return code, out.strip(), err


class TestHB308(unittest.TestCase):
    @bughunt
    def test_repos_settings_none_is_not_every_repo_gone(self):  # HB-308: repos.settings none -> every claimed repo "stale"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, sources={"repos.settings": NONE})
            code, value, err = fact("world-model", cfg, "world-model.stale-repo-claims")
            _c, human, _e = run("world-model", "--config", cfg)
        self.assertEqual(code, 0, err)
        self.assertNotIn("payments-api", value, "a repo the code host lists was called gone because the key is none")
        self.assertIn("no data for repos.settings", value)
        section = human.split("Repo claims the code host doesn't list", 1)[1].split("Answers so far", 1)[0]
        self.assertNotIn("confirm the repo is archived or gone", section)


class TestHB309(unittest.TestCase):
    @bughunt
    def test_roster_none_is_not_twenty_two_people_in_drift(self):  # HB-309: career.engineers none -> 23 "in drift"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, sources={"career.engineers": NONE})
            code, value, err = fact("world-model", cfg, "world-model.roster-drift")
            _c2, listed, _e2 = fact("world-model", cfg, "world-model.claims-not-on-roster")
        self.assertEqual(code, 0, err)
        self.assertNotIn("devi-menon", listed, "an engineer was put in drift because the roster key is none")
        self.assertIn("no data for career.engineers", value)

    @bughunt
    def test_claims_none_is_not_the_whole_roster_in_drift(self):  # HB-309: org.ownership-claims none -> 27 "in drift"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, sources={"org.ownership-claims": NONE})
            code, value, err = fact("world-model", cfg, "world-model.roster-not-in-claims")
        self.assertEqual(code, 0, err)
        self.assertNotIn("priya-raman", value, "the whole roster was put in drift because the claims key is none")
        self.assertIn("no data for org.ownership-claims", value)


class TestHB310(unittest.TestCase):
    @bughunt
    def test_workstream_conflict_is_listed(self):  # HB-310: two sources name different owners for a workstream; nothing lists it
        with tempfile.TemporaryDirectory() as t:
            def add(d):
                d["claims"].append({"unit_kind": "workstream", "unit_id": "unified-checkout",
                                    "workstream": "unified-checkout", "owner_team": "growth",
                                    "source": "repo-page:unified-checkout", "as_of": "2026-07-01"})
            claims = fixture_copy(t, "org/ownership-claims.json", add)
            out = Path(t) / "out"
            cfg = config(t, out, {"org.ownership-claims": file_source(claims)})
            code, o, err = run("world-model", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            snap = json.loads(o)
            listed = json.dumps(snap["conflicts"] + snap.get("workstream_conflicts", []))
            _c, human, _e = run("world-model", "--config", cfg)
            code_w, _ow, err_w = run("world-model", "--config", cfg, "--write")
            written = sorted(out.glob("world-model-*.json"))
            c_snap = run("check-snapshot", written[-1])[0] if written else None
        ws = next(w for w in snap["workstreams"] if w["id"] == "unified-checkout")
        self.assertIsNone(ws["owner_team"])  # the script already sees the disagreement...
        self.assertIn("unified-checkout", listed, "...but no conflict list carries it, so no one is asked")
        conflicts_section = human.split("Unowned units", 1)[0]
        self.assertIn("repo-page:unified-checkout", conflicts_section, "the report's conflict table must show it")
        self.assertEqual((code_w, c_snap), (0, 0), err_w)  # and the snapshot still passes check-snapshot


class TestHB311(unittest.TestCase):
    @bughunt
    def test_every_person_claim_is_compared_with_the_roster(self):  # HB-311: only a person's first claim is checked
        with tempfile.TemporaryDirectory() as t:
            def add(d):  # devi-menon is ledger on the roster and in team-topology; CODEOWNERS now puts her in platform
                d["claims"].append({"unit_kind": "person", "unit_id": "devi-menon", "owner_team": "platform",
                                    "source": "CODEOWNERS:ci-pipeline:3", "as_of": "2026-08-28"})
            claims = fixture_copy(t, "org/ownership-claims.json", add)
            cfg = config(t, sources={"org.ownership-claims": file_source(claims)})
            code, value, err = fact("world-model", cfg, "world-model.team-mismatch")
        self.assertEqual(code, 0, err)
        self.assertEqual(value, "1", "a claim placing devi-menon in platform is not compared with the roster")


class TestHB312(unittest.TestCase):
    @bughunt
    def test_from_sets_the_owner_before_the_move_for_a_system(self):  # HB-312: --from is ignored in the before state
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t)
            # experimentation-platform is disputed (growth vs platform). Marc says platform owns it today.
            _c, before, err = fact("org-move", cfg, "platform.serves.before",
                                   "--unit", "system:experimentation-platform", "--to", "growth", "--from", "platform")
            _c, after, _e = fact("org-move", cfg, "platform.serves.after",
                                 "--unit", "system:experimentation-platform", "--to", "growth", "--from", "platform")
            # the same unit owned by platform, seen as the "after" of the opposite move
            _c, owned, _e = fact("org-move", cfg, "platform.serves.after",
                                 "--unit", "system:experimentation-platform", "--to", "platform", "--from", "growth")
        self.assertEqual(before, owned, "before the move platform owns it, so it serves what it serves after the reverse move")
        self.assertNotEqual(before, after, "moving a service away from platform must change what platform serves")

    @bughunt
    def test_from_sets_the_owner_before_the_move_for_a_path(self):  # HB-312: same for code modules (co-change)
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t)
            # the analytics SDK is disputed (CODEOWNERS growth vs team-topology mobile). Marc says growth owns it.
            args = ("--unit", "path:mobile-app/sdk/analytics/", "--to", "mobile", "--from", "growth")
            _c, before, err = fact("org-move", cfg, "mobile.co-change-out.before", *args)
            _c, after, _e = fact("org-move", cfg, "mobile.co-change-out.after", *args)
        # growth owns both ends of the 12-commit pair before (internal), mobile owns one end after (cross-team)
        self.assertEqual((before, after), ("0", "12"), err)


class TestHB313(unittest.TestCase):
    @bughunt
    def test_capacity_none_is_not_zero_net_sprints(self):  # HB-313: planning.capacity none -> "0 net sprints"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, sources={"planning.capacity": NONE})
            code, value, err = fact("org-move", cfg, "platform.net-sprints.after",
                                    "--unit", "system:payment-intents-api", "--to", "platform")
        self.assertEqual(code, 0, err)
        self.assertIn("no data for planning.capacity", value)

    @bughunt
    def test_service_map_none_is_not_zero_waits(self):  # HB-313: architecture.service-map none -> "waits on 0 teams"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, sources={"architecture.service-map": NONE})
            code, value, err = fact("org-move", cfg, "growth.waits-on.before")
        self.assertEqual(code, 0, err)
        self.assertIn("no data for architecture.service-map", value)

    @bughunt
    def test_code_activity_none_is_not_zero_co_change(self):  # HB-313: code.activity none -> "0 co-change"
        with tempfile.TemporaryDirectory() as t:
            cfg = config(t, sources={"code.activity": NONE})
            code, value, err = fact("org-move", cfg, "mobile.co-change-out.before")
        self.assertEqual(code, 0, err)
        self.assertIn("no data for code.activity", value)


class TestHB314(unittest.TestCase):
    @bughunt
    def test_a_snapshot_check_snapshot_rejects_is_not_used(self):  # HB-314: org-move costs a disputed unit from a bad snapshot
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            out.mkdir()
            cfg = config(t, out)
            code, o, err = run("world-model", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            snap = json.loads(o)
            for u in snap["units"]:
                if u["id"] == "system:experimentation-platform":
                    u["owner_team"] = "growth"  # hand-set, with no `answer` block: claims still disagree
            path = out / "world-model-2026-09-01.json"
            path.write_text(json.dumps(snap), encoding="utf-8")
            self.assertEqual(run("check-snapshot", path)[0], 1, "the planted snapshot must fail check-snapshot")
            code, o, err = run("org-move", "--config", cfg, "--unit", "system:experimentation-platform", "--to", "platform")
        self.assertEqual(code, 1, "org-move costed a disputed unit from a snapshot check-snapshot rejects:\n" + o)
        self.assertIn("world-model-2026-09-01.json", err)


if __name__ == "__main__":
    unittest.main()
