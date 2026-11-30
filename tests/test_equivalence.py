#!/usr/bin/env python3
"""Prove the source-key rewrite didn't drop or widen any skill's inputs.

For every skill, compare two sets of files:

  before — the mock-data paths the skill named before the config change,
           read from git at the base commit (default 49b3387, the last commit
           before the change), expanded against mock-data/ on disk.
  after  — the source keys in the skill's "Data it reads" section now,
           resolved through a config (default helm.config.example.toml).

The two sets must be identical, apart from the files of allowed keys. A skill may
read all of a key that is listed for it in ALLOWED_WIDENING below (each entry must
actually widen the skill, so the list can't rot), or of a plan key: a key defined
in docs/SOURCES.md now that did not exist at PLAN_BASE (57efcc6, before
plans/riva-todo-features.md), which no old skill text can have meant. Because the
allowances are keys, not files, a new fixture file under an allowed key is not a
widening. Dropping an input is still a failure, and so is an old single-file read
that now pulls in a whole multi-file key not allowed for that skill.

Usage:
    python tests/test_equivalence.py [--base REF] [--plan-base REF] [--config PATH] [--verbose]

Exit code 0 if every skill matches, 1 otherwise. Standard library only.
"""

import argparse
import importlib.util
import re
import subprocess
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_config", REPO / "scripts" / "check-config.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

BASE = "49b3387"
PLAN_BASE = "57efcc6"  # the last commit before plans/riva-todo-features.md added keys

# Inputs the old text named in words the path regex can't see.
BEFORE_EXTRA = {
    "operating-rhythm": ["mock-data/retros/*.md"],  # "`.../oncall-rota.json` + retros"
}

# Deliberate widenings, by source key: the skill may now read the whole key. The old
# skill read one mock file by its mock name (or didn't read the key at all); the new
# one names the whole source and describes the record, so it works on real data.
# Listed as keys, not files, so a new fixture file under an allowed key (a fourth
# post-mortem) is covered and a new file under any other key still fails. Each entry
# must actually widen the skill (new files, or a whole multi-file key where the old
# text named one file), so the list can't rot. Keys added by the plan are allowed
# the same way without being listed (see plan_keys).
ALLOWED_WIDENING = {
    # Was INC-247.md only; now all of `incidents.postmortems`. `initiatives` is a glob
    # key that holds one file today, so only the key-level check can see it widen.
    "security-posture": {"incidents.postmortems", "initiatives"},
    # E3 (plans/riva-todo-features.md): flow-audit reads each assignee's team from
    # `career.engineers` to flag work done outside the ticket's team (team-level only).
    "flow-audit": {"career.engineers"},
    # plans/riva-todo-features.md E16: "who books which meetings" splits calendar
    # organizers into engineering (squad leads in `org`, engineers in
    # `career.engineers`) vs outside engineering.
    "operating-rhythm": {"org", "career.engineers", "initiatives"},
    # plans/riva-todo-features.md E13: manager mode's 30-day insights read the support
    # backlog (an old key exec-brief never read before) for themes and quick wins.
    "exec-brief": {"support.tickets"},
    # plans/riva-todo-features.md E4: the hours mode needs the roster (person moves)
    # and the on-call rota (on-call hours inside the window).
    # ROADMAP item 2: the hours window falls back to the release freeze event in
    # `calendar.business-events` when neither the arguments nor the hours view give one.
    "capacity-plan": {"career.engineers", "incidents.oncall-rota", "calendar.business-events"},
    # ROADMAP item 2: on-call cover names the release freeze from `calendar.business-events`
    # (it used to sit in private `people.leave`).
    "incident-review": {"calendar.business-events"},
    # ROADMAP item 5: flake rate per team and repo, worst tests, quarantine.
    "quality-review": {"quality.flaky-tests"},
    # E8: the requisition business case cites the capacity-in-hours figures, whose
    # script reads the on-call rota and the team roster in org.
    "hiring-kit": {"incidents.oncall-rota", "org"},
    # E7: bus-factor.py takes who is a squad lead (counts 0.5) from org.
    "knowledge-map": {"org"},
    # E21: the paydown check compares a package lead's level with the owning team's
    # engineers, and leaves the squad leads in org out of that comparison.
    # ROADMAP item 5: flaky tests priced as interest on the 1-5 scale.
    "tech-debt": {"career.engineers", "org", "quality.flaky-tests"},
    # ROADMAP item 6: growth-plan's evidence mode cites ADRs the person proposed and
    # retro actions they own (the plan keys it also reads are allowed without a line).
    "growth-plan": {"quality.adr-log", "retros"},
    # Roadmap item 7: vendor-renewals portfolio states cost per engineer, from the
    # engineering headcount in org (internal, not the private career.engineers).
    "vendor-renewals": {"org"},
    # Roadmap item 3, the pull-request key: decision-log PR links resolve to merged /
    # released; flow-audit's merge-to-release time and revert rate per team;
    # ramp-tracker's time to the plan owner's first merged PR.
    "architecture-decision": {"code.pull-requests"},
    "ramp-tracker": {"code.pull-requests"},
    # Roadmap item 4, the customer-impact loop (`support-triage impact`): releases and
    # the PRs they shipped against weekly support tickets, CSAT and escalations.
    "support-triage": {"support.trends", "release.checklists", "code.pull-requests", "incidents.escalations"},
}
ALLOWED_WIDENING["flow-audit"] = ALLOWED_WIDENING["flow-audit"] | {"code.pull-requests"}


def key_files(keys, config):
    """Every file the given source keys resolve to through the config."""
    files = set()
    for k in keys:
        src = config["sources"].get(k)
        if isinstance(src, dict):
            files |= set(cc.resolve_files(src))
    return files


def key_widenings(paths, config):
    """Glob keys that an old single-file path now pulls in whole. A file-set comparison
    can't see this when the glob happens to hold one file (initiatives/ has only
    unified-checkout.json)."""
    single, globbed = [], set()
    for p in paths:
        p = p.replace("<lead-id>", "*")
        if any(ch in p for ch in "*?[") or p.endswith("/"):
            globbed |= expand_before([p])
        else:
            single.append((REPO / p).resolve())
    out = set()
    for k, src in config["sources"].items():
        if not isinstance(src, dict) or src.get("kind") != "glob":
            continue
        files = set(cc.resolve_files(src))
        if any(f in files for f in single) and not files <= globbed:
            out.add(k)
    return out

TOKEN = re.compile(r"`([^`]+)`")
SHORT_PATH = re.compile(r"[\w.-]+(?:/[\w.-]+)+\.(?:json|md)")


def git_show(ref, path):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=REPO,
                       capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else None


def base_skills(ref):
    r = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, ".claude/skills"],
                       cwd=REPO, capture_output=True, text=True)
    return sorted(p for p in r.stdout.split() if p.endswith("/SKILL.md"))


def before_paths(text):
    """mock-data paths named in a skill's old text, including the short forms
    used after a full path on the same line (`flow.json`, `career/engineers.json`)
    and folder-qualified names on any line (`planning/capacity.json`) that exist
    under mock-data/."""
    paths = []
    for line in text.splitlines():
        if "mock-data/" not in line:
            # A folder-qualified fixture name (`planning/capacity.json`) is enough to find
            # the file even with no full path on the line; bare names still need one.
            paths += [f"mock-data/{tok}" for tok in TOKEN.findall(line)
                      if SHORT_PATH.fullmatch(tok) and (REPO / "mock-data" / tok).is_file()]
            continue
        prev_dir = None
        for tok in TOKEN.findall(line):
            if tok.startswith("mock-data/"):
                paths.append(tok)
                prev_dir = tok.rstrip("/").rsplit("/", 1)[0] if not tok.endswith("/") else tok.rstrip("/")
            elif prev_dir and re.search(r"\.(json|md)$", tok):
                paths.append(("mock-data/" + tok) if "/" in tok else f"{prev_dir}/{tok}")
    return paths


# Files of source keys added after the base (set in main). An old folder glob such as
# `mock-data/incidents/*` would otherwise count a new key's fixture as read before.
NEW_KEY_FILES = set()


def new_key_files(config, ref):
    """Files of every file/glob/docs key none of whose files existed at `ref`: a key
    added after the base, which no old skill text can have meant."""
    out = set()
    for src in config["sources"].values():
        if not isinstance(src, dict) or src.get("kind") not in ("file", "glob", "docs"):
            continue
        files = set(cc.resolve_files(src))
        try:
            rels = [f.relative_to(REPO).as_posix() for f in files]
        except ValueError:
            continue
        if rels and all(git_show(ref, r) is None for r in rels):
            out |= files
    return out


def expand_before(paths):
    files = set()
    for p in paths:
        p = p.replace("<lead-id>", "*")
        if p.endswith("/"):
            p += "*"
        if any(ch in p for ch in "*?["):
            files |= {f.resolve() for f in REPO.glob(p) if f.is_file()} - NEW_KEY_FILES
        elif (REPO / p).is_file():
            files.add((REPO / p).resolve())
        else:
            raise SystemExit(f"old path does not exist on disk: {p}")
    return files


def after_files(text, config, keys):
    refs, _ = cc.skill_refs(text)
    files = set()
    for ref in refs:
        for k in cc.expand_ref(ref, keys):
            src = config["sources"].get(k)
            if src:
                files |= set(cc.resolve_files(src))
    return files


def rel(paths):
    return sorted(p.relative_to(REPO).as_posix() for p in paths)


def plan_keys(keys, ref=PLAN_BASE):
    """Keys in docs/SOURCES.md now that were not there at `ref` (added by the plan)."""
    old = git_show(ref, "docs/SOURCES.md")
    if old is None:
        raise SystemExit(f"git can't show {ref}:docs/SOURCES.md (a shallow clone?)")
    old_keys = {m.group(1) for line in old.splitlines() if (m := cc.KEY_HEADING.match(line))}
    return set(keys) - old_keys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--plan-base", default=PLAN_BASE)
    ap.add_argument("--config", default=str(cc.EXAMPLE_CONFIG))
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    with open(args.config, "rb") as f:
        config = tomllib.load(f)
    keys = cc.load_source_keys()
    new_keys = plan_keys(keys, args.plan_base)
    NEW_KEY_FILES.clear()
    NEW_KEY_FILES.update(new_key_files(config, args.base))
    old_skills = base_skills(args.base)
    if not old_skills:
        print(f"no skills found at {args.base}")
        return 1
    new_skills = {f.parent.name for f in cc.skill_files()}

    failures = 0
    print(f"{'skill':<22} {'before':>6} {'after':>6}  result")
    print("-" * 50)
    for path in old_skills:
        skill = Path(path).parent.name
        old = git_show(args.base, path) or ""
        before = expand_before(before_paths(old) + BEFORE_EXTRA.get(skill, []))
        if skill not in new_skills:
            print(f"{skill:<22} {len(before):>6} {'-':>6}  FAIL (skill removed)")
            failures += 1
            continue
        new = (REPO / path).read_text(encoding="utf-8")
        after = after_files(new, config, keys)
        allowed_keys = ALLOWED_WIDENING.get(skill, set())
        refs, _ = cc.skill_refs(new)
        after_keys = {k for r in refs for k in cc.expand_ref(r, keys)}
        used_plan_keys = sorted(after_keys & new_keys)
        # One rule for both allowances: the skill may read all of an allowed key.
        allowed = key_files((allowed_keys | set(used_plan_keys)) & after_keys, config)
        dropped = before - after
        widened = after - before - allowed
        old_paths = before_paths(old) + BEFORE_EXTRA.get(skill, [])
        kw = key_widenings(old_paths, config) & after_keys - new_keys
        key_widened = kw - allowed_keys
        # A listed key must widen the skill: new files, or a whole key the old text named one file of.
        unused = {k for k in allowed_keys
                  if k not in after_keys or not (key_files({k}, config) - before or k in kw)}
        ok = not (dropped or widened or unused or key_widened)
        note = "ok" + (" (allowed widening)" if allowed_keys and ok else "")
        if used_plan_keys and ok:
            note += f" (+ plan keys: {', '.join(used_plan_keys)})"
        print(f"{skill:<22} {len(before):>6} {len(after):>6}  {note if ok else 'FAIL'}")
        if not ok:
            failures += 1
            for label, s in (("dropped", dropped), ("widened", widened)):
                for p in rel(s):
                    print(f"    {label}: {p}")
            for k in sorted(key_widened):
                print(f"    widened to whole key (old text named one file): {k}")
            for k in sorted(unused):
                print(f"    allowance not used: {k}")
        elif args.verbose:
            for p in rel(after):
                print(f"    {p}")
    print()
    print(f"{len(old_skills) - failures}/{len(old_skills)} skills match")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
