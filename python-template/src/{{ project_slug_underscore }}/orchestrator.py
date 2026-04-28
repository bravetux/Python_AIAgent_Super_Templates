"""DAG executor. Runs slots in topological waves; independent slots in a wave run concurrently."""

import asyncio
from typing import Any

import networkx as nx

from {{ project_slug_underscore }}.adapters import get_adapter
from {{ project_slug_underscore }}.flow import FlowConfig
from {{ project_slug_underscore }}.settings import get_settings


_JOIN_SEPARATOR = "\n\n---\n\n"


async def run(input_text: str, flow: FlowConfig) -> str:
    """Execute the flow and return the value bound to the `output` node."""
    g = flow.graph()
    if "input" not in g or "output" not in g:
        raise ValueError("flow must include `input` and `output` nodes")

    # Optional supervisor: prune the graph to a single chosen branch.
    if flow.supervisor:
        from {{ project_slug_underscore }}.supervisor import classify

        chosen = classify(input_text, flow.supervisor)
        g = _prune_to_route(g, chosen)

    state: dict[str, str] = {"input": input_text}
    settings = get_settings()
    semaphore = asyncio.Semaphore(settings.max_parallelism)

    for wave in _topo_waves(g):
        ready = [n for n in wave if n not in {"input", "output"} and n in flow.slots]
        if not ready:
            continue
        coros = [_call_slot(n, flow, g, state, semaphore) for n in ready]
        results = await asyncio.gather(*coros)
        for slot_name, value in zip(ready, results, strict=True):
            state[slot_name] = value

    # The output node's value is the join of its predecessors' values.
    output_inputs = [state[p] for p in g.predecessors("output") if p in state]
    if not output_inputs:
        raise RuntimeError("no slot produced output; check edges from your last slot to `output`")
    return _JOIN_SEPARATOR.join(output_inputs)


async def _call_slot(
    slot_name: str,
    flow: FlowConfig,
    g: nx.DiGraph,
    state: dict[str, str],
    semaphore: asyncio.Semaphore,
) -> str:
    slot = flow.slots[slot_name]
    adapter = get_adapter(slot.coupling)

    inputs = [state[p] for p in g.predecessors(slot_name) if p in state]
    if not inputs:
        raise RuntimeError(f"slot {slot_name!r}: no upstream values available")
    payload = inputs[0] if len(inputs) == 1 else _JOIN_SEPARATOR.join(inputs)

    async with semaphore:
        return await adapter(slot, payload)


def _topo_waves(g: nx.DiGraph) -> list[list[Any]]:
    """Group nodes into waves where every node in a wave has no edges into the same wave."""
    return [list(wave) for wave in nx.topological_generations(g)]


def _prune_to_route(g: nx.DiGraph, target: str) -> nx.DiGraph:
    """Keep only nodes on a path from `input` to `output` that pass through `target`."""
    if target not in g:
        raise ValueError(f"supervisor chose unknown slot: {target!r}")
    keep = {"input", "output", target}
    keep |= nx.ancestors(g, target)
    keep |= nx.descendants(g, target)
    keep |= {"input", "output"}
    return g.subgraph(keep).copy()
