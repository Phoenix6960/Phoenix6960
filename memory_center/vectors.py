"""Meaning search (v2): a Chroma vector index beside the SQLite store.

A vector is a list of 384 numbers that stands for the MEANING of a text
(model: all-MiniLM-L6-v2, run locally through ONNX by Chroma; ~80 MB, downloaded
once to ~/.cache/chroma). Texts with similar meaning get vectors that point the
same way, even with no words in common.

Distance = cosine distance: 0 = same meaning, ~1 = unrelated, 2 = opposite.
A vector index ALWAYS returns nearest neighbours, even for nonsense, so we drop
anything farther than MAX_DISTANCE.

SQLite stays the source of truth. Chroma is a derived index: if it is lost or
out of step, `sync()` rebuilds it from SQLite.

Optional: if chromadb is not installed, `available()` is False and the Memory
Center keeps working with keyword + concept search (v1 behaviour).
"""
from __future__ import annotations

from pathlib import Path

COLLECTION = "observations"
MAX_DISTANCE = 0.75   # measured 2026-12-05: related <= 0.68, unrelated >= 0.82 (docs/LESSON_v2.md)
SEARCH_POOL = 10


def available() -> bool:
    try:
        import chromadb  # noqa: F401
        return True
    except ImportError:
        return False


def obs_text(obs: dict) -> str:
    """What gets embedded: title + narrative + facts (not ids, not timestamps)."""
    return " ".join([obs.get("title", ""), obs.get("narrative", ""), *obs.get("facts", [])]).strip()


class VectorIndex:
    def __init__(self, path: str | Path, max_distance: float = MAX_DISTANCE):
        import chromadb
        self.max_distance = max_distance
        self.client = chromadb.PersistentClient(path=str(path))
        self.col = self.client.get_or_create_collection(
            COLLECTION, configuration={"hnsw": {"space": "cosine"}})

    def add(self, obs: dict) -> None:
        self.col.upsert(ids=[str(obs["id"])], documents=[obs_text(obs)],
                        metadatas=[{"project": obs["project"], "type": obs["type"]}])

    def delete(self, obs_id: int) -> None:
        self.col.delete(ids=[str(obs_id)])

    def count(self) -> int:
        return self.col.count()

    def search(self, query: str, project: str | None = None,
               limit: int = SEARCH_POOL) -> list[tuple[int, float]]:
        """[(observation id, distance)], nearest first, only those within max_distance."""
        if not query.strip() or self.count() == 0:
            return []
        res = self.col.query(query_texts=[query], n_results=min(limit, self.count()),
                             where={"project": project} if project else None)
        pairs = zip(res["ids"][0], res["distances"][0])
        return [(int(i), round(d, 3)) for i, d in pairs if d <= self.max_distance]

    def sync(self, store) -> dict:
        """Make Chroma match SQLite: add missing ids, remove ids SQLite no longer has."""
        in_sql = {o["id"]: o for o in store.export()["observations"]}
        in_vec = {int(i) for i in self.col.get(include=[])["ids"]}
        missing = [in_sql[i] for i in in_sql.keys() - in_vec]
        orphans = in_vec - in_sql.keys()
        for o in missing:
            self.add(o)
        if orphans:
            self.col.delete(ids=[str(i) for i in orphans])
        return {"added": len(missing), "removed": len(orphans), "total": self.count()}
