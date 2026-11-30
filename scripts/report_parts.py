"""Read the parts of a Helm report that the trust scripts check (imported, not run).

Every report opens with the header from templates/_header.md:

    # <Title>

    Config: example · As of: 2026-09-01 · Tier: internal
    Sources: `incidents.escalations`, `work.tickets`

and a report that computes figures ends with a `## Figures` table whose columns
are Fact id | Figure | Value | Source | Check. claims-check.py, drift-check.py and
share-check.py use parse_report() to read them. Standard library only.
"""

import re
from pathlib import Path

BACKTICK = re.compile(r"`([^`]+)`")
FIELD = {
    "config": re.compile(r"\bConfig:\s*([^·|]+?)\s*(?:[·|]|$)"),
    "as_of": re.compile(r"\bAs of:\s*([^·|]+?)\s*(?:[·|]|$)"),
    "tier": re.compile(r"\bTier:\s*([A-Za-z]+)"),
}
NUMBER = re.compile(r"^[-+]?(\d{1,3}(,\d{3})+|\d+)?(\.\d+)?$")
COLUMNS = {"fact id": "fact_id", "figure": "figure", "value": "value", "source": "source", "check": "check"}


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
    """{title, config, as_of, tier, sources[], figures[], figures_found} from a report's text.

    `sources` is every backticked key on every `Sources:` line of the header, and on
    the lines a long Sources line wraps onto (up to a blank line or another field),
    in order, without repeats. Each figure is {fact_id, figure, value, source, check,
    line}. Missing header fields are None; a report with no `## Figures` heading has
    figures_found False.
    """
    lines = text.splitlines()
    out = {"title": None, "config": None, "as_of": None, "tier": None, "sources": [],
           "figures": [], "figures_found": False}
    in_sources = False  # inside a Sources: line that may wrap onto the next lines
    for line in lines:  # the header: everything before the first "## " heading
        if line.startswith("## "):
            break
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
            out["sources"] += [k for k in BACKTICK.findall(line) if k not in out["sources"]]
        elif in_sources and line.strip() and not is_field and not line.startswith("#"):
            # a wrapped Sources line: its keys are sources too (HB-100)
            out["sources"] += [k for k in BACKTICK.findall(line) if k not in out["sources"]]
        else:
            in_sources = False
    start = next((i for i, l in enumerate(lines) if l.strip().lower() == "## figures"), None)
    if start is None:
        return out
    out["figures_found"] = True
    header = None
    for n in range(start + 1, len(lines)):
        line = lines[n]
        if line.startswith("## "):
            break
        if not line.strip().startswith("|"):
            if header is not None and line.strip():
                break
            continue
        cells = [unwrap(c) for c in split_row(line)]
        if header is None:
            header = [COLUMNS.get(c.lower()) for c in cells]
            continue
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue  # the |---|---| row
        row = {name: (cells[i] if i < len(cells) else "") for i, name in enumerate(header) if name}
        row["line"] = n + 1
        out["figures"].append(row)
    return out


def figure_keys(figure):
    """The source keys a Figures row cites: its backticked keys, else the bare cell split on commas."""
    cell = figure.get("source") or ""
    keys = BACKTICK.findall(cell) or [k for k in (c.strip() for c in cell.split(",")) if k]
    return [k.strip() for k in keys if k.strip()]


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
