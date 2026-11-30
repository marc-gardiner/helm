#!/usr/bin/env python3
"""Check a Helm config, and check the skills against it.

Skills name the data they read as source keys (`knowledge.ownership`), not
paths. A config file says where each key lives. This script makes sure the
config is well formed, every path it names exists, every key a skill uses is
defined in docs/SOURCES.md and set in the config, no skill or template still
hard-codes a mock-data path, and reports can't land somewhere git would pick
them up.

Which config is checked (first match wins):
    --config PATH                 on the command line
    HELM_CONFIG=PATH              in the environment
    helm.config.local.toml        if it exists (a user's real sources; git-ignored)
    helm.config.example.toml      otherwise (every source -> mock-data/)

Usage:
    python scripts/check-config.py                  # check the active config
    python scripts/check-config.py --config FILE    # check another config
    python scripts/check-config.py --strict         # warnings also fail the run
    python scripts/check-config.py --quiet          # skip the skill table
    python scripts/check-config.py --skills DIR     # check other skill files (tests)

Exit code: 0 if there are no errors (and, with --strict, no warnings), 1
otherwise. Every message carries a code so tests can match it:

    E1  config can't be read, isn't UTF-8 text, or doesn't parse; unknown field or
        kind; missing required field; bad `today`
    E2  a file/glob/docs path or a context file doesn't exist or matches nothing
    E3  a skill names a key not in docs/SOURCES.md, or its "Data it reads" names
        no keys at all (or is missing); a config key not in docs/SOURCES.md; a
        skill file isn't UTF-8 text
    E4  a docs/SOURCES.md key is missing from the config
    E5  a skill or template still names a mock-data path, or isn't UTF-8 text
    E6  output_dir is inside the repo but not git-ignored
    E7  helm.config.local.toml is not git-ignored, or git tracks it anyway
    W1  a command's `run`, or an mcp source's `server` or `notes`, contains a
        write word (create, update, delete, post, merge, rm, ...) or `--confirm`
    W2  a private path is inside the repo
    W3  every source a skill reads is none or missing, so it can't run
    W4  a docs/command/mcp source has no `notes`
    W5  git isn't available to confirm output_dir is ignored

Standard library only (needs Python 3.11+ for tomllib).
"""

import argparse
import datetime as dt
import glob as globlib
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO / ".claude" / "skills"
TEMPLATES_DIR = REPO / "templates"
SOURCES_DOC = REPO / "docs" / "SOURCES.md"
EXAMPLE_CONFIG = REPO / "helm.config.example.toml"
LOCAL_CONFIG = REPO / "helm.config.local.toml"

KINDS = {
    # kind: (required fields, optional fields)
    "file": ({"path"}, {"notes"}),
    "glob": ({"path"}, {"notes"}),
    "docs": ({"path"}, {"notes"}),
    "command": ({"run"}, {"notes"}),
    "mcp": ({"server"}, {"notes"}),
    "none": (set(), {"notes"}),
}
TOP_LEVEL = {"name", "today", "output_dir", "context", "private", "sources"}

# Words that suggest a command or MCP source changes something. A warning, not
# an error: "create" can appear in a harmless flag name, so a person has to look.
# The text is split into words first (on anything that isn't a letter, and at
# camelCase humps), so `create_issue`, `updateCard` and `-X POST` are all seen.
# Only whole words count, so `closed` and `--state=closed` stay quiet. Left out
# on purpose: `write` (curl's read-only `--write-out`) and `comment` (in notes it
# is nearly always the noun: "read each card's last comment").
WRITE_WORDS = {
    "create", "update", "delete", "transition", "push", "send",
    "post", "put", "patch", "merge", "close", "rm", "del", "remove",
    "commit", "apply", "edit", "move", "archive", "assign",
}
CONFIRM_FLAG = re.compile(r"--confirm\b", re.IGNORECASE)
HARMLESS = re.compile(r"post-?mortems?", re.IGNORECASE)  # "post" here is not an HTTP POST
WORD_PIECE = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")


def write_word(text):
    """The first write word in `text` (or `--confirm`), lower-cased; None if there is none."""
    m = CONFIRM_FLAG.search(text)
    if m:
        return m.group(0)
    for chunk in re.split(r"[^A-Za-z]+", HARMLESS.sub(" ", text)):
        for piece in WORD_PIECE.findall(chunk):
            if piece.lower() in WRITE_WORDS:
                return piece.lower()
    return None

KEY_HEADING = re.compile(r"^### `([^`]+)`\s*$")
KEY_TOKEN = re.compile(r"^[a-z][a-z0-9-]*(\.[a-z0-9-]+)*(\.\*)?$")
BACKTICK = re.compile(r"`([^`]+)`")
FILE_EXT = re.compile(r"\.(json|md|toml|py|ya?ml|csv|txt|html)$")


# -- shared helpers (also imported by tests/test_equivalence.py) -----------

def load_source_keys(path=SOURCES_DOC):
    """The keys defined in docs/SOURCES.md, in file order."""
    keys = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = KEY_HEADING.match(line)
        if m:
            keys.append(m.group(1))
    return keys


def skill_files(skills_dir=None):
    return sorted(Path(skills_dir or SKILLS_DIR).glob("*/SKILL.md"))


def data_section(text):
    """The lines of a skill's "## Data it reads" section (empty if none)."""
    lines = text.splitlines()
    out, inside = [], False
    for line in lines:
        if line.startswith("## "):
            if inside:
                break
            inside = line.strip().lower().startswith("## data it reads")
            continue
        if inside:
            out.append(line)
    return out


def skill_refs(text):
    """Source references in a skill's "Data it reads" bullets.

    Convention: each bullet starts with one or more backticked source keys
    (joined by +, / or commas), then " — " and a description. Only the part
    before the first " — " is read, so field names in the description are
    never mistaken for keys. Returns (refs, unparsed_bullets).
    """
    refs, unparsed = [], []
    for line in data_section(text):
        s = line.strip()
        if not s.startswith(("- ", "* ")):
            continue
        head = s.split(" — ", 1)[0] if " — " in s else s
        found = [t for t in BACKTICK.findall(head)]
        if not found:
            unparsed.append(s)
        refs.extend(found)
    return refs, unparsed


def expand_ref(ref, keys):
    """A key resolves to itself; a group `prefix.*` to every key with that prefix."""
    if ref.endswith(".*"):
        prefix = ref[:-1]  # keep the dot
        return [k for k in keys if k.startswith(prefix)]
    return [ref] if ref in keys else []


def resolve_path(p, base=REPO):
    p = os.path.expanduser(os.path.expandvars(str(p)))
    path = Path(p)
    return path if path.is_absolute() else (base / path)


def _has_pattern(path):
    return any(ch in str(path) for ch in "*?[")


def iter_files(source, base=REPO):
    """Yield the files a file/glob/docs source points at, one at a time, in no set order.

    A path that really exists as a file (or, for docs, a folder) wins over pattern
    reading, so a folder called 'Q3 [draft]' is a folder, not a character class. A
    'glob' source with a pattern is always read as a pattern.
    """
    kind = source.get("kind")
    if kind not in ("file", "glob", "docs") or "path" not in source:
        return
    target = resolve_path(source["path"], base)
    pattern = _has_pattern(source["path"])
    if kind != "glob" or not pattern:
        if target.is_file():
            yield target.resolve()
            return
        if target.is_dir() and kind == "docs":
            for p in target.rglob("*"):
                if p.is_file():
                    yield p.resolve()
            return
    if pattern:
        for p in globlib.iglob(str(target), recursive=True):
            if Path(p).is_file():
                yield Path(p).resolve()


def resolve_files(source, base=REPO):
    """The files a file/glob/docs source points at (empty list if none match)."""
    return sorted(iter_files(source, base))


def has_files(source, base=REPO):
    """True if the source points at at least one file. Stops at the first one found."""
    return next(iter_files(source, base), None) is not None


def choose_config(cli_path=None):
    """Return (path, label) for the config in force."""
    if cli_path:
        return Path(cli_path), "cli"
    env = os.environ.get("HELM_CONFIG")
    if env:
        return Path(env), "env"
    if LOCAL_CONFIG.exists():
        return LOCAL_CONFIG, "local"
    return EXAMPLE_CONFIG, "example"


def git_ignored(path):
    """True/False if git can answer, None if git isn't available."""
    try:
        r = subprocess.run(["git", "check-ignore", "-q", "--no-index", str(path)],
                           cwd=REPO, capture_output=True)
    except FileNotFoundError:
        return None
    if r.returncode in (0, 1):
        return r.returncode == 0
    return None


def git_tracked(path):
    """True if git already tracks the file, False if not, None if git can't tell."""
    try:
        r = subprocess.run(["git", "ls-files", "--error-unmatch", "--", str(path)],
                           cwd=REPO, capture_output=True)
    except FileNotFoundError:
        return None
    if r.returncode in (0, 1):
        return r.returncode == 0
    return None


def inside_repo(path):
    try:
        Path(path).resolve().relative_to(REPO)
        return True
    except ValueError:
        return False


def shown(path):
    """`path` relative to the repo (forward slashes) if it is inside it, else as given."""
    try:
        return Path(path).resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


# -- the checker -----------------------------------------------------------

class Checker:
    def __init__(self, config_path):
        self.config_path = Path(config_path)
        self.errors, self.warnings = [], []
        self.config = None
        self.unreadable = set()  # skill/template files that are not UTF-8 text

    def error(self, code, msg):
        self.errors.append(f"ERROR [{code}] {msg}")

    def warn(self, code, msg):
        self.warnings.append(f"WARN  [{code}] {msg}")

    def run(self):
        if not self.load():
            return
        keys = load_source_keys()
        self.check_top_level()
        self.check_sources(keys)
        self.check_skills(keys)
        self.check_no_mock_paths()
        self.check_output_dir()
        self.check_local_ignored()
        self.check_private()

    def load(self):
        try:
            raw = Path(self.config_path).read_bytes()
            # utf-8-sig drops a leading byte-order mark (Windows Notepad and
            # PowerShell's Out-File write one) and is plain UTF-8 otherwise.
            self.config = tomllib.loads(raw.decode("utf-8-sig"))
        except FileNotFoundError:
            self.error("E1", f"config not found: {self.config_path}")
            return False
        except UnicodeDecodeError as e:
            self.error("E1", f"config is not UTF-8 text: {self.config_path}: {e.reason} at byte {e.start}")
            return False
        except OSError as e:  # a folder, or a file we may not read
            self.error("E1", f"config can't be read: {self.config_path}: {e.strerror or e}")
            return False
        except tomllib.TOMLDecodeError as e:
            self.error("E1", f"config does not parse: {self.config_path}: {e}")
            return False
        return True

    # E1 — shape of the file
    def check_top_level(self):
        c = self.config
        for k in sorted(set(c) - TOP_LEVEL):
            self.error("E1", f"unknown top-level field '{k}'")
        if not isinstance(c.get("output_dir"), str):
            self.error("E1", "missing required field 'output_dir' (a string)")
        if not isinstance(c.get("sources"), dict):
            self.error("E1", "missing [sources] table")
        if "today" in c:
            t = c["today"]
            if isinstance(t, dt.date):
                pass
            else:
                try:
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(t)):
                        raise ValueError
                    dt.date.fromisoformat(str(t))
                except ValueError:
                    self.error("E1", f"'today' is not an ISO date (YYYY-MM-DD): {t!r}")
        for field in ("context", "private"):
            v = c.get(field, [])
            if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                self.error("E1", f"'{field}' must be a list of paths")
        for p in c.get("context", []) if isinstance(c.get("context"), list) else []:
            if not resolve_path(p).exists():
                self.error("E2", f"context file does not exist: {p}")

    # E1, E2, E4, W1 — each source
    def check_sources(self, keys):
        sources = self.config.get("sources")
        if not isinstance(sources, dict):
            return
        for key, src in sources.items():
            if not isinstance(src, dict):
                self.error("E1", f"source '{key}': must be a table like {{ kind = \"file\", path = \"...\" }}")
                continue
            kind = src.get("kind")
            if not isinstance(kind, str) or kind not in KINDS:
                self.error("E1", f"source '{key}': unknown kind {kind!r} "
                                 f"(expected one of: {', '.join(KINDS)})")
                continue
            required, optional = KINDS[kind]
            for field in sorted(required - set(src)):
                self.error("E1", f"source '{key}': kind '{kind}' needs field '{field}'")
            for field in sorted(set(src) - required - optional - {"kind"}):
                self.error("E1", f"source '{key}': field '{field}' is not used by kind '{kind}'")
            if key not in keys:
                self.error("E3", f"source '{key}' is set in the config but not defined in docs/SOURCES.md")
            if kind in ("file", "glob", "docs") and "path" in src:
                if not has_files(src):
                    what = "matches no files" if kind == "glob" else "does not exist"
                    self.error("E2", f"source '{key}': path {src['path']} {what}")
                elif kind == "file" and _has_pattern(src["path"]) and not resolve_path(src["path"]).is_file():
                    self.error("E1", f"source '{key}': kind 'file' takes one path, not a pattern - use kind 'glob'")
            if kind in ("docs", "command", "mcp") and not src.get("notes"):
                self.warn("W4", f"source '{key}': kind '{kind}' has no 'notes' saying where to look")
            if kind == "command" and "run" in src:
                w = write_word(str(src["run"]))
                if w:
                    self.warn("W1", f"source '{key}': command contains a write word '{w}' "
                                    f"- sources must be read-only: {src['run']}")
            if kind == "mcp":
                # An mcp source has no command to scan; its notes tell the skill
                # which operations to use, so they must not ask for a write.
                for field in ("server", "notes"):
                    w = write_word(str(src.get(field, "")))
                    if w:
                        self.warn("W1", f"source '{key}': mcp {field} contains a write word '{w}' "
                                        f"- sources must be read-only: {src[field]}")
                        break
        for key in keys:
            if key not in sources:
                self.error("E4", f"key '{key}' (docs/SOURCES.md) is missing from the config "
                                 f"- set it, even if to {{ kind = \"none\" }}")

    # E3, W3 — the skills' references
    def check_skills(self, keys):
        sources = self.config.get("sources") if isinstance(self.config.get("sources"), dict) else {}
        namespaces = {k.split(".")[0] for k in keys}
        self.table = []
        for f in skill_files():
            skill = f.parent.name
            try:
                text = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                self.unreadable.add(f)
                self.error("E3", f"skill '{skill}': {shown(f)} is not UTF-8 text, so it can't be checked")
                continue
            refs, unparsed = skill_refs(text)
            for b in unparsed:
                self.error("E3", f"skill '{skill}': a 'Data it reads' bullet names no source key: {b[:80]}")
            resolved = []
            for ref in refs:
                if not KEY_TOKEN.match(ref):
                    self.error("E3", f"skill '{skill}': '{ref}' in 'Data it reads' is not a source key")
                    continue
                expanded = expand_ref(ref, keys)
                if not expanded:
                    self.error("E3", f"skill '{skill}': source key '{ref}' is not defined in docs/SOURCES.md")
                resolved.extend(expanded)
            # Keys mentioned elsewhere in the skill (phases, rules) must also be real.
            body = "\n".join(l for l in text.splitlines() if l not in data_section(text))
            for tok in set(BACKTICK.findall(body)):
                if "." in tok and KEY_TOKEN.match(tok) and not FILE_EXT.search(tok) \
                        and tok.split(".")[0] in namespaces and not expand_ref(tok, keys):
                    self.error("E3", f"skill '{skill}': '{tok}' looks like a source key but is not defined in docs/SOURCES.md")
            uniq = list(dict.fromkeys(resolved))
            states = {}
            for k in uniq:
                src = sources.get(k)
                if not isinstance(src, dict):
                    states[k] = "missing"
                else:
                    states[k] = "none" if src.get("kind") == "none" else "resolved"
            if not refs:
                self.error("E3", f"skill '{skill}': names no source keys (no '## Data it reads' section, or no bullets with keys)")
            elif uniq and all(s != "resolved" for s in states.values()):
                self.warn("W3", f"skill '{skill}': every source it reads is none or missing - it can't run")
            self.table.append((skill, uniq, states))

    # E5 — leftover hard-coded paths
    def check_no_mock_paths(self):
        files = skill_files() + sorted(TEMPLATES_DIR.glob("*.md"))
        for f in files:
            if f in self.unreadable:  # already reported as E3
                continue
            try:
                text = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                self.error("E5", f"{shown(f)} is not UTF-8 text, so it can't be checked for mock-data/ paths")
                continue
            for n, line in enumerate(text.splitlines(), 1):
                if re.search(r"mock-data[/\\]", line):
                    self.error("E5", f"{shown(f)}:{n} still names a mock-data/ path "
                                     f"- use a source key")

    # E6 — reports must not land where git will see them
    def check_output_dir(self):
        out = self.config.get("output_dir")
        if not isinstance(out, str):
            return
        path = resolve_path(out)
        if inside_repo(path):
            probe = path / "helm-report-probe.md"
            ignored = git_ignored(probe)
            if ignored is None:
                self.warn("W5", f"output_dir {out} is inside the repo and git is not available to confirm it is ignored")
            elif not ignored:
                self.error("E6", f"output_dir {out} is inside the repo but not git-ignored "
                                 f"- reports would be committed")

    # E7 — the local config must never be committed
    def check_local_ignored(self):
        ignored = git_ignored(LOCAL_CONFIG)
        if ignored is False:
            self.error("E7", "helm.config.local.toml is not in .gitignore")
        elif git_tracked(LOCAL_CONFIG) is True:
            # A .gitignore rule does not stop git committing a file it already tracks.
            self.error("E7", "helm.config.local.toml is tracked by git even though it is ignored "
                             "- run `git rm --cached helm.config.local.toml`")

    # W2 — private data should never live in the repo
    def check_private(self):
        for p in self.config.get("private", []) if isinstance(self.config.get("private"), list) else []:
            if inside_repo(resolve_path(p)):
                self.warn("W2", f"private path {p} is inside the repo - real private data should never be here")

    def print_table(self):
        if not getattr(self, "table", None):
            return
        print()
        print(f"{'skill':<22} {'keys':>4} {'resolved':>8} {'none':>5} {'missing':>7}  none/missing")
        print("-" * 78)
        for skill, keys, states in self.table:
            counts = {s: sum(1 for v in states.values() if v == s) for s in ("resolved", "none", "missing")}
            gaps = ", ".join(f"{k} ({v})" for k, v in states.items() if v != "resolved")
            print(f"{skill:<22} {len(keys):>4} {counts['resolved']:>8} {counts['none']:>5} "
                  f"{counts['missing']:>7}  {gaps}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", help="config file to check (default: see module docstring)")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--quiet", action="store_true", help="don't print the skill table")
    ap.add_argument("--skills", help="folder of <skill>/SKILL.md to check instead of .claude/skills (for tests)")
    args = ap.parse_args(argv)

    # On Windows a pipe or file is written in the ANSI code page (cp1252), which can't hold every
    # character in a path or message. Print such a character as an escape code instead of crashing.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    global SKILLS_DIR
    if args.skills:
        SKILLS_DIR = Path(args.skills).resolve()
    path, label = choose_config(args.config)
    print(f"Config: {shown(path)} ({label})")
    c = Checker(path)
    c.run()
    if not args.quiet:
        c.print_table()
    if c.errors or c.warnings:
        print()
    for m in c.errors + c.warnings:
        print(m)
    print()
    print(f"{len(c.errors)} error(s), {len(c.warnings)} warning(s)")
    failed = bool(c.errors) or (args.strict and bool(c.warnings))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
