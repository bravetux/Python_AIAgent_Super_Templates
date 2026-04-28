"""In-process adapter — `importlib`-loads the agent's `function` and calls it.

Cached so repeated calls in the same flow don't re-import.
"""

import asyncio
import importlib
import inspect
from functools import lru_cache

from {{ project_slug_underscore }}.adapters.shapes import normalise
from {{ project_slug_underscore }}.flow import SlotConfig


@lru_cache(maxsize=128)
def _resolve(module: str, function: str):
    mod = importlib.import_module(module)
    factory = getattr(mod, function)
    if inspect.iscoroutinefunction(factory):
        raise TypeError(f"{module}.{function} must be a sync factory returning the agent callable")
    return factory()


async def call(slot: SlotConfig, payload: str) -> str:
    if not slot.module or not slot.function:
        raise RuntimeError(f"slot {slot.name!r}: missing module/function for in_process coupling")
    agent = _resolve(slot.module, slot.function)
    if inspect.iscoroutinefunction(agent):
        raw = await agent(payload)
    else:
        raw = await asyncio.to_thread(agent, payload)
    return normalise(slot.shape, raw)
