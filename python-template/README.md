# {{ project_slug }}

> {{ project_description }}

A multi-agent orchestrator scaffolded with **{{ agent_count }} slots**, coupling=`{{ coupling }}`, flow_pattern=`{{ flow_pattern }}`. Edit `flow.yaml` to point each slot at a real agent.

## Quick start

```bash
cp .env.example .env
make install
# Edit flow.yaml — point each slot at a module (in-process) or url (http).
make validate                  # parse + topo-check; prints the graph
make run input="hello"
```

## What's inside

- `flow.yaml` — the orchestration declaration. Edit this.
- `src/{{ project_slug_underscore }}/orchestrator.py` — DAG executor (asyncio + topo sort).
- `src/{{ project_slug_underscore }}/flow.py` — YAML schema + loader.
- `src/{{ project_slug_underscore }}/adapters/` — `in_process.py`, `http.py`, plus shape normalisers.
- `src/{{ project_slug_underscore }}/cli.py` — Typer CLI: `run`, `validate`, `list-slots`.

## flow.yaml

Each slot identifies an agent. Edges declare data flow. Independent edges run in parallel.

```yaml
slots:
  researcher:
    coupling: in_process
    module: my_research_agent
    function: build_orchestrator
    shape: text

edges:
  - { from: input, to: researcher }
  - { from: researcher, to: output }
```

`shape` may be `text` (default), `retrieval` (RAG hits), `tool_call` (MCP tool result), or `audio` (voice transcript).

## Adding more slots

Edit `flow.yaml` and add another entry under `slots:` plus the edges it participates in. Re-run `make validate` to confirm the graph is still a DAG. **No upper limit** on slot count — the DAG executor schedules concurrent slots up to `MAX_PARALLELISM`.

## Testing

```bash
make test
make lint
make typecheck
```

## Docker

```bash
make docker-build
make docker-run input="hello"
```
