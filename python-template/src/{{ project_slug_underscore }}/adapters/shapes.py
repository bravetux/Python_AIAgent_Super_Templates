"""Shape normalisers — convert framework-specific outputs into a single string for downstream slots.

Add a new shape:
1. Extend the `Shape` Literal in `flow.py`.
2. Add a branch here.
"""

from typing import Any


def normalise(shape: str, raw: Any) -> str:
    if shape == "text":
        return _to_text(raw)
    if shape == "retrieval":
        return _from_retrieval(raw)
    if shape == "tool_call":
        return _from_tool_call(raw)
    if shape == "audio":
        return _to_text(raw)  # voice agents typically return final transcripts
    raise ValueError(f"unknown shape: {shape!r}")


def _to_text(raw: Any) -> str:
    if isinstance(raw, str):
        return raw
    if hasattr(raw, "content"):  # e.g. an LLM Message
        return str(raw.content)
    return str(raw)


def _from_retrieval(raw: Any) -> str:
    """Accepts a list of {text, score, metadata} hits (RAG template shape)."""
    if isinstance(raw, str):
        return raw
    if not isinstance(raw, list):
        return str(raw)
    parts: list[str] = []
    for hit in raw:
        if isinstance(hit, dict):
            text = hit.get("text", "")
            src = (hit.get("metadata") or {}).get("source", "")
            parts.append(f"- {text} (source: {src})" if src else f"- {text}")
        elif hasattr(hit, "text"):
            parts.append(f"- {hit.text}")
        else:
            parts.append(f"- {hit}")
    return "\n".join(parts)


def _from_tool_call(raw: Any) -> str:
    """Accepts the JSON-serializable result of an MCP tool call."""
    if isinstance(raw, str):
        return raw
    if isinstance(raw, dict):
        # Common keys: text, result, output. Fall through to JSON-ish stringification.
        for key in ("text", "result", "output", "answer"):
            if key in raw:
                return _to_text(raw[key])
    return str(raw)
