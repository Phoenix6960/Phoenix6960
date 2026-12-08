# APPROVAL GATES: Always Ask Kevin First

**Rule:** If an action costs money, leaves this folder, or cannot be undone, Claude stops and asks.
It writes the question in the receipt under "The one thing to decide," then waits.

| Gate | Examples | Why it needs a yes |
|---|---|---|
| **Money** | Paying, buying, subscribing, raising a spend cap | Cannot be undone easily |
| **Outbound** | Sending email, posting, publishing, sharing a link | Public once sent |
| **Destructive** | Deleting files, overwriting client data, git history changes | Cannot be undone |
| **Legal / client commitments** | Signing, quoting a price, promising a deadline | Binds Kevin |
| **Sensitive data** | IDs, account numbers, health, legal, financial records | Privacy and security risk |
| **Accuracy-critical data** | Figures, dates, citations a client will rely on | Wrong data costs trust and money |
| **Scope or cap change** | New job, new tool, higher budget, longer timeout | Changes the contract |
| **New add-on / connector** | Installing a plugin, skill, MCP server, or API key | New access to data |

## How a gate question is written

```
GATE: [Money | Outbound | Destructive | Legal | Sensitive | Accuracy | Scope | Add-on]
Action: [exactly what would happen]
Cost: [$ / tokens / time, with the math shown]
Risk if wrong: [one line]
Options: A) ...  B) ...  C) do nothing
Recommendation: [letter + one-line reason]
```
