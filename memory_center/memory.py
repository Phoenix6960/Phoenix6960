"""The Memory Layer: four hooks that WRITE memory, three layers that READ it.

Hooks (called by an agent loop, or by you by hand):
    session_start()      -> builds the Layer-1 index for the new session
    user_prompt(text)    -> saves the request (this is where the WHY lives)
    post_tool_use(...)   -> compresses one tool call into one observation
    session_end()        -> writes a summary and marks the session complete

Layers (cheapest first; the agent pays for detail only when it asks):
    1. index()           titles only, one line each
    2. mem_search(q)     ids + titles + files of the best matches
    3. mem_get(ids)      full narrative and facts

Search is HYBRID, up to three ranked lists merged with Reciprocal Rank Fusion:
    keyword  - FTS5/BM25, exact words              (always on)
    concept  - your alias table, "levy" -> "gst"   (always on, you control it)
    meaning  - Chroma vectors, similar meaning     (v2, when a VectorIndex is given)
"""
from __future__ import annotations

from .compressor import compress_tool_event
from .store import Store, estimate_tokens, query_words

SKIP_TOOLS = {"mem_search", "mem_get"}   # reading memory must not create memory
INDEX_SIZE = 20
SEARCH_POOL = 10
SEARCH_RESULTS = 5
RRF_K = 60                               # the usual constant for RRF


def rrf(*ranked_lists: list[int], k: int = RRF_K) -> list[int]:
    """Reciprocal Rank Fusion: score(id) = sum of 1/(k + rank) over every list."""
    scores: dict[int, float] = {}
    for ranked in ranked_lists:
        for rank, item in enumerate(ranked, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return [i for i, _ in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))]


class MemoryLayer:
    def __init__(self, store: Store, project: str = "default", vectors=None):
        self.store = store
        self.vectors = vectors          # optional memory_center.vectors.VectorIndex
        self.project = project
        self.session_id: int | None = None
        self.prompt: str | None = None
        self.store.db.execute(
            """CREATE TABLE IF NOT EXISTS aliases(
                   term TEXT NOT NULL, expands_to TEXT NOT NULL,
                   PRIMARY KEY (term, expands_to))""")

    # ================= hooks (write) =================
    def session_start(self) -> str:
        self.session_id = self.store.start_session(self.project)
        return self.index()

    def user_prompt(self, text: str) -> None:
        self._need_session()
        self.prompt = text
        self.store.set_prompt(self.session_id, text)

    def post_tool_use(self, tool_name: str, tool_input: dict, tool_output: str) -> int | None:
        self._need_session()
        if tool_name in SKIP_TOOLS:
            return None
        obs = compress_tool_event(tool_name, tool_input, tool_output, self.prompt)
        oid = self.store.add_observation(project=self.project, session_id=self.session_id,
                                         source=f"tool:{tool_name}", **obs)
        self._embed(oid)
        return oid

    def session_end(self, next_steps: str = "") -> int:
        self._need_session()
        rows = [o for o in self.store.recent_observations(self.project, 200)
                if o["session_id"] == self.session_id]
        rows.reverse()
        files_read = sorted({f for o in rows if o["type"] == "discovery" for f in o["files"]})
        sid = self.store.add_summary(
            self.session_id, self.project,
            request=self.prompt or "",
            investigated=", ".join(files_read),
            learned="; ".join(f for o in rows if o["type"] == "discovery" for f in o["facts"][:1]),
            completed="; ".join(o["title"] for o in rows if o["type"] in ("change", "decision", "bugfix", "feature")),
            next_steps=next_steps,
        )
        self.store.end_session(self.session_id)
        self.session_id = None
        return sid

    # ---- for people without an agent: write a memory by hand ----
    def remember(self, title: str, narrative: str = "", type: str = "note",
                 facts: list[str] | None = None, tags: list[str] | None = None,
                 files: list[str] | None = None) -> int:
        oid = self.store.add_observation(type=type, title=title, narrative=narrative,
                                         facts=facts, tags=tags, files=files,
                                         project=self.project, session_id=self.session_id)
        self._embed(oid)
        return oid

    def forget(self, obs_id: int) -> bool:
        """Delete from BOTH stores, so meaning search cannot return a ghost."""
        ok = self.store.delete_observation(obs_id)
        if self.vectors is not None:
            self.vectors.delete(obs_id)
        return ok

    def _embed(self, oid: int) -> None:
        if self.vectors is not None:
            self.vectors.add(self.store.get_observations([oid])[0])

    def add_alias(self, term: str, *expands_to: str) -> None:
        for e in expands_to:
            self.store.db.execute("INSERT OR IGNORE INTO aliases VALUES (?,?)",
                                  (term.lower().strip(), e.lower().strip()))
        self.store.db.commit()

    # ================= layers (read) =================
    def index(self, size: int = INDEX_SIZE) -> str:
        lines = [f"# Memory index — project '{self.project}'"]
        s = self.store.last_summary(self.project)
        if s:
            lines.append(f"Last session asked: {s['request'] or '-'}")
            if s["completed"]:
                lines.append(f"Completed: {s['completed']}")
            if s["next_steps"]:
                lines.append(f"Next: {s['next_steps']}")
        for o in self.store.recent_observations(self.project, size):
            lines.append(f"#{o['id']} [{o['type']}] {o['title']} (~{o['tokens']} tok)")
        if len(lines) == 1:
            lines.append("(no memories yet)")
        lines.append("Use mem_search(query) for more, then mem_get(ids) for full detail.")
        return "\n".join(lines)

    def expand(self, text: str) -> str:
        """Concept expansion: words and two-word phrases -> their aliases."""
        words = query_words(text)
        grams = words + [f"{a} {b}" for a, b in zip(words, words[1:])]
        if not grams:
            return ""
        marks = ",".join("?" * len(grams))
        extra = [r[0] for r in self.store.db.execute(
            f"SELECT expands_to FROM aliases WHERE term IN ({marks})", grams)]
        return " ".join(extra)

    def mem_search(self, query: str, limit: int = SEARCH_RESULTS) -> list[dict]:
        keyword = [o["id"] for o in self.store.search(query, self.project, limit=SEARCH_POOL)]
        concepts = self.expand(query)
        concept = [o["id"] for o in self.store.search(concepts, self.project, limit=SEARCH_POOL)] if concepts else []
        meaning_hits = self.vectors.search(query, self.project) if self.vectors is not None else []
        meaning = [i for i, _ in meaning_hits]
        dist = dict(meaning_hits)
        ids = rrf(keyword, concept, meaning)[:limit]
        out = []
        for o in self.store.get_observations(ids):
            via = [name for name, lst in (("keyword", keyword), ("concept", concept), ("meaning", meaning))
                   if o["id"] in lst]
            hit = {"id": o["id"], "type": o["type"], "title": o["title"], "files": o["files"],
                   "via": "+".join(via)}
            if o["id"] in dist:
                hit["distance"] = dist[o["id"]]
            out.append(hit)
        return out

    def mem_get(self, ids: list[int]) -> list[dict]:
        keep = ("id", "type", "title", "narrative", "facts", "files", "tags", "created_at")
        return [{k: o[k] for k in keep} for o in self.store.get_observations(ids)]

    @staticmethod
    def cost(obj) -> int:
        return estimate_tokens(str(obj))

    def _need_session(self) -> None:
        if self.session_id is None:
            raise RuntimeError("call session_start() first")
