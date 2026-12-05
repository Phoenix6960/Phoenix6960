"""Command line for the Memory Center.

    python -m memory_center remember "Title" --narrative "..." --type decision --tags a,b
    python -m memory_center search "why is restaurant gst 5"
    python -m memory_center get 3 5
    python -m memory_center index
    python -m memory_center alias levy gst tax
    python -m memory_center stats
    python -m memory_center export backup.json

    python -m memory_center sync            # v2: rebuild the meaning index from SQLite

Database path: --db, or env MEMORY_DB, default ./memory.db
Meaning index: next to the database in <db>.chroma/ (only if chromadb is installed).
Turn it off with --no-meaning.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .memory import MemoryLayer
from . import vectors as vec
from .store import OBS_TYPES, Store


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="memory_center")
    p.add_argument("--db", default=os.environ.get("MEMORY_DB", "memory.db"))
    p.add_argument("--project", default=os.environ.get("MEMORY_PROJECT", "default"))
    p.add_argument("--no-meaning", action="store_true", help="keyword + concept search only")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync", help="v2: make the meaning index match the database")

    r = sub.add_parser("remember", help="save a memory by hand")
    r.add_argument("title")
    r.add_argument("--narrative", default="")
    r.add_argument("--type", default="note", choices=OBS_TYPES)
    r.add_argument("--facts", default="", help="facts separated by |")
    r.add_argument("--tags", default="", help="tags separated by ,")

    s = sub.add_parser("search", help="layer 2: ids and titles")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=5)

    g = sub.add_parser("get", help="layer 3: full detail")
    g.add_argument("ids", type=int, nargs="+")

    sub.add_parser("index", help="layer 1: what a new session sees")

    a = sub.add_parser("alias", help="teach a concept: TERM means WORDS")
    a.add_argument("term")
    a.add_argument("words", nargs="+")

    sub.add_parser("stats", help="counts and integrity check")
    e = sub.add_parser("export", help="full JSON backup")
    e.add_argument("path")
    d = sub.add_parser("forget", help="delete one memory")
    d.add_argument("id", type=int)

    args = p.parse_args(argv)
    store = Store(args.db)
    vectors = None
    if not args.no_meaning and vec.available():
        vectors = vec.VectorIndex(args.db + ".chroma")
    elif args.cmd == "sync":
        print("meaning search is off: install chromadb (pip install -r requirements-v2.txt)")
        return 1
    mem = MemoryLayer(store, args.project, vectors)
    out = sys.stdout

    if args.cmd == "remember":
        oid = mem.remember(args.title, args.narrative, args.type,
                           [f.strip() for f in args.facts.split("|") if f.strip()],
                           [t.strip() for t in args.tags.split(",") if t.strip()])
        print(f"saved #{oid}", file=out)
    elif args.cmd == "search":
        hits = mem.mem_search(args.query, args.limit)
        for h in hits:
            d = f", distance {h['distance']}" if "distance" in h else ""
            print(f"#{h['id']} [{h['type']}] {h['title']}  ({h['via']}{d})", file=out)
        if not hits:
            print("no matches", file=out)
    elif args.cmd == "get":
        print(json.dumps(mem.mem_get(args.ids), indent=2, ensure_ascii=False), file=out)
    elif args.cmd == "index":
        print(mem.index(), file=out)
    elif args.cmd == "alias":
        mem.add_alias(" ".join([args.term]), *args.words)
        print(f"alias: {args.term} -> {' '.join(args.words)}", file=out)
    elif args.cmd == "stats":
        st = store.stats()
        st["tokens_raw_vs_kept"] = store.token_totals()
        st["meaning_index"] = (f"on, {vectors.count()} vectors" if vectors
                               else "off (chromadb not installed)" if not vec.available() else "off")
        print(json.dumps(st, indent=2), file=out)
    elif args.cmd == "export":
        with open(args.path, "w", encoding="utf-8") as f:
            json.dump(store.export(), f, indent=2, ensure_ascii=False)
        print(f"exported to {args.path}", file=out)
    elif args.cmd == "forget":
        print("deleted" if mem.forget(args.id) else "no such id", file=out)
    elif args.cmd == "sync":
        print(json.dumps(vectors.sync(store)), file=out)
    store.close()
    return 0
