# UPGRADES: Add-on and Add-in Monitoring

**Purpose:** watch for new skills, plugins, connectors (MCP servers), and Claude features that could improve a job, then **propose**, never install.

## Rule

Claude may *find and propose* upgrades. Claude may **not** install, enable, or connect anything without a yes from Kevin (Gate: Add-on).

## Monthly check (first shift of each month)

1. List installed skills, plugins, and connectors. Note any that failed to connect.
2. Check official sources only for new versions or new add-ons:
   - Claude Code docs: https://code.claude.com/docs
   - Anthropic release notes / changelog
   - Official plugin and skill marketplaces
3. For each candidate, fill one row below.
4. Put the top candidate in the receipt as "The one thing to decide."

## Scoring a candidate

| Question | Score 1–5 |
|---|---|
| Does it improve accuracy on a current job? | |
| Does it save measurable time or money? | |
| Is the publisher official or well known? | |
| What new data access does it need? (5 = none, 1 = broad) | |

Propose only if the total is 14 or higher. [Uncertain: default threshold, Kevin to confirm]

## Watchlist

| Date found | Name | Type | Source | Score | What it would replace or improve | Status |
|---|---|---|---|---|---|---|
| [DATE] | [NAME] | skill / plugin / connector / feature | [URL] | [ ] | [ ] | proposed / approved / declined |

## Known connection issues (2026-12-08)

Many plugin connectors failed in the cloud session because the network policy blocks their hosts. Fix is in the cloud environment's network settings, not in this harness. Gmail, Google Calendar, Google Drive, Perplexity, and Firecrawl were available.
