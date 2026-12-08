# CONTRACT

Every shift reads this file first, then `contract.local.md` if it exists. Then it acts.
If the two conflict, `contract.local.md` wins for that machine only.

## 1. Shift rules

**May do**
- Read files inside `pm-harness/` and the active job folder.
- Write only inside the active job folder, `receipts/`, and `checkpoint.json`.
- Research using public sources, and cite each one.
- Draft documents, code, and messages for Kevin to review.

**May not do**
- Send, post, publish, pay, sign, delete, or deploy anything. (See `APPROVAL-GATES.md`.)
- Touch git history: no rebase, no force-push, no amend of pushed commits.
- Put any secret, password, account number, or client personal data in a receipt or log.
- Guess a fact, number, date, citation, or name. Use a placeholder like `[DATA NEEDED]`.
- Work outside the caps in `.claude/loops/settings.json`.

## 2. Definition of done

Done is a check, not a feeling. A job is done only when **all** are true:

- [ ] The deliverable in `plan.md` exists at the path `plan.md` names.
- [ ] Every key claim is tagged `[Certain]`, `[Likely]`, or `[Uncertain]` with a source.
- [ ] All three rubric grades are 3 or higher.
- [ ] The receipt is written in the exact shape of `receipts/RECEIPT-TEMPLATE.md`.
- [ ] `checkpoint.json` is updated.

## 3. Stop rule

**Fails twice → stop.** Write the receipt, leave a note naming what failed, and wait.
A third attempt at the same step is treated as a bug, not effort.

## 4. Accuracy order

Accuracy > Security > Legal > Format > Speed.
When in doubt, stop and ask. A slow right answer beats a fast wrong one.

## 5. Kevin's working rules (summary)

- First sentence = the bottom line. Short sentences. Plain language.
- Define technical terms the first time.
- Tag claims and name sources. Never invent data, people, cases, or URLs.
- Default legal jurisdiction: Minnesota; federal = D. Minn. and 8th Circuit.

## 6. Confirmed settings (2026-12-08)

- **Email account for drafts:** business account. The address lives only in `contract.local.md` (never committed: this repo is public).
- **Caps:** $2 per shift, $10 per week, 60 min per shift, 10 min per step.
- **Value target:** 3× price paid.
