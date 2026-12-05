# Lesson v1 — How AI Memory Works

**Bottom line:** an AI forgets everything when the chat closes. Memory = **compress** what happened, **store** it on disk, **retrieve** only what the current question needs.

## The 3 verbs

| Verb | What it means | Our file |
|---|---|---|
| Compress | 1,269 tokens of tool output → 152 tokens of notes | `compressor.py` |
| Store | One SQLite file on disk survives restarts | `store.py` |
| Retrieve | Cheap list first, full detail only on request | `memory.py` |

## Key terms

- **Token** — a piece of a word (~4 letters). AI reads and charges by tokens.
- **Context window** — everything the AI can see in one conversation.
- **Observation** — one short note: type, title, narrative, facts, files.
- **FTS5** — SQLite's built-in keyword search engine.
- **BM25** — the scoring formula: rare matching words count more.
- **Trigger** — SQL that runs by itself on insert/update/delete. Keeps search in sync.
- **Hook** — code that runs at a fixed moment (session start, after a tool call…).
- **Stemming** — cutting words to their root, so "Foods" matches "food".
- **RRF (Reciprocal Rank Fusion)** — merge two ranked lists: score = Σ 1/(60 + rank).

## The one idea to keep

The **why** is never in the code. The code only says `5`. The reason ("Priya Iyer confirmed the composition scheme") lives only in what a person said. Memory exists to keep the *why* and the *who*.

## New angle you may not have asked about

**Memory needs governance, not just storage.** Ask of every memory system:
1. Who can **write** memories? (We skip memory-reading tools so the AI doesn't remember itself remembering.)
2. How do you **correct** a wrong memory? (`forget`, then `remember` again.)
3. How do you **audit** it? (`export` gives a plain JSON file you can read and diff.)

## Coming in batches v2 and v3 (proposed)

- v2: true meaning search (vectors, e.g. Chroma + MiniLM), optional LLM compressor.
- v3: connect to a real agent (Claude Code hooks or the Claude API), privacy tags, backups.
