"""flow.yaml schema, validation, cycle detection."""

from pathlib import Path

import pytest

from {{ project_slug_underscore }}.flow import load_flow


FIXTURES = Path(__file__).parent / "fixtures"


def test_loads_sequential() -> None:
    cfg = load_flow(FIXTURES / "flow_sequential.yaml")
    assert set(cfg.slots) == {"agent_a", "agent_b"}
    assert len(cfg.edges) == 3


def test_loads_parallel() -> None:
    cfg = load_flow(FIXTURES / "flow_parallel.yaml")
    assert set(cfg.slots) == {"agent_a", "agent_b", "agent_z"}


def test_loads_supervisor_with_routes() -> None:
    cfg = load_flow(FIXTURES / "flow_supervisor.yaml")
    assert [r.target for r in cfg.supervisor] == ["coder", "generalist"]


def test_unknown_edge_target_rejected(tmp_path) -> None:
    f = tmp_path / "f.yaml"
    f.write_text(
        "slots:\n  a:\n    coupling: in_process\n    module: x\n    function: y\n"
        "edges:\n  - { from: a, to: missing }\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unknown target"):
        load_flow(f)


def test_in_process_requires_module_and_function(tmp_path) -> None:
    f = tmp_path / "f.yaml"
    f.write_text("slots:\n  a:\n    coupling: in_process\nedges: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="requires `module` and `function`"):
        load_flow(f)


def test_http_requires_url(tmp_path) -> None:
    f = tmp_path / "f.yaml"
    f.write_text("slots:\n  a:\n    coupling: http\nedges: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="requires `url`"):
        load_flow(f)


def test_cycle_rejected(tmp_path) -> None:
    f = tmp_path / "f.yaml"
    f.write_text(
        "slots:\n"
        "  a:\n    coupling: in_process\n    module: x\n    function: y\n"
        "  b:\n    coupling: in_process\n    module: x\n    function: y\n"
        "edges:\n  - { from: a, to: b }\n  - { from: b, to: a }\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="cycles"):
        load_flow(f)
