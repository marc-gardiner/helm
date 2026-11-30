"""A small Markdown renderer for the subset Helm reports use (plans/helm-ui.md, "Stack").

Headings, paragraphs, tables (with `<br/>` in cells), bullet and numbered lists
(nested by indent), `- [ ]` / `- [x]` task items, blockquotes, fenced code, horizontal
rules, and inline bold, italics, code spans and links.

Report text comes from source data (ticket titles, transcript lines), so ALL HTML is
escaped except a line break (`<br>`, `<br/>`, `<br />`). Links keep only `http:`,
`https:`, `#anchor` and relative targets; anything else (`javascript:`, `data:` …)
becomes plain text. A ```mermaid block becomes `<pre class="mermaid">` holding the
escaped diagram source; the front end draws it with the vendored mermaid.min.js and
shows it as code if it fails (decision 1). Standard library only.
"""

import html
import re

BR = re.compile(r"<br\s*/?>", re.IGNORECASE)
FENCE = re.compile(r"^(\s{0,3})(`{3,}|~{3,})\s*([^`\s]*)")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
HR = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
ITEM = re.compile(r"^(\s*)([-*+]|\d{1,9}[.)])\s+(.*)$")
TASK = re.compile(r"^\[([ xX])\]\s+(.*)$")
QUOTE = re.compile(r"^\s{0,3}>\s?(.*)$")
SEP_CELL = re.compile(r"^\s*:?-+:?\s*$")
CODE_SPAN = re.compile(r"(`+)(.+?)\1", re.DOTALL)
LINK = re.compile(r"\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(\s*<?([^()\s<>]*(?:\([^()\s]*\)[^()\s<>]*)*)>?(?:\s+\"[^\"]*\")?\s*\)")
# Emphasis can't run past its own delimiter: a span stops at the next ** / __ (bold) or * / _
# (italics), so an opener that never closes fails at once instead of scanning to the end of the
# paragraph. That keeps rendering linear: "*a " * 30000 took 25-40 s with a lazy (.+?).
BOLD = re.compile(r"(\*\*|__)(?=\S)((?:(?!\1).)+?)(?<=\S)\1")
ITALIC_STAR = re.compile(r"(?<![\w*])\*(?=[^\s*])([^*]+?)(?<=[^\s*])\*(?![\w*])")
ITALIC_UNDER = re.compile(r"(?<![\w])_(?=[^\s_])([^_]+?)(?<=[^\s_])_(?![\w])")
SCHEME = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*):")
OTHER_HOST = re.compile(r"^[\\/]{2}")  # //host, /\host, \/host, \\host: a browser reads \ as / there
MAX_QUOTE_DEPTH = 32  # `>` nested deeper than this is shown as text, not as more boxes (no RecursionError)
TOKEN = re.compile(r"\x00(\d+)\x00")


def esc(text):
    return html.escape(text, quote=True)


def safe_href(url):
    """The link target if it is http(s), an #anchor or relative; else None."""
    url = url.strip()
    # browsers ignore tabs, newlines and control characters inside a scheme ("java\tscript:")
    probe = re.sub(r"[\x00-\x20\x7f]", "", url)
    if not probe:
        return None
    m = SCHEME.match(probe)
    if m:
        return url if m.group(1).lower() in ("http", "https") else None
    if OTHER_HOST.match(probe):
        return None  # protocol-relative, in any mix of / and \: another host
    return url


def slug(text):
    s = re.sub(r"<[^>]+>", "", text)
    s = html.unescape(s).lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"\s+", "-", s.strip())[:80] or "section"


# -- inline ------------------------------------------------------------------

def inline(text):
    """One line or cell of Markdown text as safe HTML."""
    text = text.replace("\x00", "")
    tokens = []

    def keep(fragment):
        tokens.append(fragment)
        return f"\x00{len(tokens) - 1}\x00"

    text = CODE_SPAN.sub(lambda m: keep(f"<code>{esc(m.group(2).strip())}</code>"), text)
    text = BR.sub(lambda m: keep("<br/>"), text)

    def link(m):
        label, target = m.group(1), m.group(2)
        href = safe_href(target)
        inner = inline(label)  # placeholders of this level are restored below
        if href is None:
            return keep(f'<span class="link-refused" title="link removed: not http(s), #anchor or relative">'
                        f"{inner}</span>")
        external = bool(SCHEME.match(href.strip()))
        extra = ' rel="noopener noreferrer" target="_blank"' if external else ""
        return keep(f'<a href="{esc(href)}"{extra}>{inner}</a>')

    text = LINK.sub(link, text)
    text = esc(text)
    text = BOLD.sub(lambda m: f"<strong>{m.group(2)}</strong>", text)
    text = ITALIC_STAR.sub(lambda m: f"<em>{m.group(1)}</em>", text)
    text = ITALIC_UNDER.sub(lambda m: f"<em>{m.group(1)}</em>", text)
    while TOKEN.search(text):
        text = TOKEN.sub(lambda m: tokens[int(m.group(1))], text)
    return text


# -- tables ------------------------------------------------------------------

def split_cells(line):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    # a pipe inside a code span is still a cell break in GFM unless escaped
    return [c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", body)]


def is_table_line(line):
    body = line.strip()
    return bool(body) and (body.startswith("|") or re.search(r"(?<!\\)\|", body) is not None)


def is_separator(line):
    if not is_table_line(line):
        return False
    cells = split_cells(line)
    return bool(cells) and all(SEP_CELL.match(c) for c in cells)


def render_table(lines):
    head = split_cells(lines[0])
    aligns = []
    for c in split_cells(lines[1]):
        c = c.strip()
        aligns.append("center" if c.startswith(":") and c.endswith(":") else
                      "right" if c.endswith(":") else "left" if c.startswith(":") else None)
    n = len(head)

    def cell(tag, text, i):
        a = aligns[i] if i < len(aligns) and aligns[i] else None
        style = f' style="text-align:{a}"' if a else ""
        return f"<{tag}{style}>{inline(text)}</{tag}>"

    out = ["<table>", "<thead><tr>" + "".join(cell("th", h, i) for i, h in enumerate(head)) + "</tr></thead>",
           "<tbody>"]
    for line in lines[2:]:
        cells = split_cells(line)
        cells = (cells + [""] * n)[:n] if n else cells
        out.append("<tr>" + "".join(cell("td", c, i) for i, c in enumerate(cells)) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


# -- lists -------------------------------------------------------------------

def render_list(items):
    """items: [(indent, ordered, text)]. Nested by indent."""
    out, stack = [], []  # stack of [indent, tag, li_open]
    for indent, ordered, text in items:
        tag = "ol" if ordered else "ul"
        while stack and indent < stack[-1][0]:
            close_list(out, stack)
        if stack and indent == stack[-1][0] and tag != stack[-1][1]:
            close_list(out, stack)
        if not stack or indent > stack[-1][0]:
            out.append(f"<{tag}>")
            stack.append([indent, tag, False])
        elif stack[-1][2]:
            out.append("</li>")
        task = TASK.match(text)
        if task:
            checked = " checked" if task.group(1) in "xX" else ""
            out.append(f'<li class="task"><input type="checkbox" disabled{checked}> {inline(task.group(2))}')
        else:
            out.append(f"<li>{inline(text)}")
        stack[-1][2] = True
    while stack:
        close_list(out, stack)
    return "".join(out)


def close_list(out, stack):
    indent, tag, li_open = stack.pop()
    if li_open:
        out.append("</li>")
    out.append(f"</{tag}>")


# -- blocks ------------------------------------------------------------------

def render(text):
    """Markdown text → HTML string (safe to set as innerHTML)."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").split("\n")
    return "\n".join(blocks(lines))


def blocks(lines, depth=0):
    out, i, n = [], 0, len(lines)
    para = []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(p.strip() for p in para)) + "</p>")
            para.clear()

    while i < n:
        line = lines[i]
        if not line.strip():
            flush()
            i += 1
            continue
        m = FENCE.match(line)
        if m:
            flush()
            fence, lang = m.group(2), m.group(3).lower()
            body, i = [], i + 1
            while i < n and not re.match(r"^\s{0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*$",
                                         lines[i]):
                body.append(lines[i])
                i += 1
            i += 1  # the closing fence (or the end)
            code = esc("\n".join(body))
            if lang == "mermaid":
                out.append(f'<pre class="mermaid">{code}</pre>')
            else:
                cls = f' class="language-{esc(lang)}"' if lang else ""
                out.append(f"<pre><code{cls}>{code}</code></pre>")
            continue
        m = HEADING.match(line)
        if m:
            flush()
            level, body = len(m.group(1)), inline(m.group(2))
            out.append(f'<h{level} id="h-{esc(slug(body))}">{body}</h{level}>')  # prefixed: no clash with the page's ids
            i += 1
            continue
        if HR.match(line):
            flush()
            out.append("<hr>")
            i += 1
            continue
        if QUOTE.match(line):
            flush()
            quoted = []
            while i < n and lines[i].strip() and QUOTE.match(lines[i]):
                quoted.append(QUOTE.match(lines[i]).group(1))
                i += 1
            if depth + 1 >= MAX_QUOTE_DEPTH:  # too deep to nest again: the rest as one paragraph of text
                inner = "<p>" + inline(" ".join(q.strip() for q in quoted)) + "</p>"
            else:
                inner = "\n".join(blocks(quoted, depth + 1))
            out.append("<blockquote>" + inner + "</blockquote>")
            continue
        if is_table_line(line) and i + 1 < n and is_separator(lines[i + 1]):
            flush()
            rows = [line, lines[i + 1]]
            i += 2
            while i < n and is_table_line(lines[i]) and not FENCE.match(lines[i]):
                rows.append(lines[i])
                i += 1
            out.append(render_table(rows))
            continue
        m = ITEM.match(line)
        if m:
            flush()  # a list may interrupt a paragraph (GFM)
            items = []
            while i < n:
                cur = lines[i]
                im = ITEM.match(cur)
                if im and not HR.match(cur):
                    items.append((len(im.group(1).expandtabs(4)), im.group(2)[0].isdigit(), im.group(3)))
                    i += 1
                elif cur.strip() and items and (cur[:1].isspace() or not starts_block(cur, lines, i)):
                    indent, ordered, prev = items[-1]
                    items[-1] = (indent, ordered, prev + " " + cur.strip())  # a wrapped item line
                    i += 1
                elif not cur.strip() and i + 1 < n and ITEM.match(lines[i + 1]) and items:
                    i += 1  # a blank line between items keeps the list going
                else:
                    break
            out.append(render_list(items))
            continue
        para.append(line)
        i += 1
    flush()
    return out


def starts_block(line, lines, i):
    """True when `line` starts a block of its own (so it can't continue a paragraph or list item)."""
    return bool(FENCE.match(line) or HEADING.match(line) or HR.match(line) or QUOTE.match(line)
                or (is_table_line(line) and i + 1 < len(lines) and is_separator(lines[i + 1])))
