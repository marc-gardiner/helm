<!-- vendor-renewals portfolio. Open with templates/_header.md (Config, As of, Tier,
     Sources, Summary) instead of this comment. Every number comes from
     `python scripts/vendor-portfolio.py` and is in the Figures table with its --fact Check. -->

# Vendor renewals — tool portfolio — {date}

## The estate

| Tool | Annual cost | Seats | Active | Use % | Class | Trend (6 months) | Category |
|---|---|---|---|---|---|---|---|
| {tool} | {$n, or "cost unknown"} | {n or —} | {n or —} | {n or —} | {well used / under-used / not seat-based / no usage data} | {growing / stable / declining / —} | {category} |

Excluded: {cloud infrastructure vendors — the cloud bill is finops-review's subject}.
{One line per tool with no price on file: out of every total, not estimated.}

## Cost per engineer

Engineering headcount: {n} (`org`).

| Category | Tools | Annual | Per engineer |
|---|---|---|---|
| {category} | {tools} | {$n} | {$n} |
| **Estate** | {n tools, {n} with a cost} | **{$n}** | **{$n}** |

After the right-size on file ({vendor}: {$n} a year): estate {$n}, {$n} per engineer.

## Counted once

{Per passthrough: <vendor> is the cloud bill's <line> line ({$n} in {month}); counted once, at its contract cost, under {category}. Its right-size saving comes off that cloud line.}

## Overlaps

| Category | Tools | What each is for | Cost | Recommendation |
|---|---|---|---|---|
| {category} | {tool, tool} | {one line each} | {$n or "cost unknown"} | {keep both / consolidate / get the usage export first} |

{Overlap with a capability no contract covers, from the usage-history notes, labelled as such.}

## Utilisation

- Under-used: {tools, use %}
- Declining: {tools}
- No usage data: {tools — the export that is missing}

Most urgent decision: {decision, who, by when (nearest notice deadline among these tools)}.

## Figures

| Fact id | Figure | Value | Source | Check |
|---|---|---|---|---|
| {portfolio.fact} | {what it counts} | {value} | `{source.key}` | `python scripts/vendor-portfolio.py --fact {id}` |
