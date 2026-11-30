"""Bug-hunt repros, lane C batch 3: strategy and backlog (backlog-health, okr-scorecard, ai-adoption),
plus a batch-2 lead (ci-usage on a matrix workflow).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-c.md, Batch 3.
Every temp config and fixture copy lives in a TemporaryDirectory; nothing is written in the repo.
"""

import copy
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
DOCS = '{ kind = "docs", path = "README.md", notes = "one Markdown record per file" }'


def config(folder, sources=None):
    text = EXAMPLE.replace('output_dir = ".untracked/"', f"output_dir = '{(Path(folder) / 'out').as_posix()}'")
    for key, entry in (sources or {}).items():
        text, n = re.subn(r'^"' + re.escape(key) + r'"\s*=.*$', lambda _m: f'"{key}" = {entry}', text, flags=re.M)
        assert n == 1, key
    p = Path(folder) / "c.toml"
    p.write_text(text, encoding="utf-8")
    return p


def file_source(path):
    return "{ kind = \"file\", path = '" + Path(path).as_posix() + "' }"


def fixture_copy(folder, rel, change):
    data = json.loads((REPO / "mock-data" / rel).read_text(encoding="utf-8-sig"))
    change(data)
    p = Path(folder) / Path(rel).name
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def run(script, *args):
    r = subprocess.run([sys.executable, str(REPO / "scripts" / f"{script}.py"), *map(str, args)], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, r.stdout, r.stderr


def fact(script, cfg, fact_id):
    code, out, err = run(script, "--config", cfg, "--fact", fact_id)
    return code, out.strip(), err


class TestHB326(unittest.TestCase):
    """backlog-health: with no data for `decisions` (none, or the Markdown records as a docs source), a
    ticket a notice links (PLT-208) is proposed for auto-close, and nothing in the output says the
    decision links weren't checked (SKILL.md: "If `decisions` is none, say so")."""

    @bughunt
    def test_no_decisions_data_is_said_when_a_linked_ticket_is_proposed_for_close(self):  # HB-326: silent
        code, out, _ = fact("backlog-health", REPO / "helm.config.example.toml", "backlog.bankruptcy.revalidate-keys")
        self.assertIn("PLT-208", out)  # control: linked from NOI-003, so revalidate
        with tempfile.TemporaryDirectory() as d:
            for entry in (NONE, DOCS):
                cfg = config(d, {"decisions": entry})
                code, out, err = fact("backlog-health", cfg, "backlog.bankruptcy.auto-close-keys")
                self.assertIn("PLT-208", out)  # the list is kept, as SKILL.md says ...
                code, out, err = run("backlog-health", "--config", cfg)
                self.assertEqual(code, 0, err)
                self.assertIn("no data for decisions", out, entry)  # ... but the output must say why
                code, out, err = run("backlog-health", "--config", cfg, "--json")
                self.assertIn("decisions", json.loads(out).get("no_data") or [], entry)


class TestHB327(unittest.TestCase):
    """backlog-health: three alike tickets: the duplicate rule counts 6 for 3 tickets, and one ticket is
    merged into two others, or into a ticket that is itself merged away."""

    @bughunt
    def test_three_alike_tickets_count_once_and_merge_once(self):  # HB-327: duplicate count 6, merges chained
        def add_third(data):
            t = next(x for x in data["tickets"] if x["key"] == "GRW-316")
            x = copy.deepcopy(t)
            x.update(key="GRW-399", source="GRW-399", summary=t["summary"] + "s", created="2026-08-30")
            data["tickets"].append(x)
        with tempfile.TemporaryDirectory() as d:
            p = fixture_copy(d, "work/tickets.json", add_third)
            cfg = config(d, {"work.tickets": file_source(p)})
            code, out, err = run("backlog-health", "--config", cfg, "--json")
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            dup = next(r for r in res["rules"] if r["rule"] == "duplicate")
            self.assertEqual(len(res["duplicates"]), 3)  # the three pairs are found
            self.assertEqual(dup["count"], 3, dup["keys"])
            self.assertEqual(sorted(dup["keys"]), ["GRW-315", "GRW-316", "GRW-399"])
            merges = res["proposals"]["merge"]
            away = [m["merge"] for m in merges]
            self.assertEqual(len(away), len(set(away)), merges)  # each ticket merged at most once
            self.assertFalse({m["into"] for m in merges} & set(away), merges)  # never into one merged away
            self.assertEqual(res["facts"]["backlog.propose.merge"], 2, merges)


class TestHB328(unittest.TestCase):
    """backlog-health, okr-scorecard, ai-adoption: with the key none, only 1-5 fact ids answer; every
    other id a sample report cites exits 1 'unknown fact'."""

    @bughunt
    def test_every_fact_reads_no_data(self):  # HB-328: --fact backlog.stale -> unknown fact, exit 1
        cases = [("backlog-health", "work.tickets", ("backlog.stale", "backlog.bankruptcy.auto-close", "backlog.top-ranked")),
                 ("okr-scorecard", "okrs", ("okr.breached", "okr.hold-krs", "okr.O2-KR2.score")),
                 ("ai-adoption", "tools.ai-adoption", ("ai.under-used", "ai.seats-with-data", "ai.codemate.use-pct"))]
        with tempfile.TemporaryDirectory() as d:
            for script, key, ids in cases:
                cfg = config(d, {key: NONE})
                for f in ids:
                    code, out, err = fact(script, cfg, f)
                    self.assertEqual((code, out), (0, f"no data for {key}"), f"{script} {f}: {err}")


class TestHB329(unittest.TestCase):
    """ci-usage: a matrix workflow (two usage rows for one repo/workflow) costs every run at the first
    row's SKU, whatever the run's OS, and the per-workflow table keeps only the last row."""

    @bughunt
    def test_matrix_workflow_costs_each_run_at_its_own_os(self):  # HB-329: waste cost 1.33 -> 5.17
        def add_macos_leg(data):
            i = next(k for k, u in enumerate(data["usage"]) if u["repo"] == "growth-web" and u["workflow"] == "ci.yml")
            data["usage"].insert(i, {"repo": "growth-web", "workflow": "ci.yml", "runner_sku": "macos-3core",
                                     "minutes": 30, "cost": 2.4, "period": ["2026-08-01", "2026-08-31"],
                                     "source": "billing:actions-usage-2026-08#growth-web/ci.yml/macos"})
        base = {f: fact("ci-usage", REPO / "helm.config.example.toml", f)[1] for f in ("ci.waste-cost", "ci.cost-saved")}
        self.assertEqual(base["ci.waste-cost"], "1.33")
        with tempfile.TemporaryDirectory() as d:
            p = fixture_copy(d, "ci/usage.json", add_macos_leg)
            cfg = config(d, {"ci.usage": file_source(p)})
            for f, want in base.items():  # every wasted run is a linux run: the macOS leg changes no waste cost
                code, out, err = fact("ci-usage", cfg, f)
                self.assertEqual((code, out), (0, want), f"{f}: {err}")
            code, out, err = run("ci-usage", "--config", cfg, "--json")
            res = json.loads(out)
            self.assertEqual(sum(v["minutes"] for v in res["by_workflow"].values()) if isinstance(res["by_workflow"], dict)
                             else sum(v["minutes"] for v in res["by_workflow"]), res["total_minutes"])


if __name__ == "__main__":
    unittest.main()
