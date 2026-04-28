"""Run the DAG executor against the four fixture flows using the stub agents."""

import sys
from pathlib import Path

import pytest

from {{ project_slug_underscore }}.flow import load_flow
from {{ project_slug_underscore }}.orchestrator import run as run_flow

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _expose_stubs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make tests/fixtures/stubs.py importable as the `stubs` module."""
    monkeypatch.syspath_prepend(str(FIXTURES))
    # Also drop the in_process resolver cache so each test gets fresh stubs.
    from {{ project_slug_underscore }}.adapters import in_process as ip
    ip._resolve.cache_clear()
    if "stubs" in sys.modules:
        del sys.modules["stubs"]


async def test_sequential() -> None:
    cfg = load_flow(FIXTURES / "flow_sequential.yaml")
    out = await run_flow("hi", cfg)
    assert out == "B(A(hi))"


async def test_parallel_fan_out_then_join() -> None:
    cfg = load_flow(FIXTURES / "flow_parallel.yaml")
    out = await run_flow("hi", cfg)
    # agent_z receives the joined output of agent_a + agent_b.
    assert "A(hi)" in out
    assert "B(hi)" in out
    assert out.startswith("Z[")


async def test_dag_topology() -> None:
    cfg = load_flow(FIXTURES / "flow_dag.yaml")
    out = await run_flow("x", cfg)
    assert "A(x)" in out and "B(x)" in out
    assert out.startswith("Z[")


async def test_supervisor_routes_by_regex() -> None:
    cfg = load_flow(FIXTURES / "flow_supervisor.yaml")
    out = await run_flow("please debug this", cfg)
    assert out == "A(please debug this)"          # coder branch
    out2 = await run_flow("hello there", cfg)
    assert out2 == "B(hello there)"               # generalist fallback
