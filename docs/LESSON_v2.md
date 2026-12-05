# Lesson v2 — Meaning Search

**Bottom line:** keyword search finds the same *words*; meaning search finds the same *idea*. We run both and merge the results.

## How it works

1. Every memory is turned into a **vector**: 384 numbers that stand for its meaning (model: all-MiniLM-L6-v2, runs on your machine, ~80 MB, downloaded once).
2. A question is turned into a vector the same way.
3. **Cosine distance** measures how far apart two vectors point: 0 = same meaning, ~1 = unrelated.
4. The nearest memories within the cutoff are returned.

## Calibration (measured 2026-12-05 on our demo data) [Certain]

| Question | Nearest memory | Distance |
|---|---|---|
| why did the restaurant tax change | the GST change | 0.471 |
| lower levy for food outlets | the GST change | 0.605 |
| what customers do we bill | customers.csv | 0.641 |
| who approved the tax cut for eateries | the GST change | 0.683 |
| which file holds the tax percentages | **wrong note** (marina fee) | 0.805 |
| best pizza recipe (unrelated) | GST change | 0.817 |
| weather forecast for Duluth (unrelated) | boat insurance | 0.838 |
| football scores (unrelated) | rates.json | 0.843 |
| how do I tie a bowline knot (unrelated) | marina fee | 0.948 |

**Cutoff chosen: 0.75** — between the worst good match (0.683) and the best bad one (0.817).
The post's numbers (unrelated "0.95+") did **not** hold on our data. Always re-measure on your own memories.

## Three lessons from the numbers

1. **A vector index always answers.** Even "best pizza recipe" has a nearest neighbour. Without a cutoff, the agent gets confident nonsense.
2. **Meaning search misses some things.** "Which file holds the tax percentages" failed. Keyword search still runs beside it. This is why we use a **hybrid**.
3. **"Pizza" was close to "restaurant" (0.817).** The model knows they are related. Close is not the same as relevant.

## Two stores, one truth (governance)

- **SQLite = source of truth.** Chroma = a derived index.
- `forget` deletes from both, so no "ghost" memory can come back.
- `sync` rebuilds Chroma from SQLite if it is lost or out of step.

## Install

```bash
pip install -r requirements-v2.txt     # chromadb==1.5.9
python -m memory_center sync           # embed memories saved before v2
```

Without chromadb, everything still works with keyword + concept search.
