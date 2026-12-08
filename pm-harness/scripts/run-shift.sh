#!/usr/bin/env bash
# Run one shift of one job inside the caps. Usage: ./scripts/run-shift.sh <job-name>
set -euo pipefail

HARNESS="$(cd "$(dirname "$0")/.." && pwd)"
JOB="${1:?usage: run-shift.sh <job-name>}"
JOB_DIR="$HARNESS/.claude/loops/jobs/$JOB"
SETTINGS="$HARNESS/.claude/loops/settings.json"
DAY="$(date +%F)"
OUT="$HARNESS/receipts/$DAY-$JOB"

# 1. Kill switch
if [ -f "$HARNESS/STOP" ]; then echo "STOP file present. Shift not started."; exit 1; fi

# 2. Job must exist with a plan
[ -f "$JOB_DIR/plan.md" ] || { echo "No plan.md for job '$JOB'."; exit 1; }

# 3. Read caps (needs jq)
SPEND=$(jq -r '.spend_cap_usd.per_shift' "$SETTINGS")
SHIFT_MIN=$(jq -r '.timeout_minutes.per_shift' "$SETTINGS")
TOOLS=$(jq -r '.allowed_tools | join(",")' "$SETTINGS")

mkdir -p "$OUT"
echo $$ > "$HARNESS/.shift.pid"
trap 'rm -f "$HARNESS/.shift.pid"' EXIT
echo "$(date -Is) START job=$JOB cap=\$$SPEND timeout=${SHIFT_MIN}m" >> "$OUT/trace.log"

PROMPT="Read pm-harness/CONTRACT.md, then contract.local.md if present, then $JOB_DIR/plan.md and pm-harness/checkpoint.json. Run the resume test. Do the job. Grade with the three rubrics. Write the receipt to $OUT/receipt.md using receipts/RECEIPT-TEMPLATE.md. Update checkpoint.json. Stop at any approval gate."

# 4. Run inside hard limits: wall-clock timeout + dollar cap + tool allowlist
set +e
timeout "${SHIFT_MIN}m" claude -p "$PROMPT" \
  --max-budget-usd "$SPEND" \
  --allowedTools "$TOOLS" \
  >> "$OUT/trace.log" 2>&1
CODE=$?
set -e

echo "$(date -Is) END exit=$CODE" >> "$OUT/trace.log"
[ "$CODE" -eq 124 ] && echo "Shift hit the timeout cap. See $OUT/trace.log"
exit "$CODE"
