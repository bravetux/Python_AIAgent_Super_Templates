"""Agent slot adapters. Each maps a SlotConfig + input string to an output string."""

from collections.abc import Awaitable, Callable
from typing import Protocol

from {{ project_slug_underscore }}.flow import SlotConfig


class SlotCallable(Protocol):
    async def __call__(self, slot: SlotConfig, payload: str) -> str: ...


def get_adapter(coupling: str) -> SlotCallable:
    if coupling == "in_process":
        from .in_process import call as _call
        return _call
    if coupling == "http":
        from .http import call as _call
        return _call
    raise ValueError(f"unknown coupling: {coupling!r}")


__all__ = ["SlotCallable", "get_adapter"]
