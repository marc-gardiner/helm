"""Bug-hunt repros, lane A batches 1 and 2: the loader (load-source.py).

Each test asserts the CORRECT behaviour, so it fails until its bug is fixed.
Gated off by default: HELM_BUGHUNT=1 runs them. See tests/bughunt/REMEDIATION-a.md.
Every data file and config is built in a temporary folder; nothing is written
inside the repo.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from helm_test_support import ENV, REPO, load_script, run_script, toml_path, write_config  # noqa: E402

bughunt = unittest.skipUnless(os.getenv("HELM_BUGHUNT") == "1", "bug-hunt repro (HELM_BUGHUNT=1 to run)")

ls = load_script("load-source")


class TestHB106(unittest.TestCase):
    def test_file_source_matching_two_files_is_refused_not_first_file(self):  # HB-106: load() reads files[0] silently
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "names-2026-08.json").write_text(json.dumps(
                {"people": {"old-hand": "Old Hand"}, "customers": []}), encoding="utf-8")
            (d / "names-2026-09.json").write_text(json.dumps(
                {"people": {"new-hire": "New Hire"}, "customers": []}), encoding="utf-8")
            cfg = write_config(d, {"people.names": f'{{ kind = "file", path = {toml_path(d / "names-*.json")} }}'})
            code, out, err = run_script("load-source", "people.names", "--config", cfg)
            self.assertEqual(code, 1, f"the loader read one of two files and said nothing\n{out}{err}")
            self.assertNotIn("Old Hand", out)
            self.assertIn("2", err)  # says how many files the pattern matched

            report = d / "r.md"
            report.write_text("# T\n\n- New Hire starts Monday.\n", encoding="utf-8")
            code, out, err = run_script("leak-check", report, "--config", cfg)
            self.assertNotEqual(code, 0, f"leak-check passed a report naming a person from the second file\n{out}{err}")


class TestHB107(unittest.TestCase):
    def test_rename_wins_over_a_field_already_called_the_helm_name(self):  # HB-107: result depends on key order
        fields = {"team": "team_id"}  # Helm's `team` is the squad id; the real file also has a display-name `team`
        with tempfile.TemporaryDirectory() as d:
            for label, record in (("id first", {"team_id": "ledger", "team": "Ledger squad"}),
                                  ("name first", {"team": "Ledger squad", "team_id": "ledger"})):
                with self.subTest(label):
                    p = Path(d) / "org.json"
                    p.write_text(json.dumps({"squads": [record]}), encoding="utf-8")
                    cfg = {"sources": {"org": {"kind": "file", "path": str(p), "fields": fields}}}
                    data = ls.load("org", cfg)
                    self.assertEqual(data["squads"][0]["team"], "ledger", data)


# -- batch 2 -----------------------------------------------------------------

def has_key(data, name):
    """True if any dict at any depth in `data` has a key called `name`."""
    if isinstance(data, dict):
        return name in data or any(has_key(v, name) for v in data.values())
    if isinstance(data, list):
        return any(has_key(v, name) for v in data)
    return False


def command_entry(run):
    """A config entry for a command source (a TOML literal string, so both quote kinds can be in `run`)."""
    return "{ kind = \"command\", run = '''" + run + "''', notes = \"n\" }"


# Commands with no temp path in them, so a random temp-folder name can never hold a write word.
JSON_LINES = ("python -c \"import json; "
              "print(json.dumps({'id': 'e1', 'level': 'L4', 'performance': 'on a plan'})); "
              "print(json.dumps({'id': 'e2', 'level': 'L5', 'performance': 'strong'}))\"")
LOG_THEN_JSON = ("python -c \"import json; print('fetched 1 record'); "
                 "print(json.dumps({'engineers': [{'id': 'e1', 'performance': 'on a plan'}]}))\"")
CP1252_NAMES = ("python -c \"import sys, json; sys.stdout.buffer.write(json.dumps("
                "{'people': {'jose-ramon': 'Jos\\u00e9 Ram\\u00f3n'}, 'customers': []}, "
                "ensure_ascii=False).encode('cp1252'))\"")


class TestHB108(unittest.TestCase):
    def test_non_json_command_output_never_carries_a_dropped_field(self):  # HB-108: raw stdout passes `performance` through
        for label, run in (("JSON Lines", JSON_LINES), ("a log line, then JSON", LOG_THEN_JSON)):
            with self.subTest(label), tempfile.TemporaryDirectory() as d:
                cfg = write_config(d, {"career.engineers": command_entry(run)})
                for extra in ((), ("--get", "stdout")):
                    code, out, err = run_script("load-source", "career.engineers", "--config", cfg, *extra)
                    self.assertNotIn("on a plan", out,
                                     f"a dropped field's value reached the loader output (exit {code})\n{out}{err}")


class TestHB109(unittest.TestCase):
    def test_a_broken_drop_fields_line_fails_closed(self):  # HB-109: drop_list reads "can't parse the line" as "drop nothing"
        sources = (REPO / "docs" / "SOURCES.md").read_text(encoding="utf-8")
        self.assertIn("Drop fields: `performance`\n", sources)
        cfg = str(REPO / "helm.config.example.toml")
        for label, line in (("text after the list", "Drop fields: `performance` (HR only)\n"),
                            ("no backticks", "Drop fields: performance\n"),
                            ("line deleted", "")):
            with self.subTest(label), tempfile.TemporaryDirectory() as d:
                doc = Path(d) / "SOURCES.md"
                doc.write_text(sources.replace("Drop fields: `performance`\n", line, 1), encoding="utf-8")
                try:
                    data = ls.load("career.engineers", cfg, sources_doc=doc)
                except ls.SourceError:
                    continue  # refused: fails closed, which is right
                self.assertFalse(has_key(data, "performance"),
                                 "the Drop fields line could not be read, so the loader dropped nothing")


class TestHB110(unittest.TestCase):
    def test_command_output_that_is_not_utf8_is_not_silently_mangled(self):  # HB-110: errors="replace" turns é into U+FFFD
        with tempfile.TemporaryDirectory() as d:
            cfg = write_config(d, {"people.names": command_entry(CP1252_NAMES)})
            code, out, err = run_script("load-source", "people.names", "--config", cfg)
            self.assertNotIn("�", out, f"the loader replaced the accented letters and said nothing (exit {code})")
            report = Path(d) / "r.md"
            report.write_text("# Note\n\n- José Ramón owns the contract.\n", encoding="utf-8")
            code, out, err = run_script("leak-check", report, "--config", cfg)
            self.assertNotEqual(code, 0, f"leak-check passed a report naming a person in people.names\n{out}{err}")


class TestHB111(unittest.TestCase):
    def test_a_command_that_writes_a_file_is_refused(self):  # HB-111: command_write_word misses `>`, `tee`, `--write*`
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            target = d / "cache.txt"
            redirect = 'echo x> "%HB111_TARGET%"' if os.name == "nt" else 'echo x > "$HB111_TARGET"'
            cfg = write_config(d, {"work.tickets": command_entry(redirect)}, name="redirect.toml")
            with self.subTest("shell redirect"):
                code, out, err = run_script("load-source", "work.tickets", "--config", cfg,
                                            env={**ENV, "HB111_TARGET": str(target)})
                self.assertFalse(target.exists(), "the loader ran a command that wrote a file")
                self.assertEqual(code, 1, out + err)

            out_dir = d / "out"
            cfg = write_config(d, {"checks.claims": command_entry("python scripts/flow-stats.py --write-baseline --json")},
                               output_dir=out_dir.as_posix(), name="flow.toml")
            with self.subTest("a Helm script's --write-baseline"):
                code, out, err = run_script("load-source", "checks.claims", "--config", cfg,
                                            env={**ENV, "HELM_CONFIG": str(cfg)})
                written = list(out_dir.glob("*")) if out_dir.exists() else []
                self.assertEqual(written, [], "the loader ran a command that wrote a baseline file")
                self.assertEqual(code, 1, out + err)

        for run in ("work-jira tickets --json | tee tickets.json", "work-jira tickets --json >> tickets.json",
                    "python scripts/world-model.py --write", "work-jira export --save tickets.json"):
            with self.subTest(run):
                self.assertIsNotNone(ls.cc.command_write_word(run), f"W1 and the loader see no write in: {run}")
        for run in ("work-jira tickets --json 2>/dev/null", "work-jira tickets --json 2>nul",
                    "work-jira tickets --json 2>&1", "curl -s --write-out '%{http_code}' https://x",
                    'python -c "print(1>0)"', "python scripts/flow-stats.py --json"):
            with self.subTest(guard=run):  # false-alarm guards: these write nothing
                self.assertIsNone(ls.cc.command_write_word(run), run)


if __name__ == "__main__":
    unittest.main()
