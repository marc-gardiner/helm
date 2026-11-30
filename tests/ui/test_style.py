"""The UI's colours are readable in light and dark mode: every text-on-fill pairing in style.css
has a WCAG contrast of at least 4.5:1 (usability.md U7: white on the dark-mode --private and
--accent fills was 2.28:1 and 2.49:1). Reads ui/static/style.css; no browser needed."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CSS = REPO / "ui" / "static" / "style.css"
AA = 4.5

# (what, foreground selector, background selector): each colour comes from that rule's
# `color` / `background` declaration, its var(--x) resolved with the scheme's tokens.
PAIRS = [
    ("page text", "html", "html"),
    ("muted text on the page", ".muted", "html"),
    ("muted text on a panel", ".muted", ".panel"),
    ("links", "a", "html"),
    ("primary buttons (Run, Approve and run)", "button.primary", "button.primary"),
    ("primary button, hovered", "button.primary:hover:not(:disabled)", "button.primary"),
    ("the private band", ".private-band", ".private-band"),
    ("the REAL DATA banner", ".realdata", ".realdata"),
    ("the REAL DATA banner's muted text", ".realdata .muted", ".realdata"),
    ("error boxes", ".error", ".error"),
    ("the active nav link", "#nav a.active", "#nav a.active"),
    ("a plain badge", ".badge", ".badge"),
    ("the config badge", ".badge.config", ".badge.config"),
    ("private tier badge", ".tier-private", ".tier-private"),
    ("internal tier badge", ".tier-internal", ".tier-internal"),
    ("shareable tier badge", ".tier-shareable", ".tier-shareable"),
    ("ok badge", ".status-ok", ".status-ok"),
    ("failing badge", ".status-wrong", ".status-wrong"),
    ("warning badge", ".status-duplicate", ".status-duplicate"),
    ("checking badge", ".status-checking", ".status-checking"),
    ("table headers", "th", "th"),
    ("the figure explorer's needs-an-argument note", ".fig-needs", ".fig-needs"),
]


def strip_comments(text):
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def tokens(block):
    return dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", block))


def schemes(css):
    """{"light": tokens, "dark": tokens}: the first :root block, then the dark media query's on top."""
    light = tokens(re.search(r":root\s*\{([^}]*)\}", css).group(1))
    dark_block = re.search(r"@media\s*\(prefers-color-scheme:\s*dark\)\s*\{\s*:root\s*\{([^}]*)\}", css)
    return {"light": light, "dark": {**light, **tokens(dark_block.group(1))}}


def rules(css):
    """selector -> {property: value}, later declarations winning (as the cascade does for one
    selector). @media blocks other than the colour scheme are skipped: they only change layout."""
    css = re.sub(r"@media\s*\(prefers-color-scheme:[^{]*\{\s*:root\s*\{[^}]*\}\s*\}", "", css)
    out = {}
    for sel_text, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if "@media" in sel_text:
            sel_text = sel_text.split("{")[-1]
        decls = dict((k.strip().lower(), v.strip()) for k, v in re.findall(r"([\w-]+)\s*:\s*([^;]+)", body))
        for sel in sel_text.split(","):
            sel = " ".join(sel.split())
            out.setdefault(sel, {}).update(decls)
    return out


def resolve(value, toks):
    for _ in range(5):
        m = re.search(r"var\((--[\w-]+)\)", value)
        if not m:
            break
        value = value.replace(m.group(0), toks[m.group(1)].strip())
    m = re.search(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", value)
    if not m:
        raise ValueError(f"no colour in {value!r}")
    h = m.group(0)[1:]
    return "#" + ("".join(c * 2 for c in h) if len(h) == 3 else h).lower()


def luminance(hex_colour):
    def ch(x):
        x /= 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class Contrast(unittest.TestCase):
    def test_luminance_formula(self):
        self.assertAlmostEqual(contrast("#ffffff", "#000000"), 21.0, places=3)
        self.assertAlmostEqual(contrast("#ffffff", "#ff8a80"), 2.28, places=2)  # the U7 measurement

    def test_every_text_on_fill_pairing_is_at_least_4_5(self):
        css = strip_comments(CSS.read_text(encoding="utf-8"))
        all_rules = rules(css)
        failures = []
        for scheme, toks in schemes(css).items():
            for what, fg_sel, bg_sel in PAIRS:
                fg_rule, bg_rule = all_rules.get(fg_sel, {}), all_rules.get(bg_sel, {})
                fg = fg_rule.get("color")
                bg = bg_rule.get("background") or bg_rule.get("background-color")
                if fg is None or bg is None:
                    failures.append(f"{scheme}: {what}: no color/background in {fg_sel!r} / {bg_sel!r}")
                    continue
                ratio = contrast(resolve(fg, toks), resolve(bg, toks))
                if ratio < AA:
                    failures.append(f"{scheme}: {what}: {resolve(fg, toks)} on {resolve(bg, toks)} is {ratio:.2f}:1")
        self.assertEqual(failures, [], "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
