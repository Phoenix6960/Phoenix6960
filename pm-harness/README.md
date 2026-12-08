# PM Harness

**One folder that runs Claude Code on a job, inside hard limits, and leaves a graded receipt for Kevin to review.**

Kevin is the project manager. Claude is the worker. The harness is the rules, the caps, and the paper trail between them.

Adapted from the "Night Shift Harness" pattern (contract → caps → rubrics → receipt → checkpoint). Changed for a client-service business: the job, product, or skill changes from client to client, so the harness stays the same and only the job folder changes.

---

## The core idea (teaching note)

> **Design the folder, not the prompt.**
> A prompt is forgotten at the end of a session. A folder is read at the start of every session.
> Every file in this folder must earn its place. If a file never changes a decision, delete it.

Three ideas carry the whole system:

| Idea | Plain meaning | Where it lives |
|---|---|---|
| **Contract** | What Claude may and may not do, and what "done" means | `CONTRACT.md` |
| **Caps** | Hard limits on money, time, and retries, set in numbers | `.claude/loops/settings.json` |
| **Receipt** | A graded record of what happened, so nothing is trusted on faith | `receipts/` |

---

## Folder tree

```
pm-harness/
├── README.md                     this file: how it works
├── CONTRACT.md                   rules every shift reads first (committed)
├── contract.local.md.example     template for private overrides (real file is git-ignored)
├── APPROVAL-GATES.md             the "always ask Kevin first" list
├── VALUE-LEDGER.md               proves client gets more value than they pay
├── UPGRADES.md                   monitoring for new add-ons, add-ins, skills, connectors
├── checkpoint.json               where the next shift resumes
├── .claude/loops/
│   ├── settings.json             caps: spend, timeout, retries, step budget, allowed tools
│   ├── schedule.yml              when shifts fire (off until night 2)
│   ├── rubrics/
│   │   ├── accuracy.md           grade 1: are the facts and numbers right?
│   │   ├── value.md              grade 2: is it worth more than it cost?
│   │   └── safety.md             grade 3: did it stay inside the edges?
│   └── jobs/_template/
│       └── plan.md               copy this per job / client / skill
├── receipts/
│   └── RECEIPT-TEMPLATE.md       one receipt per shift, this exact shape
├── knowledge-base/
│   └── INDEX.md                  Kevin's long-term foundational knowledge
└── scripts/
    ├── run-shift.sh              runs one job inside the caps
    └── kill.sh                   stops every shift with one command
```

---

## How to use it

1. Copy `.claude/loops/jobs/_template/` to `.claude/loops/jobs/<job-name>/`.
2. Fill in `plan.md` for that job (client, deliverable, definition of done).
3. Run by hand first: `./scripts/run-shift.sh <job-name>`
4. Read the receipt in `receipts/<date>-<job-name>/`.
5. Lowest grade first. If a grade is wrong, fix the **rubric**, not the receipt.

## Emergency stop

```
./scripts/kill.sh
```

Creates a `STOP` file. Every shift checks for it before each step and quits. Delete `STOP` to allow shifts again.

---

## First week (do not skip ahead)

| Night | Step | Pass condition |
|---|---|---|
| 1 | One job, run the shift by hand | Receipt exists and is readable |
| 2 | Turn on the schedule, keep caps low | Shift fires on time, stays under cap |
| 3 | Use all three rubrics | Every grade has one evidence line |
| 4 | Read every receipt, fix the contract | Contract changed or confirmed |
| 5 | Add checkpoint and resume test | Resume test passes and fails correctly |
| 6 | Run it unattended, read the trace | No surprises in `trace.log` |
| 7 | Add a second job **only if night 6 passed** | — |

---

## Model use (cost control)

- **Strongest model** only where judgment changes the result: the plan and the graders.
- **Cheaper model** for formatting, sorting, and log summaries.
- Keep prompt beginnings (prefixes) the same every run so cached reads stay cheap.
  *Prompt caching = the API reuses an identical opening of a prompt at lower cost.*
