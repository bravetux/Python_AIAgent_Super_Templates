"""HTTP adapter — streams from a service speaking the Vercel AI SDK Data Stream Protocol.

Each line of the response is `<TYPE_ID>:<JSON_VALUE>`; we forward `0:` text chunks
and ignore the rest. Mirrors the decoder in `python_chainlit_template/.../client.py`.
"""

import json

import httpx

from {{ project_slug_underscore }}.adapters.shapes import normalise
from {{ project_slug_underscore }}.flow import SlotConfig


_TIMEOUT = httpx.Timeout(60.0, read=None)


async def call(slot: SlotConfig, payload: str) -> str:
    if not slot.url:
        raise RuntimeError(f"slot {slot.name!r}: missing url for http coupling")
    body = {"messages": [{"role": "user", "content": payload}]}
    chunks: list[str] = []
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        async with client.stream("POST", slot.url, json=body) as resp:
            resp.raise_for_status()
            buffer = ""
            async for piece in resp.aiter_text():
                buffer += piece
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if line.startswith("0:"):
                        try:
                            chunks.append(json.loads(line[2:]))
                        except json.JSONDecodeError:
                            continue
    raw = "".join(chunks)
    return normalise(slot.shape, raw)
