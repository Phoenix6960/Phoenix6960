"""The Store: one SQLite file holding sessions, observations and summaries.

Observations and summaries are indexed with FTS5 (SQLite's built-in keyword
search engine). Triggers keep the index in step with every insert/update/delete.
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path


def estimate_tokens(text: str) -> int:
    """Rough token count: about four characters per token for English text."""
    return max(1, len(text or "") // 4)

OBS_TYPES = ("decision", "bugfix", "feature", "refactor", "discovery", "change", "note")

SCHEMA = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project     TEXT NOT NULL DEFAULT 'default',
    prompt      TEXT,
    started_at  REAL NOT NULL,
    ended_at    REAL,
    status      TEXT NOT NULL DEFAULT 'active'      -- active | complete
);

CREATE TABLE IF NOT EXISTS observations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER REFERENCES sessions(id) ON DELETE SET NULL,
    project     TEXT NOT NULL DEFAULT 'default',
    type        TEXT NOT NULL,
    title       TEXT NOT NULL,
    narrative   TEXT NOT NULL DEFAULT '',
    facts       TEXT NOT NULL DEFAULT '[]',          -- JSON list of strings
    files       TEXT NOT NULL DEFAULT '[]',          -- JSON list of paths
    tags        TEXT NOT NULL DEFAULT '',            -- space separated
    source      TEXT NOT NULL DEFAULT 'manual',      -- manual | tool:<name>
    raw_tokens  INTEGER NOT NULL DEFAULT 0,          -- size of the raw tool output
    tokens      INTEGER NOT NULL DEFAULT 0,          -- size of this note
    created_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_obs_project ON observations(project, created_at);
CREATE INDEX IF NOT EXISTS idx_obs_session ON observations(session_id);

CREATE TABLE IF NOT EXISTS summaries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id   INTEGER UNIQUE REFERENCES sessions(id) ON DELETE CASCADE,
    project      TEXT NOT NULL DEFAULT 'default',
    request      TEXT NOT NULL DEFAULT '',
    investigated TEXT NOT NULL DEFAULT '',
    learned      TEXT NOT NULL DEFAULT '',
    completed    TEXT NOT NULL DEFAULT '',
    next_steps   TEXT NOT NULL DEFAULT '',
    created_at   REAL NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS obs_fts USING fts5(
    title, narrative, facts, files, tags,
    content='observations', content_rowid='id', tokenize='porter unicode61'
);
CREATE TRIGGER IF NOT EXISTS obs_ai AFTER INSERT ON observations BEGIN
  INSERT INTO obs_fts(rowid, title, narrative, facts, files, tags)
  VALUES (new.id, new.title, new.narrative, new.facts, new.files, new.tags);
END;
CREATE TRIGGER IF NOT EXISTS obs_ad AFTER DELETE ON observations BEGIN
  INSERT INTO obs_fts(obs_fts, rowid, title, narrative, facts, files, tags)
  VALUES ('delete', old.id, old.title, old.narrative, old.facts, old.files, old.tags);
END;
CREATE TRIGGER IF NOT EXISTS obs_au AFTER UPDATE ON observations BEGIN
  INSERT INTO obs_fts(obs_fts, rowid, title, narrative, facts, files, tags)
  VALUES ('delete', old.id, old.title, old.narrative, old.facts, old.files, old.tags);
  INSERT INTO obs_fts(rowid, title, narrative, facts, files, tags)
  VALUES (new.id, new.title, new.narrative, new.facts, new.files, new.tags);
END;

CREATE VIRTUAL TABLE IF NOT EXISTS sum_fts USING fts5(
    request, investigated, learned, completed, next_steps,
    content='summaries', content_rowid='id', tokenize='porter unicode61'
);
CREATE TRIGGER IF NOT EXISTS sum_ai AFTER INSERT ON summaries BEGIN
  INSERT INTO sum_fts(rowid, request, investigated, learned, completed, next_steps)
  VALUES (new.id, new.request, new.investigated, new.learned, new.completed, new.next_steps);
END;
CREATE TRIGGER IF NOT EXISTS sum_ad AFTER DELETE ON summaries BEGIN
  INSERT INTO sum_fts(sum_fts, rowid, request, investigated, learned, completed, next_steps)
  VALUES ('delete', old.id, old.request, old.investigated, old.learned, old.completed, old.next_steps);
END;
"""

_WORD = re.compile(r"[\w.%\-]+", re.UNICODE)

STOPWORDS = {
    "the", "and", "for", "why", "what", "who", "how", "did", "does", "was", "were",
    "this", "that", "with", "from", "are", "is", "do", "of", "to", "in", "on", "it",
    "at", "by", "be", "as", "or", "an", "a", "i", "we", "you", "me", "my", "our",
}


def query_words(text: str) -> list[str]:
    """Search words: lower-cased, edge punctuation stripped, stopwords dropped.
    Single letters are dropped but single digits are kept ("GST 5" still finds 5)."""
    words = [w.strip(".-") for w in _WORD.findall((text or "").lower())]
    return [w for w in words if (len(w) > 1 or w.isdigit()) and w not in STOPWORDS]


def fts_query(text: str, mode: str = "AND") -> str:
    """Turn free text into a safe FTS5 query.

    Each word is quoted, so "rates.json", "composition-scheme" or "5%" are plain
    text to FTS5, never operators. Without this, '-' means NOT-column and '.'
    is a syntax error.
    """
    words = query_words(text)
    return f" {mode} ".join(f'"{w}"' for w in words)


class Store:
    def __init__(self, path: str | Path = "memory.db"):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    # ---------- sessions ----------
    def start_session(self, project: str = "default", prompt: str | None = None) -> int:
        cur = self.db.execute(
            "INSERT INTO sessions(project, prompt, started_at) VALUES (?,?,?)",
            (project, prompt, time.time()),
        )
        self.db.commit()
        return cur.lastrowid

    def set_prompt(self, session_id: int, prompt: str) -> None:
        self.db.execute("UPDATE sessions SET prompt=? WHERE id=?", (prompt, session_id))
        self.db.commit()

    def end_session(self, session_id: int) -> None:
        self.db.execute(
            "UPDATE sessions SET ended_at=?, status='complete' WHERE id=?",
            (time.time(), session_id),
        )
        self.db.commit()

    def sessions(self, project: str | None = None, limit: int = 20) -> list[dict]:
        q, args = "SELECT * FROM sessions", []
        if project:
            q += " WHERE project=?"
            args.append(project)
        q += " ORDER BY id DESC LIMIT ?"
        args.append(limit)
        return [dict(r) for r in self.db.execute(q, args)]

    # ---------- observations ----------
    def add_observation(self, *, type: str, title: str, narrative: str = "",
                        facts: list[str] | None = None, files: list[str] | None = None,
                        tags: list[str] | str | None = None, project: str = "default",
                        session_id: int | None = None, source: str = "manual",
                        raw_tokens: int = 0, tokens: int | None = None) -> int:
        if type not in OBS_TYPES:
            raise ValueError(f"type must be one of {OBS_TYPES}, got {type!r}")
        if not title or not title.strip():
            raise ValueError("title is required")
        if isinstance(tags, (list, tuple)):
            tags = " ".join(t.strip().lower() for t in tags if t.strip())
        if tokens is None:
            tokens = estimate_tokens(title + narrative + "".join(facts or []))
        cur = self.db.execute(
            """INSERT INTO observations
               (session_id, project, type, title, narrative, facts, files, tags, source,
                raw_tokens, tokens, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (session_id, project, type, title.strip(), narrative.strip(),
             json.dumps(facts or []), json.dumps(files or []), (tags or "").lower(),
             source, raw_tokens, tokens, time.time()),
        )
        self.db.commit()
        return cur.lastrowid

    def get_observations(self, ids: list[int]) -> list[dict]:
        if not ids:
            return []
        marks = ",".join("?" * len(ids))
        rows = self.db.execute(f"SELECT * FROM observations WHERE id IN ({marks})", list(ids))
        by_id = {r["id"]: self._obs(r) for r in rows}
        return [by_id[i] for i in ids if i in by_id]

    def recent_observations(self, project: str | None = None, limit: int = 50) -> list[dict]:
        q, args = "SELECT * FROM observations", []
        if project:
            q += " WHERE project=?"
            args.append(project)
        q += " ORDER BY id DESC LIMIT ?"
        args.append(limit)
        return [self._obs(r) for r in self.db.execute(q, args)]

    def delete_observation(self, obs_id: int) -> bool:
        cur = self.db.execute("DELETE FROM observations WHERE id=?", (obs_id,))
        self.db.commit()
        return cur.rowcount > 0

    def search(self, text: str, project: str | None = None, type: str | None = None,
               limit: int = 10) -> list[dict]:
        """Keyword search ranked by BM25. Tries all words (AND) first, then any word (OR)."""
        for mode in ("AND", "OR"):
            q = fts_query(text, mode)
            if not q:
                return []
            sql = """SELECT o.*, bm25(obs_fts, 10.0, 2.0, 4.0, 1.0, 6.0) AS score
                     FROM obs_fts JOIN observations o ON o.id = obs_fts.rowid
                     WHERE obs_fts MATCH ?"""
            args: list = [q]
            if project:
                sql += " AND o.project = ?"
                args.append(project)
            if type:
                sql += " AND o.type = ?"
                args.append(type)
            sql += " ORDER BY score LIMIT ?"
            args.append(limit)
            rows = [self._obs(r) for r in self.db.execute(sql, args)]
            if rows:
                return rows
        return []

    # ---------- summaries ----------
    def add_summary(self, session_id: int, project: str = "default", **fields: str) -> int:
        keys = ("request", "investigated", "learned", "completed", "next_steps")
        vals = [str(fields.get(k, "") or "") for k in keys]
        cur = self.db.execute(
            f"""INSERT OR REPLACE INTO summaries(session_id, project, {', '.join(keys)}, created_at)
                VALUES (?,?,?,?,?,?,?,?)""",
            (session_id, project, *vals, time.time()),
        )
        self.db.commit()
        return cur.lastrowid

    def last_summary(self, project: str | None = None) -> dict | None:
        q, args = "SELECT * FROM summaries", []
        if project:
            q += " WHERE project=?"
            args.append(project)
        q += " ORDER BY id DESC LIMIT 1"
        r = self.db.execute(q, args).fetchone()
        return dict(r) if r else None

    def token_totals(self) -> tuple[int, int]:
        """(raw tokens the tools produced, tokens kept after compression)."""
        r = self.db.execute("SELECT COALESCE(SUM(raw_tokens),0), COALESCE(SUM(tokens),0) FROM observations").fetchone()
        return r[0], r[1]

    # ---------- organization ----------
    def stats(self) -> dict:
        one = lambda q: self.db.execute(q).fetchone()[0]
        by_type = {r[0]: r[1] for r in self.db.execute(
            "SELECT type, COUNT(*) FROM observations GROUP BY type ORDER BY 2 DESC")}
        by_project = {r[0]: r[1] for r in self.db.execute(
            "SELECT project, COUNT(*) FROM observations GROUP BY project ORDER BY 2 DESC")}
        return {
            "sessions": one("SELECT COUNT(*) FROM sessions"),
            "observations": one("SELECT COUNT(*) FROM observations"),
            "summaries": one("SELECT COUNT(*) FROM summaries"),
            "by_type": by_type,
            "by_project": by_project,
            "integrity": one("PRAGMA integrity_check"),
        }

    def export(self) -> dict:
        """Everything as plain JSON: a human-readable backup you can diff or archive."""
        return {
            "sessions": [dict(r) for r in self.db.execute("SELECT * FROM sessions ORDER BY id")],
            "observations": [self._obs(r) for r in self.db.execute("SELECT * FROM observations ORDER BY id")],
            "summaries": [dict(r) for r in self.db.execute("SELECT * FROM summaries ORDER BY id")],
        }

    @staticmethod
    def _obs(row: sqlite3.Row) -> dict:
        d = dict(row)
        d["facts"] = json.loads(d.get("facts") or "[]")
        d["files"] = json.loads(d.get("files") or "[]")
        d["tags"] = (d.get("tags") or "").split()
        return d
