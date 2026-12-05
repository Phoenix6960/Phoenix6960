"""The Compressor: one tool call -> one short observation.

v1 is RULE-BASED (no LLM, no key, fully predictable). The post used a Groq model
in JSON mode; that is a drop-in upgrade later: anything that returns the same
dict shape can replace `compress_tool_event`.

Key idea from the post: the WHY lives only in what the user typed, never in the
code. So the user's prompt for the session is folded into every change note.
"""
from __future__ import annotations

import csv
import difflib
import io
import json
from pathlib import PurePath

from .store import estimate_tokens

MAX_FACTS = 6
TOOL_OUTPUT_CHARS = 2000      # raw tool output is cut to this before compression


def _short(text: str, n: int = 160) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _describe_file(path: str, content: str) -> list[str]:
    """Facts about a file's content without keeping the content itself."""
    facts: list[str] = []
    lines = content.splitlines()
    suffix = PurePath(path).suffix.lower()
    if suffix == ".csv" and lines:
        rows = list(csv.reader(io.StringIO(content)))
        facts.append(f"{path} is a CSV with {len(rows) - 1} rows; columns: {', '.join(rows[0])}")
        if len(rows) > 1:
            facts.append(f"first row: {', '.join(rows[1])}")
    elif suffix == ".json":
        try:
            data = json.loads(content)
            if isinstance(data, dict):
                facts.append(f"{path} keys: " + ", ".join(f"{k}={v}" for k, v in list(data.items())[:8]))
        except json.JSONDecodeError:
            facts.append(f"{path} is not valid JSON")
    elif suffix == ".py":
        defs = [l.strip().split("(")[0].replace("def ", "") for l in lines if l.lstrip().startswith("def ")]
        if defs:
            facts.append(f"{path} defines: {', '.join(defs[:8])}")
    if not facts:
        facts.append(f"{path}: {len(lines)} lines")
    return facts


def _diff_facts(path: str, old: str, new: str) -> list[str]:
    """'restaurant: 18 -> 5' style facts from a before/after pair."""
    facts = []
    old_l, new_l = old.splitlines(), new.splitlines()
    removed = [l.strip() for l in old_l if l not in new_l and l.strip()]
    added = [l.strip() for l in new_l if l not in old_l and l.strip()]
    for a, b in zip(removed, added):
        facts.append(f"{path}: `{_short(a, 70)}` -> `{_short(b, 70)}`")
    for b in added[len(removed):]:
        facts.append(f"{path}: added `{_short(b, 80)}`")
    for a in removed[len(added):]:
        facts.append(f"{path}: removed `{_short(a, 80)}`")
    return facts or [f"{path}: rewritten ({len(list(difflib.unified_diff(old_l, new_l)))} diff lines)"]


def compress_tool_event(tool_name: str, tool_input: dict, tool_output: str,
                        prompt: str | None = None) -> dict:
    """Return {type, title, narrative, facts, files, raw_tokens, tokens}."""
    tool_output = tool_output or ""
    raw_tokens = estimate_tokens(json.dumps(tool_input) + tool_output)
    clipped = tool_output[:TOOL_OUTPUT_CHARS]
    path = str(tool_input.get("path", "") or "")
    why = f" Reason given by the user: {_short(prompt, 240)}" if prompt else ""

    if tool_name == "read_file":
        obs = dict(type="discovery", title=f"Read {path}",
                   narrative=f"Read {path} to understand it.",
                   facts=_describe_file(path, tool_output), files=[path])
    elif tool_name in ("edit_file", "write_file"):
        old = tool_input.get("old", "")
        new = tool_input.get("new", tool_input.get("content", ""))
        facts = _diff_facts(path, old, new) if old else _describe_file(path, new)
        obs = dict(type="change", title=f"Changed {path}: {_short(facts[0].split(': ', 1)[-1], 90)}",
                   narrative=f"Edited {path}.{why}", facts=facts, files=[path])
    elif tool_name == "list_files":
        names = [l for l in clipped.splitlines() if l.strip()]
        obs = dict(type="discovery", title=f"Listed {path or 'project'} ({len(names)} entries)",
                   narrative="Looked at the project layout.",
                   facts=[", ".join(names[:20])], files=[])
    else:
        obs = dict(type="note", title=f"Ran {tool_name}",
                   narrative=_short(f"{json.dumps(tool_input)} -> {clipped}", 300) + why,
                   facts=[], files=[path] if path else [])

    obs["facts"] = obs["facts"][:MAX_FACTS]
    obs["raw_tokens"] = raw_tokens
    obs["tokens"] = estimate_tokens(obs["title"] + obs["narrative"] + "".join(obs["facts"]))
    return obs
