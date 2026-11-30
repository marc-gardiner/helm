#!/usr/bin/env python3
"""Load one source key through the config, with its renames and drops applied.

A skill that reads a key with a `fields` map (in the config) or a non-empty
`Drop fields:` line (in docs/SOURCES.md) reads it through this script, so a
renamed field arrives under Helm's name and a dropped field never arrives.

    python scripts/load-source.py <key> [--config PATH]
    python scripts/load-source.py <key> --get summary.bus_factor_1   # one value
    python scripts/load-source.py <key> --count systems              # length of a list

Config: --config, else HELM_CONFIG, else helm.config.local.toml, else
helm.config.example.toml (the same order as check-config.py).

What it prints (JSON on stdout):
    file (JSON)      the data, renamed and dropped
    glob (all JSON)  {"files": {path: data}}
    file/glob/docs   {"files": [paths], "fields": {...}, "drop_fields": [...], "note": ...}
      not JSON         the skill reads the files itself and must not read the dropped fields
    command          the command's JSON output, renamed and dropped; JSON Lines output
                     becomes a list of its records. Other text is {"stdout": text, ...} only
                     when the key drops nothing; with dropped fields it is refused (exit 1).
                     Output that isn't UTF-8 is refused (exit 1), never patched.
                     Refused (exit 1) if `run` has a write word, as check-config W1 sees it
    mcp              {"mcp": server, "notes": ..., "fields": {...}, "drop_fields": [...]}
    none / missing   {"none": true} and exit 0
    A key whose docs/SOURCES.md `Drop fields:` line is missing or unreadable is refused (exit 1).
    A `file` path that matches more than one file is refused (exit 1): use `glob`.

`--get` takes a dotted path (`systems.0.id`; a number indexes a list) and prints
just that value, so a report's Figures table can use it as a Check command.
Read-only. Standard library only. Importable: resolve(), load(), apply_fields(), drop().
"""

import argparse
import importlib.util
import json
import os
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("check_config", REPO / "scripts" / "check-config.py")
cc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cc)

sys.path.insert(0, str(REPO / "scripts"))
import read_log  # noqa: E402  (one shared record of the keys this run read)


class SourceError(Exception):
    """A source can't be loaded: unreadable, not JSON where JSON is needed, or refused."""


# -- the config ------------------------------------------------------------

def load_config(config=None):
    """A config as a dict. `config` may be a dict already, a path, or None (pick as check-config does)."""
    if isinstance(config, dict):
        return config
    path, _label = cc.choose_config(config)
    try:
        return tomllib.loads(Path(path).read_bytes().decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise SourceError(f"config can't be read: {path}: {e}") from e


def resolve(key, config=None):
    """The config entry for `key`, as a dict. A key the config doesn't set is {"kind": "none", "missing": True}."""
    sources = load_config(config).get("sources") or {}
    src = sources.get(key)
    if not isinstance(src, dict):
        return {"kind": "none", "missing": True}
    return src


def drop_list(key, sources_doc=None):
    """The fields docs/SOURCES.md says to drop for `key` ([] if `none` or the key isn't there).

    A key whose `Drop fields:` line is missing or can't be read is refused, never read
    as "drop nothing" (HB-109; check-config E8 reports the same line)."""
    entry = cc.load_source_meta(sources_doc).get(key)
    if entry is None:
        return []
    if entry.get("drop_fields") is None:
        why = "; ".join(e for e in entry.get("errors", []) if "Drop fields" in e) or "no readable 'Drop fields:' line"
        raise SourceError(f"docs/SOURCES.md has no readable Drop fields line for {key} ({why}), "
                          "so the loader can't tell what to remove (check-config E8)")
    return list(entry["drop_fields"])


# -- renames and drops -----------------------------------------------------

def apply_fields(data, fields):
    """Rename keys in every dict at any depth: fields = {helm_name: source_name}.

    When a dict has both `source_name` and a field already called `helm_name`, the
    renamed field wins and the original `helm_name` field is not passed on, whatever
    order the two appear in (HB-107): the config's map says what `helm_name` means.
    Two Helm names for one source field each get a copy of it (HB-119)."""
    if not fields:
        return data
    back = {}
    for helm, source in fields.items():
        back.setdefault(source, []).append(helm)
    if isinstance(data, dict):
        out = {k: apply_fields(v, fields) for k, v in data.items()
               if k not in back and not (k in fields and fields[k] in data)}
        for k, v in data.items():
            for helm in back.get(k, ()):
                out[helm] = apply_fields(v, fields)
        return out
    if isinstance(data, list):
        return [apply_fields(v, fields) for v in data]
    return data


def drop(data, names):
    """Remove every key named in `names` from every dict at any depth."""
    names = set(names or ())
    if not names:
        return data
    if isinstance(data, dict):
        return {k: drop(v, names) for k, v in data.items() if k not in names}
    if isinstance(data, list):
        return [drop(v, names) for v in data]
    return data


def clean(data, fields, names):
    # Drop before and after the rename, so a dropped field can't slip past under
    # another name (check-config E1 refuses such a map too).
    return drop(apply_fields(drop(data, names), fields), names)


# -- commands --------------------------------------------------------------

def command_argv(run, extra=()):
    """argv for a `run` string: `python ...` runs with this interpreter, anything else through the shell."""
    run = run.strip()
    words = run.split(None, 1)
    if words and words[0] in ("python", "python3"):
        rest = words[1] if len(words) > 1 else ""
        if os.name == "nt":  # posix=True would eat the backslashes in a Windows path
            args = [a[1:-1] if len(a) > 1 and a[0] == a[-1] and a[0] in "\"'" else a
                    for a in shlex.split(rest, posix=False)]
        else:
            args = shlex.split(rest)
        return [sys.executable, *args, *extra], False
    if extra:
        quoted = subprocess.list2cmdline(list(extra)) if os.name == "nt" else shlex.join(extra)
        run = f"{run} {quoted}"
    return run, True


def run_command(run, extra=(), env=None, timeout=120):
    """Run a read-only command from the repo root; refuse one with a write word. Returns CompletedProcess."""
    w = cc.command_write_word(run)
    if w:
        raise SourceError(f"refused: command contains a write word '{w}' - sources must be read-only: {run}")
    argv, shell = command_argv(run, extra)
    try:
        r = subprocess.run(argv, shell=shell, cwd=REPO, capture_output=True, env=env, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise SourceError(f"command failed to run: {run}: {e}") from e
    # stdout is the data: read it exactly or not at all, never with bytes swapped
    # for U+FFFD (HB-110). stderr is only ever shown in a message.
    try:
        out = r.stdout.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise SourceError(f"the command's output is not UTF-8 ({e.reason} at byte {e.start}); "
                          f"make it print UTF-8: {run}") from e
    return subprocess.CompletedProcess(r.args, r.returncode, out, r.stderr.decode("utf-8", errors="replace"))


# -- loading ---------------------------------------------------------------

def _read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise SourceError(f"{cc.shown(path)} is not readable JSON: {e}") from e


def _json_lines(text):
    """The records of JSON Lines text (one JSON value per non-blank line), or None if it isn't that."""
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return None
    try:
        return [json.loads(line) for line in lines]
    except json.JSONDecodeError:
        return None


def load(key, config=None, sources_doc=None):
    """The data for `key`, with the config's `fields` renames and SOURCES.md's drops applied."""
    cfg = load_config(config)
    src = resolve(key, cfg)
    kind = src.get("kind")
    fields = src.get("fields") or {}
    if kind == "none":
        out = {"none": True}
        if src.get("missing"):
            out["note"] = f"{key} is not set in the config"
        return out
    names = drop_list(key, sources_doc)
    read_log.note(key)  # anything but `none`: a figure script's --json names it (read_log.stamp)
    if kind in ("file", "glob", "docs"):
        files = cc.resolve_files(src)
        if not files:
            raise SourceError(f"source '{key}': path {src.get('path')} matches no files")
        if kind == "file" and len(files) > 1:  # one file, never the first of several (HB-106)
            shown = ", ".join(cc.shown(f) for f in files[:3]) + (", ..." if len(files) > 3 else "")
            raise SourceError(f"source '{key}': kind 'file' matched {len(files)} files ({shown}) - "
                              "a file source is one file; use kind 'glob' to read them all")
        if kind != "docs" and all(f.suffix.lower() == ".json" for f in files):
            if kind == "file":
                return clean(_read_json(files[0]), fields, names)
            return {"files": {cc.shown(f): clean(_read_json(f), fields, names) for f in files}}
        return {"files": [cc.shown(f) for f in files], "fields": fields, "drop_fields": names,
                "note": "not JSON: read these files yourself; use Helm's names from `fields` "
                        "and never read or repeat the fields in `drop_fields`"}
    if kind == "command":
        r = run_command(str(src.get("run", "")))
        if r.returncode != 0:
            raise SourceError(f"source '{key}': command exited {r.returncode}: {r.stderr.strip()[:300]}")
        try:
            return clean(json.loads(r.stdout), fields, names)
        except json.JSONDecodeError:
            pass
        records = _json_lines(r.stdout)
        if records is not None:
            return clean(records, fields, names)
        if names:  # the drop can't be applied to text, so the text never leaves (HB-108)
            raise SourceError(f"source '{key}': the command's output is not JSON or JSON Lines, so its "
                              f"dropped fields ({', '.join(names)}) can't be removed")
        return {"stdout": r.stdout, "fields": fields, "drop_fields": names,
                "note": "not JSON: never read or repeat the fields in `drop_fields`"}
    if kind == "mcp":
        return {"mcp": src.get("server"), "notes": src.get("notes", ""), "fields": fields,
                "drop_fields": names, "note": "read operations only"}
    raise SourceError(f"source '{key}': unknown kind {kind!r}")


def get_path(data, dotted):
    """data[a][b][0]... for a dotted path; a number part indexes a list."""
    cur = data
    for part in dotted.split("."):
        if isinstance(cur, list) and part.lstrip("-").isdigit():
            cur = cur[int(part)]
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise SourceError(f"no '{part}' in {dotted}")
    return cur


def bare(value):
    """A value as a Figures-table cell: strings as-is, everything else as JSON."""
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("key", help="the source key, e.g. knowledge.ownership")
    ap.add_argument("--config", help="config file (default: HELM_CONFIG, then local, then example)")
    ap.add_argument("--get", metavar="PATH", help="print one value at a dotted path")
    ap.add_argument("--count", metavar="PATH", help="print the length of the list at a dotted path")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        data = load(args.key, args.config)
        if args.get:
            print(bare(get_path(data, args.get)))
        elif args.count:
            value = get_path(data, args.count)
            if not isinstance(value, (list, dict)):
                raise SourceError(f"{args.count} is not a list")
            print(len(value))
        else:
            print(json.dumps(data, indent=2, ensure_ascii=False))
    except (SourceError, IndexError) as e:
        print(f"load-source: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
