"""Read the parts of a Helm report that the trust scripts check (imported, not run).

Every report opens with the header from templates/_header.md:

    # <Title>

    Config: example · As of: 2026-09-01 · Tier: internal
    Sources: `incidents.escalations`, `work.tickets`

and a report that computes figures ends with a `## Figures` table whose columns
are Fact id | Figure | Value | Source | Check. claims-check.py, drift-check.py and
share-check.py use parse_report() to read them. Standard library only.
"""

import os
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG_LABELS = {  # the header's `Config:` words (CLAUDE.md rule 7) and the files they mean
    "example": REPO / "helm.config.example.toml",
    "local": REPO / "helm.config.local.toml",
}

BACKTICK = re.compile(r"`([^`]+)`")
FIELD = {
    "config": re.compile(r"\bConfig:\s*([^·|]+?)\s*(?:[·|]|$)"),
    "as_of": re.compile(r"\bAs of:\s*([^·|]+?)\s*(?:[·|]|$)"),
    "tier": re.compile(r"\bTier:\s*([A-Za-z]+)"),
}
NUMBER = re.compile(r"^[-+]?(\d{1,3}(,\d{3})+|\d+)?(\.\d+)?$")
COLUMNS = {"fact id": "fact_id", "figure": "figure", "value": "value", "source": "source", "check": "check"}
REQUIRED_COLUMNS = ("fact id", "value", "check")  # what claims-check and drift-check need per row


def unwrap(cell):
    """A table cell without its surrounding spaces and one pair of backticks."""
    cell = cell.strip()
    if len(cell) >= 2 and cell[0] == cell[-1] == "`" and cell.count("`") == 2:
        return cell[1:-1].strip()
    return cell


def split_row(line):
    """The cells of a Markdown table row; `\\|` is a literal pipe inside a cell."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    cells = re.split(r"(?<!\\)\|", body)
    return [c.replace("\\|", "|") for c in cells]


def parse_report(text):
    """{title, config, as_of, tier, sources[], header, sources_text, figures[],
    figures_found, figures_problems[], figures_tables[]} from a report's text.

    `sources` is every backticked key on every `Sources:` line of the header, and on
    the lines a long Sources line wraps onto (up to a blank line or another field),
    in order, without repeats. `header` is the text before the first `## ` heading and
    `sources_text` the text of those Sources lines, so share-check can find a key
    written without backticks (HB-117). Each figure is {fact_id, figure, value,
    source, check, line, cells}, from every table in the Figures section (outer
    pipes optional); `cells` is every cell of the row, whatever its column is headed
    (HB-116). `figures_tables` is (line, [column name or None, ...]) for each table.
    `figures_problems` lists what couldn't be read: a table header without a
    Fact id, Value or Check column. Missing header fields are None; a report with
    no `## Figures` heading has figures_found False.
    """
    lines = text.splitlines()
    out = {"title": None, "config": None, "as_of": None, "tier": None, "sources": [],
           "header": "", "sources_text": "",
           "figures": [], "figures_found": False, "figures_problems": [], "figures_tables": []}
    header_lines, sources_lines = [], []
    in_sources = False  # inside a Sources: line that may wrap onto the next lines
    for line in lines:  # the header: everything before the first "## " heading
        if line.startswith("## "):
            break
        header_lines.append(line)
        if line.startswith("# ") and out["title"] is None:
            out["title"] = line[2:].strip()
            in_sources = False
            continue
        is_field = False
        for name, pat in FIELD.items():
            m = pat.search(line)
            if m:
                is_field = True
                if out[name] is None:
                    out[name] = m.group(1).strip()
        if line.strip().startswith("Sources:"):
            # every Sources: line counts, not only the first (HB-100)
            in_sources = True
            sources_lines.append(line)
            out["sources"] += [k for k in BACKTICK.findall(line) if k not in out["sources"]]
        elif in_sources and line.strip() and not is_field and not line.startswith("#"):
            # a wrapped Sources line: its keys are sources too (HB-100)
            sources_lines.append(line)
            out["sources"] += [k for k in BACKTICK.findall(line) if k not in out["sources"]]
        else:
            in_sources = False
    out["header"] = "\n".join(header_lines)
    out["sources_text"] = "\n".join(sources_lines)
    start = next((i for i, l in enumerate(lines) if l.strip().lower() == "## figures"), None)
    if start is None:
        return out
    out["figures_found"] = True
    # Every table in the section is read, each under its own header row, and a table
    # line need not start with `|` (GFM allows no outer pipes). A table without the
    # columns a check needs is a problem, never a set of rows quietly left out (HB-113).
    header = None
    for n in range(start + 1, len(lines)):
        line = lines[n]
        if line.startswith("## "):
            break
        if not is_table_line(line):
            header = None  # a blank or prose line ends the table; the next one has its own header
            continue
        cells = [unwrap(c) for c in split_row(line)]
        if header is None:
            header = [COLUMNS.get(c.lower()) for c in cells]
            out["figures_tables"].append((n + 1, header))
            missing = [c for c in REQUIRED_COLUMNS if COLUMNS[c] not in header]
            if missing:
                out["figures_problems"].append(
                    f"the Figures table at line {n + 1} has no {', '.join(repr(c.capitalize()) for c in missing)} "
                    "column (the template's columns are Fact id | Figure | Value | Source | Check), "
                    "so its rows can't be checked")
            continue
        if all(re.fullmatch(r":?-{3,}:?", c.strip()) for c in cells if c.strip()):
            continue  # the |---|---| row
        row = {name: (cells[i] if i < len(cells) else "") for i, name in enumerate(header) if name}
        row["line"] = n + 1
        row["cells"] = cells
        out["figures"].append(row)
    return out


def is_table_line(line):
    """True for a Markdown table line: it starts with `|`, or has an unescaped `|` in it."""
    body = line.strip()
    return bool(body) and (body.startswith("|") or re.search(r"(?<!\\)\|", body) is not None)


def figure_keys(figure):
    """The source keys a Figures row cites: its backticked keys, else the bare cell split on commas."""
    cell = figure.get("source") or ""
    keys = BACKTICK.findall(cell) or [k for k in (c.strip() for c in cell.split(",")) if k]
    return [k.strip() for k in keys if k.strip()]


def mentioned_keys(text, known, bare_words=False):
    """The known source keys `text` names, in order, without repeats (HB-116, HB-117).

    A key counts when it is a whole backticked span, or appears inside one or in plain
    text as a whole word: not part of a longer name (`work.tickets` is not found in
    `work.tickets-history` or `people.names.json`). A key without a dot (`okrs`,
    `meetings`, `org`) is also an ordinary word, so outside backticks it counts only
    when `bare_words` is set (a Sources line, where every word is meant as a key).
    """
    spans = set(s.strip() for s in BACKTICK.findall(text))
    found = []
    for key in sorted(known, key=lambda k: text.find(k) if k in text else len(text)):
        if key in spans:
            found.append(key)
            continue
        if "." not in key and not bare_words:
            continue
        if re.search(r"(?<![\w.-])" + re.escape(key) + r"(?![\w-]|\.\w)", text):
            found.append(key)
    return found


def config_file(header_value):
    """The config file a header's `Config:` value names: `example`, `local`, or a path
    (a relative one is from the repo root). None if the value is empty."""
    value = (header_value or "").strip().strip("`'\"").strip()
    if not value:
        return None
    path = CONFIG_LABELS.get(value.lower()) or Path(value)
    return path if path.is_absolute() else REPO / path


def config_matches(header_value, config_path):
    """True when the header's `Config:` value names the file at `config_path` (HB-114)."""
    named = config_file(header_value)
    if named is None:
        return False
    same = lambda p: os.path.normcase(str(Path(p).resolve()))  # noqa: E731
    return same(named) == same(config_path)


class ReportError(Exception):
    """A report file that can't be read as text; the message says why (HB-105)."""


def read_report(path):
    """parse_report() of the file at `path` (UTF-8, a BOM is fine); ReportError if it can't be read."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise ReportError(f"can't read {path}: not UTF-8 text ({e.reason} at byte {e.start}); save it as UTF-8") from None
    except OSError as e:
        raise ReportError(f"can't read {path}: {e.strerror or e}") from None
    return parse_report(text)


def as_number(text):
    t = text.strip()
    if t and NUMBER.match(t) and any(ch.isdigit() for ch in t):
        return float(t.replace(",", ""))
    return None


def same_value(a, b):
    """Values compare as text after trimming; two numbers compare numerically (12 == 12.0 == 12.00)."""
    a, b = str(a).strip(), str(b).strip()
    na, nb = as_number(a), as_number(b)
    if na is not None and nb is not None:
        return na == nb
    return a == b
