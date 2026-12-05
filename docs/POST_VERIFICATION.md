# Post Verification — "Build claude-mem From Scratch" (@datasciencebrain, Instagram)

Checked 2026-12-05 in a cloud container. Tags: [Certain] = run or read here; [Likely] = reasoned; [Uncertain] = not checked.

## Claims checked

| # | Claim in the post | Result | Tag |
|---|---|---|---|
| 1 | `chromadb==1.5.9`, `groq==1.7.0`, `python-dotenv==1.2.4` exist | All three exist on PyPI and were the latest versions on 2026-12-05 | [Certain] |
| 2 | Python's SQLite includes FTS5 | True here: Python 3.13.18, SQLite 3.53.1 | [Certain] |
| 3 | `make_customers.py` gives 151 lines, Sharma Foods on line 2 | Reproduced exactly | [Certain] |
| 4 | `billing.py` prints `Sharma Foods: Rs 1000 + GST 18% (Rs 180.0) = Rs 1180.0` | Reproduced exactly | [Certain] |
| 5 | Raw FTS5 `MATCH` breaks on `composition-scheme 5%` and `rates.json`; quoting each word fixes it | Fixed version passes in our tests (`test_post_checkpoint_three_searches`) | [Certain] |
| 6 | Keyword search cannot find "lower levy for food outlets" | **Partly wrong.** With the `porter` stemmer, "food" matches "Sharma *Foods*" if that text is stored. True only for the post's exact single note | [Certain] |
| 7 | claude-mem has ~117,800 GitHub stars | Could not check (GitHub access blocked here) | [Uncertain] |
| 8 | claude-mem is Apache-2.0 "since May 2026", by thedotmack | Could not check | [Uncertain] |
| 9 | claude-mem uses 5 hooks, Claude Haiku observer, last-50 index | From the post only; not checked against claude-mem source | [Uncertain] |
| 10 | Groq free tier = 8k tokens/min per model; model ids `openai/gpt-oss-120b`, `-20b` | Not checked; free-tier limits change often | [Uncertain] |
| 11 | MiniLM cosine distances 0.41–0.76 related, 0.95+ unrelated; `MAX_DISTANCE = 0.85` | **Not reproduced.** On our data unrelated questions started at 0.817, not 0.95+. Related: 0.47–0.68. We use 0.75 (see LESSON_v2) | [Certain] for ours |
| 12 | Token counts (1,459 → 389, ~231, ~116, ~82) | Our offline run: ~1,269 raw → ~152 kept; layer 1 ~150, layer 2 ~92, layer 3 ~119. Different data, same shape | [Certain] for ours |

## Gaps in the post

- **Slides 9–17 are paywalled.** The vector search, compressor, agent and hook code were never shown. Our versions are our own design.
- `estimate_tokens = len(text)//4` is a rough guess, not a real tokenizer. Fine for comparing sizes only.
- The post's `to_match_query` joins words with `OR` only. One common word can then pull in many weak hits. We try `AND` first and fall back to `OR`.
- The post needs a paid/free Groq key and an 80 MB model download. v1 here needs **neither**.
- "Run this checkpoint only once" is a sign of a fragile demo (ids shift). Our tests use a fresh temporary database each time.
