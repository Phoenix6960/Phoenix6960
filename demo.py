"""Two-session demo, no agent and no API key needed.

Session 1 plays the agent: it reads files, edits the GST rate, and the hooks
write memory. Session 2 runs in a NEW PROCESS with an EMPTY conversation and
asks "why is the restaurant GST rate 5%? who decided?".

    python demo.py session1     # writes memory into demo_memory.db
    python demo.py session2     # brand-new process reads it back
    python demo.py reset        # start over
"""
import json
import shutil
import sys
from pathlib import Path

from memory_center import MemoryLayer, Store
from memory_center import vectors as vec

ROOT = Path(__file__).parent
DB = ROOT / "demo_memory.db"
WORK = ROOT / "workspace"
CHROMA = ROOT / "demo_memory.db.chroma"


def layer() -> MemoryLayer:
    v = vec.VectorIndex(CHROMA) if vec.available() else None
    print(f"[meaning search: {'ON' if v else 'OFF - pip install -r requirements-v2.txt'}]")
    return MemoryLayer(Store(DB), project="billing", vectors=v)
PROMPT = ("Change the restaurant GST rate to 5%. Priya Iyer, our accountant, confirmed "
          "on a call that restaurant clients like Sharma Foods are under the composition scheme.")


def session1():
    if WORK.exists():
        shutil.rmtree(WORK)
    shutil.copytree(ROOT / "sample", WORK)          # the agent only edits a copy
    mem = layer()
    print(mem.session_start())
    mem.user_prompt(PROMPT)

    # --- the "agent" works; after every tool call the hook fires ---
    for name in ("customers.csv", "rates.json"):
        text = (WORK / name).read_text()
        mem.post_tool_use("read_file", {"path": name}, text)
    old = (WORK / "rates.json").read_text()
    new = old.replace('"restaurant": 18', '"restaurant": 5')
    (WORK / "rates.json").write_text(new)
    mem.post_tool_use("edit_file", {"path": "rates.json", "old": old, "new": new}, "ok")
    mem.post_tool_use("mem_search", {"query": "x"}, "")   # skipped on purpose

    mem.session_end(next_steps="Re-issue March invoices for restaurant clients.")
    raw, kept = mem.store.token_totals()
    print(f"\nSession 1 done. Tool output ~{raw} tokens -> memory keeps ~{kept} tokens.")


def session2():
    mem = layer()
    index = mem.session_start()
    print(index, f"\n[layer 1: ~{mem.cost(index)} tokens]\n")
    hits = mem.mem_search("restaurant rate updated")
    print(json.dumps(hits, indent=1), f"\n[layer 2: ~{mem.cost(hits)} tokens]\n")
    detail = mem.mem_get([h["id"] for h in hits if h["type"] == "change"][:1])
    print(json.dumps(detail, indent=1, ensure_ascii=False), f"\n[layer 3: ~{mem.cost(detail)} tokens]\n")
    for q in ("who approved the tax cut for eateries", "best pizza recipe"):
        print(f"\nSearch {q!r}:")
        for h in mem.mem_search(q):
            print(f"  #{h['id']} {h['title'][:60]}  via {h['via']} {h.get('distance', '')}")
        print("  (nothing close enough)" if not mem.mem_search(q) else "", end="")
    mem.add_alias("eateries", "restaurant")    # concept table still works beside meaning
    mem.session_end()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "session1"
    if cmd == "reset":
        for p in (DB, Path(str(DB) + "-wal"), Path(str(DB) + "-shm")):
            p.unlink(missing_ok=True)
        shutil.rmtree(WORK, ignore_errors=True)
        shutil.rmtree(CHROMA, ignore_errors=True)
        print("reset done")
    else:
        {"session1": session1, "session2": session2}[cmd]()
