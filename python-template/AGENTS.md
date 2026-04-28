# Coding-agent guidelines for {{ project_slug }}

This is a **multi-agent orchestrator**. When editing this codebase:

## Layout
- `flow.yaml` — declarative graph. Slots + edges + optional supervisor block.
- `src/{{ project_slug_underscore }}/flow.py` — YAML schema + loader. Validation lives here.
- `src/{{ project_slug_underscore }}/orchestrator.py` — async DAG executor. Topo-sorts the graph and runs waves concurrently up to `MAX_PARALLELISM`.
- `src/{{ project_slug_underscore }}/adapters/` — one module per coupling mode (`in_process.py`, `http.py`) plus shape normalisers (`shapes.py`).
- `src/{{ project_slug_underscore }}/supervisor.py` — only present when `flow.yaml` has a `supervisor` block. Tiny LLM-judge that routes input to one slot.
- `src/{{ project_slug_underscore }}/cli.py` — Typer CLI.

## Conventions
- Adding a new coupling mode = new file in `adapters/` + branch in `adapters/__init__.py:get_adapter()`.
- Adding a new shape = new normaliser function in `adapters/shapes.py` + listed in the `Literal` type.
- The orchestrator never mutates slot output — it only threads it forward. If you want to transform, add an explicit "transformer" slot.
- Parallel slots that share a successor have their outputs joined with `\n\n---\n\n` before the next slot sees them.
- Never hardcode credentials. Read all config from `Settings` (loaded from `.env`).

## Testing
- `tests/fixtures/` has 4 example flow YAMLs (sequential, parallel, supervisor, dag).
- Tests use stub adapters that return canned strings — no real LLM, no real HTTP.

## Quality gates
- `make lint` — Ruff
- `make typecheck` — ty
- `make test` — pytest (async mode auto)
- `make validate` — sanity-check `flow.yaml` parses and is acyclic.
- pre-commit hooks run on every commit (installed by `make install`).
