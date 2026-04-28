"""Typer CLI: `run`, `validate`, `list-slots`."""

import asyncio
from pathlib import Path

import typer
from rich import print
from rich.table import Table

from {{ project_slug_underscore }}.flow import load_flow, render_ascii, slot_table
from {{ project_slug_underscore }}.orchestrator import run as run_flow

app = typer.Typer(help="{{ project_description }}", add_completion=False)

DEFAULT_FLOW = Path("flow.yaml")


@app.command("run")
def run_cmd(
    input: str = typer.Argument(..., help="The input string for the flow."),
    flow: Path = typer.Option(DEFAULT_FLOW, "--flow", "-f", exists=True, dir_okay=False),
) -> None:
    """Execute the flow with the given input."""
    cfg = load_flow(flow)
    out = asyncio.run(run_flow(input, cfg))
    print(out)


@app.command("validate")
def validate_cmd(
    flow: Path = typer.Option(DEFAULT_FLOW, "--flow", "-f", exists=True, dir_okay=False),
) -> None:
    """Parse + topo-check the flow and print a summary."""
    cfg = load_flow(flow)
    print("[green]flow.yaml is valid (acyclic).[/green]")
    print(render_ascii(cfg))


@app.command("list-slots")
def list_slots_cmd(
    flow: Path = typer.Option(DEFAULT_FLOW, "--flow", "-f", exists=True, dir_okay=False),
) -> None:
    """List the slots declared in the flow."""
    cfg = load_flow(flow)
    table = Table("name", "coupling", "shape", "target", title="Slots")
    for row in slot_table(cfg):
        table.add_row(row["name"], row["coupling"], row["shape"], row["target"])
    print(table)
