"""Shared helpers for the g5 governance feature tests (E11, E12, E20, N6, N7). Not a test file."""

from helm_test_support import REPO, run_script

EXAMPLE = REPO / "helm.config.example.toml"
BASELINE = REPO / "tests" / "baseline"
SKILLS = REPO / ".claude" / "skills"


def claims(report):
    return run_script("claims-check", report, "--config", EXAMPLE)


def drift(report):
    return run_script("drift-check", report, "--dir", BASELINE, "--config", EXAMPLE)


def share(report, audience="leads"):
    return run_script("share-check", report, "--share", audience, "--config", EXAMPLE)


def fact(script, *args):
    code, out, err = run_script(script, *args, "--config", EXAMPLE)
    assert code == 0, f"{script} {args}: exit {code}: {err}"
    return out.strip()


def skill_text(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def data_keys(name):
    """The lines of a skill's '## Data it reads' section."""
    lines, inside = [], False
    for line in skill_text(name).splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## Data it reads"
            continue
        if inside:
            lines.append(line)
    return "\n".join(lines)
