# {Title}

Config: {example | local | path} · As of: {YYYY-MM-DD} · Tier: {private | internal | shareable}
Sources: {`key`, `key`, ...}

> Every report opens with this block, then the summary. Fill every `{…}`.
> - **Config**: `example`, `local`, or the path when `HELM_CONFIG` is set.
> - **As of**: the config's `today`, or the real date.
> - **Tier**: the strictest tier (private > internal > shareable) of the keys in
>   `Sources`, from each key's `Tier:` line in `docs/SOURCES.md`.
> - **Sources**: every key the report read, in backticks.
> Delete this note.

## Summary
- **Main finding:** {one or two sentences}
- **Headline numbers:** {figure — value (`source.key`); one per number, each in the Figures table}
- **Decisions asked for:** {decision, who decides, by when — or "none"}
- **Open questions:** {question, who can answer — or "none"}

{The report's own sections go here.}

## Figures

> Only when the report states computed numbers. One row per number. `Fact id` is a
> stable dotted id: the same fact gets the same id in every run and every report.
> `Check` is empty, or a command starting `python scripts/` that prints only the
> value (e.g. `python scripts/load-source.py <key> --get <path>`). Then run
> `python scripts/claims-check.py <report>` and `python scripts/drift-check.py <report>`.
> Delete this note.

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| {area.fact} | {what it counts} | {value} | `{source.key}` | `{python scripts/... or empty}` |
