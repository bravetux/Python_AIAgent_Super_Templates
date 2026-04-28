"""Adapter tests: in_process resolution + shape normalisation + http stream parsing."""

import json

import httpx
import pytest

from {{ project_slug_underscore }}.adapters import http as http_adapter
from {{ project_slug_underscore }}.adapters import in_process as ip
from {{ project_slug_underscore }}.adapters.shapes import normalise
from {{ project_slug_underscore }}.flow import SlotConfig


def test_text_shape_passthrough() -> None:
    assert normalise("text", "hi") == "hi"
    assert normalise("text", 42) == "42"


def test_retrieval_shape_joins_hits() -> None:
    hits = [
        {"text": "alpha", "metadata": {"source": "a.md"}},
        {"text": "beta",  "metadata": {}},
    ]
    out = normalise("retrieval", hits)
    assert "alpha" in out and "beta" in out


def test_tool_call_shape_picks_text_field() -> None:
    out = normalise("tool_call", {"text": "ok", "stderr": ""})
    assert out == "ok"


async def test_in_process_calls_factory(tmp_path, monkeypatch) -> None:
    """Importable module exposes a sync factory; adapter resolves and runs it."""
    pkg = tmp_path / "tinymod.py"
    pkg.write_text(
        "def build():\n"
        "    def run(text):\n"
        "        return f'echo:{text}'\n"
        "    return run\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    ip._resolve.cache_clear()

    slot = SlotConfig(name="t", coupling="in_process", module="tinymod", function="build")
    out = await ip.call(slot, "ping")
    assert out == "echo:ping"


async def test_http_decodes_data_stream(monkeypatch) -> None:
    """The HTTP adapter concatenates 0:'text' chunks and ignores the rest."""

    def handler(request: httpx.Request) -> httpx.Response:
        body = (
            f'0:{json.dumps("Hello ")}\n'
            f'0:{json.dumps("world")}\n'
            f'd:{json.dumps({"finishReason": "stop"})}\n'
        )
        return httpx.Response(200, text=body)

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    class _Patched(real_async_client):
        def __init__(self, *args, **kwargs):
            kwargs["transport"] = transport
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(http_adapter.httpx, "AsyncClient", _Patched)
    slot = SlotConfig(name="t", coupling="http", url="http://example/test")
    out = await http_adapter.call(slot, "anything")
    assert out == "Hello world"


async def test_http_raises_for_status(monkeypatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    class _Patched(real_async_client):
        def __init__(self, *args, **kwargs):
            kwargs["transport"] = transport
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(http_adapter.httpx, "AsyncClient", _Patched)
    slot = SlotConfig(name="t", coupling="http", url="http://example/test")
    with pytest.raises(httpx.HTTPStatusError):
        await http_adapter.call(slot, "x")
