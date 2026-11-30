"""UI task 1.2: the inventory (plans/helm-ui.md, "Sources", "Skills catalogue", "Discovery", Testing → Inventory).

Every list is compared with the functions the rest of Helm uses (load_source_keys, skill_files,
each script's --help), never with fixed counts, so a new key, skill or script needs no test change.
"""

import concurrent.futures
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_support import REPO, Running, core  # noqa: E402
from helm_ui import inventory  # noqa: E402

cc = core.cc
FINDING = re.compile(r"^(ERROR|WARN) +\[(\w+)\] (.*)$")


class Inventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = Running().__enter__()
        cls.c = cls.srv.client

    @classmethod
    def tearDownClass(cls):
        cls.srv.__exit__(None, None, None)

    def get(self, path):
        status, data = self.c.get_json(path)
        self.assertEqual(status, 200, f"{path}: {data}")
        return data

    def test_every_key_appears_with_its_tier(self):
        data = self.get("/api/sources")
        rows = {r["key"]: r for r in data["sources"]}
        meta = cc.load_source_meta()
        for key in cc.load_source_keys():
            self.assertIn(key, rows)
            self.assertTrue(rows[key]["defined"])
            self.assertEqual(rows[key]["tier"], meta[key]["tier"], key)
            self.assertEqual(rows[key]["drop_fields"], meta[key]["drop_fields"], key)
        self.assertEqual([r["key"] for r in data["sources"] if r["defined"]], cc.load_source_keys())

    def test_rows_follow_the_config(self):
        cfg = self.srv.ctx.config["sources"]
        for r in self.get("/api/sources")["sources"]:
            src = cfg.get(r["key"])
            self.assertEqual(r["kind"], src.get("kind") if src else None, r["key"])
            if src and src.get("kind") in ("file", "glob", "docs"):
                self.assertEqual(r["file_count"], len(cc.resolve_files(src)), r["key"])
                self.assertIsNotNone(r["newest_file"], r["key"])
            else:
                self.assertIsNone(r["file_count"], r["key"])

    def test_skills_that_read_each_key(self):
        keys = cc.load_source_keys()
        want = {}
        for f in cc.skill_files():
            for ref in cc.skill_refs(f.read_text(encoding="utf-8"))[0]:
                for k in cc.expand_ref(ref, keys):
                    want.setdefault(k, set()).add(f.parent.name)
        for r in self.get("/api/sources")["sources"]:
            self.assertEqual(set(r["skills"]), want.get(r["key"], set()), r["key"])

    def test_groups_from_sources_md(self):
        data = self.get("/api/sources")
        self.assertIn("finops.*", data["groups"])
        keys = cc.load_source_keys()
        for g, members in data["groups"].items():
            self.assertEqual(members, cc.expand_ref(g, keys))
        rows = {r["key"]: r for r in data["sources"]}
        for m in data["groups"]["finops.*"]:
            self.assertEqual(rows[m]["group"], "finops.*")

    def test_every_skill_appears(self):
        data = self.get("/api/skills")
        names = {s["dir"] for s in data["skills"]}
        self.assertEqual(names, {f.parent.name for f in cc.skill_files()})
        meta = cc.load_source_meta()
        keys = cc.load_source_keys()
        for s in data["skills"]:
            text = (REPO / s["path"]).read_text(encoding="utf-8")
            expanded = []
            for ref in cc.skill_refs(text)[0]:
                expanded += cc.expand_ref(ref, keys)
            self.assertEqual(s["keys"], list(dict.fromkeys(expanded)), s["name"])
            tier = cc.strictest_tier([meta[k]["tier"] or "private" for k in s["keys"]])
            self.assertEqual(s["tier"], tier, s["name"])
            self.assertEqual(s["may_read_private"], tier == "private")
            self.assertTrue(s["pillar"], f"{s['name']} has no pillar in docs/FEATURES.md")
            self.assertTrue(s["description"], s["name"])
            self.assertTrue(s["modes"], s["name"])

    def test_modes_are_top_level_alternatives(self):
        self.assertEqual(inventory.modes("review | reconcile | draft <slug|DEC-id|NOI-id> | gate <initiative>"),
                         ["review", "reconcile", "draft <slug|DEC-id|NOI-id>", "gate <initiative>"])
        self.assertEqual(inventory.modes("[--audience vp|cto|board] [--period <a|b>]"),
                         ["[--audience vp|cto|board] [--period <a|b>]"])
        self.assertEqual(inventory.modes(""), [])

    def test_front_matter(self):
        fm = inventory.front_matter('---\nname: x\nargument-hint: "a | b"\ndescription: >\n  one\n  two\n---\nbody')
        self.assertEqual(fm, {"name": "x", "argument-hint": "a | b", "description": "one two"})

    def test_one_skill(self):
        name = cc.skill_files()[0].parent.name
        s = self.get(f"/api/skills/{name}")
        self.assertEqual(s["dir"], name)
        self.assertEqual([r["key"] for r in s["sources"]], s["keys"])
        status, _ = self.c.get_json("/api/skills/no-such-skill")
        self.assertEqual(status, 404)

    def test_skill_scripts_are_named_in_skill_md(self):
        for s in self.get("/api/skills")["skills"]:
            text = (REPO / s["path"]).read_text(encoding="utf-8")
            for name in s["scripts"]:
                self.assertIn(f"scripts/{name}.py", text)

    def test_every_json_script_appears(self):
        listed = {s["name"]: s for s in self.get("/api/scripts")["scripts"]}
        paths = [p for p in sorted((REPO / "scripts").glob("*.py"))
                 if p.stem != "check-config" and "__main__" in p.read_text(encoding="utf-8")]

        def offers_json(p):
            r = subprocess.run([sys.executable, str(p), "--help"], cwd=REPO, capture_output=True, text=True,
                               encoding="utf-8", timeout=60)
            return bool(re.search(r"(^|\s|\[)--json\b", r.stdout))
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            want = {p.stem for p, ok in zip(paths, pool.map(offers_json, paths)) if ok}
        self.assertEqual(set(listed), want)
        for s in listed.values():
            self.assertIn("--json", [f["flag"] for f in s["flags"]])
        self.assertTrue((self.srv.ctx.state_dir / "cache" / "script-help.json").is_file())

    def test_config_health_endpoint(self):
        h = self.get("/api/config-health")
        self.assertEqual(h["errors"], [])
        self.assertIn("warnings", h)
        self.assertEqual(self.get("/api/sources")["health"]["errors"], 0)


class ExtraKey(unittest.TestCase):
    """A temp SOURCES.md with one more key: the key shows up with no code change."""

    def test_extra_key_appears(self):
        tmp = Path(tempfile.mkdtemp(prefix="helm-ui-sources-"))
        try:
            doc = tmp / "SOURCES.md"
            text = cc.SOURCES_DOC.read_text(encoding="utf-8")
            doc.write_text(text.rstrip("\n") + "\n\n### `zz.test-extra`\n\nMock: none\nTier: private\n"
                           "Drop fields: `secret`\n\nAn extra key for the inventory test.\n", encoding="utf-8")
            with Running(reports=[]) as r:
                r.ctx.sources_doc = doc
                status, data = r.client.get_json("/api/sources")
                self.assertEqual(status, 200)
                rows = {x["key"]: x for x in data["sources"]}
                self.assertEqual(set(rows), set(cc.load_source_keys(doc)))
                row = rows["zz.test-extra"]
                self.assertEqual(row["tier"], "private")
                self.assertEqual(row["drop_fields"], ["secret"])
                self.assertFalse(row["in_config"])
                self.assertIn("E4", [f["code"] for f in row["findings"]])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_config_key_not_in_sources_md_is_an_e3_row(self):
        text = cc.EXAMPLE_CONFIG.read_text(encoding="utf-8")
        tmp = Path(tempfile.mkdtemp(prefix="helm-ui-e3-"))
        try:
            out = (tmp / "out").as_posix()
            lines = [f"output_dir = '{out}'" if l.startswith("output_dir") else l for l in text.splitlines()]
            lines.append('"zz.undefined" = { kind = "none" }')
            with Running(config_text="\n".join(lines) + "\n") as r:
                (r.tmp / "out").mkdir(exist_ok=True)
                status, data = r.client.get_json("/api/sources")
                self.assertEqual(status, 200)
                row = next(x for x in data["sources"] if x["key"] == "zz.undefined")
                self.assertFalse(row["defined"])
                self.assertEqual([f["code"] for f in row["findings"]], ["E3"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class CheckConfigJson(unittest.TestCase):
    """check-config.py --json carries the same findings and exit code as its text output."""

    def run_cc(self, *args):
        r = subprocess.run([sys.executable, "scripts/check-config.py", "--quiet", *args], cwd=REPO,
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        return r.returncode, r.stdout

    def test_matches_text_output(self):
        configs = ["helm.config.example.toml"] + [f"tests/configs/{p.name}"
                                                   for p in sorted((REPO / "tests" / "configs").glob("*.toml"))]
        cases = [(cfg, strict) for cfg in configs for strict in ((), ("--strict",))]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            texts = list(pool.map(lambda c: self.run_cc("--config", c[0], *c[1]), cases))
            jsons = list(pool.map(lambda c: self.run_cc("--config", c[0], "--json", *c[1]), cases))
        for (cfg, strict), (code_t, text), (code_j, raw) in zip(cases, texts, jsons):
            with self.subTest(config=cfg, strict=bool(strict)):
                self.assertEqual(code_j, code_t)
                data = json.loads(raw)
                found = [FINDING.match(l).groups() for l in text.splitlines() if FINDING.match(l)]
                want_e = [(c, m) for lvl, c, m in found if lvl == "ERROR"]
                want_w = [(c, m) for lvl, c, m in found if lvl == "WARN"]
                self.assertEqual([(f["code"], f["message"]) for f in data["errors"]], want_e)
                self.assertEqual([(f["code"], f["message"]) for f in data["warnings"]], want_w)
                for f in data["errors"] + data["warnings"]:
                    self.assertEqual(set(f), {"code", "key", "skill", "message"})
                    if f["key"] and not f["skill"]:
                        self.assertIn(f"'{f['key']}'", f["message"])

    def test_findings_name_their_key(self):
        _, raw = self.run_cc("--config", "tests/configs/bad-kind.toml", "--json")
        data = json.loads(raw)
        self.assertEqual([(f["code"], f["key"]) for f in data["errors"]], [("E1", "knowledge.ownership")])


class Endpoints(unittest.TestCase):
    def test_all_return_200(self):
        with Running(reports=[]) as r:
            for path in ("/api/sources", "/api/skills", "/api/scripts", "/api/config-health",
                         f"/api/skills/{cc.skill_files()[0].parent.name}"):
                status, data = r.client.get_json(path)
                self.assertEqual(status, 200, f"{path}: {data}")
            for view in ("sources", "skills"):
                status, _, _ = r.client.request("GET", f"/static/views/{view}.js")
                self.assertEqual(status, 200)
            status, meta = r.client.get_json("/api/meta")
            self.assertTrue({"sources", "skills"} <= set(meta["views"]))


if __name__ == "__main__":
    unittest.main()
