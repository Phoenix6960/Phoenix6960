# Phoenix6960 — Memory Center

A local, organized, searchable **memory database** for AI work. Batch v2 of 3.

- Core: standard-library Python only (3.10+). No API key. One SQLite file.
- v2 (optional): meaning search with Chroma + MiniLM, run locally. `pip install -r requirements-v2.txt`
- Idea adapted from the "Build claude-mem From Scratch" post. Corrections: [docs/POST_VERIFICATION.md](docs/POST_VERIFICATION.md).
- Lessons: [v1 basics](docs/LESSON_v1.md), [v2 meaning search](docs/LESSON_v2.md).

## Try it (60 seconds)

```bash
python3 sample/make_customers.py     # sample data from the post
python3 demo.py session1             # "agent" works; hooks write memory
python3 demo.py session2             # NEW process remembers the why and who
python3 -m unittest discover -s tests -v
```

## Use it by hand (no agent needed)

```bash
python3 -m memory_center remember "Insurance renews in May" --type decision --tags yacht,insurance --facts "broker: [NAME]|premium: [AMOUNT]"
python3 -m memory_center search "insurance renewal"     # layer 2: ids + titles
python3 -m memory_center get 1                          # layer 3: full detail
python3 -m memory_center index                          # layer 1: what a new session sees
python3 -m memory_center alias levy gst tax             # teach a concept
python3 -m memory_center stats                          # counts + integrity check
python3 -m memory_center export backup.json             # plain JSON backup
python3 -m memory_center sync                           # v2: rebuild meaning index
```

Options: `--db PATH` (or env `MEMORY_DB`), `--project NAME` (or env `MEMORY_PROJECT`).

## Layout

| File | Job |
|---|---|
| `memory_center/store.py` | SQLite tables, FTS5 keyword index, triggers, safe queries |
| `memory_center/compressor.py` | Tool call → short observation (rule-based in v1) |
| `memory_center/memory.py` | 4 hooks (write) + 3 layers (read) + concept search + RRF |
| `memory_center/vectors.py` | v2 meaning search (Chroma), calibrated cutoff, sync |
| `memory_center/cli.py` | Command line |
| `sample/` | The post's GST billing project |
| `demo.py` | Two-session demo |
| `tests/` | 22 tests (7 need chromadb, skipped without it) |
