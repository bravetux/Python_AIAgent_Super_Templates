"""flow.yaml schema, loader, and validator."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import networkx as nx
import yaml

Coupling = Literal["in_process", "http"]
Shape = Literal["text", "retrieval", "tool_call", "audio"]


@dataclass(frozen=True)
class SlotConfig:
    name: str
    coupling: Coupling
    shape: Shape = "text"
    module: str | None = None
    function: str | None = None
    url: str | None = None

    def __post_init__(self) -> None:
        if self.coupling == "in_process":
            if not self.module or not self.function:
                raise ValueError(f"slot {self.name!r}: in_process requires `module` and `function`")
        elif self.coupling == "http":
            if not self.url:
                raise ValueError(f"slot {self.name!r}: http requires `url`")


@dataclass(frozen=True)
class Edge:
    src: str
    dst: str


@dataclass(frozen=True)
class SupervisorRoute:
    pattern: str
    target: str


@dataclass(frozen=True)
class FlowConfig:
    slots: dict[str, SlotConfig]
    edges: list[Edge]
    supervisor: list[SupervisorRoute] = field(default_factory=list)

    def graph(self) -> nx.DiGraph:
        g: nx.DiGraph = nx.DiGraph()
        g.add_node("input")
        g.add_node("output")
        for name in self.slots:
            g.add_node(name)
        for e in self.edges:
            g.add_edge(e.src, e.dst)
        return g


def load_flow(path: str | Path) -> FlowConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"flow.yaml root must be a mapping; got {type(raw).__name__}")

    slot_map: dict[str, SlotConfig] = {}
    for name, body in (raw.get("slots") or {}).items():
        if not isinstance(body, dict):
            raise ValueError(f"slot {name!r} must be a mapping")
        slot_map[name] = SlotConfig(
            name=name,
            coupling=body.get("coupling", "in_process"),
            shape=body.get("shape", "text"),
            module=body.get("module"),
            function=body.get("function"),
            url=body.get("url"),
        )

    edges: list[Edge] = []
    valid_nodes = {"input", "output", *slot_map.keys()}
    for item in raw.get("edges") or []:
        if not isinstance(item, dict) or "from" not in item or "to" not in item:
            raise ValueError(f"edge {item!r}: requires `from` and `to`")
        if item["from"] not in valid_nodes:
            raise ValueError(f"edge {item!r}: unknown source {item['from']!r}")
        if item["to"] not in valid_nodes:
            raise ValueError(f"edge {item!r}: unknown target {item['to']!r}")
        edges.append(Edge(src=item["from"], dst=item["to"]))

    supervisor: list[SupervisorRoute] = []
    for item in (raw.get("supervisor") or {}).get("routes") or []:
        if "match" not in item or "to" not in item:
            raise ValueError(f"supervisor route {item!r}: requires `match` and `to`")
        if item["to"] not in slot_map:
            raise ValueError(f"supervisor route {item!r}: unknown slot {item['to']!r}")
        supervisor.append(SupervisorRoute(pattern=item["match"], target=item["to"]))

    cfg = FlowConfig(slots=slot_map, edges=edges, supervisor=supervisor)
    cycles = list(nx.simple_cycles(cfg.graph()))
    if cycles:
        raise ValueError(f"flow.yaml has cycles: {cycles}")
    return cfg


def render_ascii(cfg: FlowConfig) -> str:
    """Render the flow as an ASCII summary."""
    lines = [f"slots: {len(cfg.slots)}, edges: {len(cfg.edges)}, supervisor: {bool(cfg.supervisor)}"]
    for e in cfg.edges:
        lines.append(f"  {e.src}  ->  {e.dst}")
    if cfg.supervisor:
        lines.append("supervisor routes:")
        for r in cfg.supervisor:
            lines.append(f"  match {r.pattern!r}  ->  {r.target}")
    return "\n".join(lines)


def slot_table(cfg: FlowConfig) -> list[dict[str, Any]]:
    return [
        {
            "name": s.name,
            "coupling": s.coupling,
            "shape": s.shape,
            "target": s.url if s.coupling == "http" else f"{s.module}.{s.function}",
        }
        for s in cfg.slots.values()
    ]
