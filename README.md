# Python AI Agent Super Templates (`Python_AIAgent_Super_Templates`)

A Copier template for the **orchestration layer** that wires multiple agents from the [`bravetux/*` template family](https://github.com/bravetux/Python_AIAgent_Templates) into a single pipeline. Pick how many agents to scaffold (default **6**, no upper limit), how they're coupled (in-process imports or HTTP services), and which flow pattern (sequential, parallel fan-out, supervisor router, or arbitrary DAG).

> **Why "Super Templates"?** This is a meta-template — it scaffolds a project that orchestrates instances of the other 22 templates. Pick this one when you've already prototyped individual agents and you need to compose them into a real system.

## Why this template
- **Compose any of the 22 bravetux templates** as agent slots — framework agents, RAG, browser, sandboxed-codegen, voice, even MCP servers.
- **Two coupling modes** at scaffold time: **in-process** (editable path-dep imports) for the fastest dev loop, or **HTTP** (Vercel AI SDK Data Stream) for production decoupling.
- **One DAG executor underneath all four flow patterns** — sequential is a chain, parallel is a star, supervisor is a routed DAG. You can mix patterns in a single `flow.yaml`.
- **No agent count limit** — default is 6 because that's enough for most real systems, but the orchestrator handles arbitrary counts.

## Technology stack
- Python 3.12, async-first orchestrator on `asyncio.gather` + `networkx` for the DAG.
- `httpx` for HTTP coupling, plain `importlib` for in-process coupling.
- [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/), [Typer](https://typer.tiangolo.com/), [PyYAML](https://pyyaml.org/), [Copier](https://copier.readthedocs.io/), [uv](https://docs.astral.sh/uv/), [ruff](https://docs.astral.sh/ruff/), `pre-commit`, `pytest`, [MkDocs](https://www.mkdocs.org/) Material, [Docker](https://www.docker.com/).

## Usage

```bash
uvx copier copy gh:bravetux/Python_AIAgent_Super_Templates my_orchestrator \
  --data package_name=my_orchestrator \
  --data project_description="My multi-agent pipeline" \
  --data github_username=YOU \
  --data agent_count=6 \
  --data coupling=in_process \
  --data flow_pattern=sequential
```

## Quick start

```bash
cd my_orchestrator
cp .env.example .env
make install
# Edit flow.yaml: point each slot at a real agent (module path or HTTP URL).
make validate                  # parse + topo-check; prints the graph
make run input="hello"
```

## Generated project structure

```
your-project/
├── pyproject.toml
├── Makefile
├── flow.yaml                       # the orchestration declaration (you edit this)
├── main.py
├── .env.example
├── AGENTS.md
├── src/<package>/
│   ├── settings.py
│   ├── flow.py                     # YAML schema + loader + validator
│   ├── orchestrator.py             # DAG executor (asyncio + topo sort)
│   ├── adapters/
│   │   ├── __init__.py             # AgentSlot Protocol + factory
│   │   ├── http.py                 # streams Vercel AI SDK Data Stream chunks
│   │   ├── in_process.py           # imports agent.run via importlib
│   │   └── shapes.py               # normalisers for retrieval/tool_call/audio shapes
│   ├── supervisor.py               # only when flow_pattern=supervisor
│   └── cli.py                      # typer: run, validate, list-slots
├── tests/
│   ├── fixtures/                   # 4 example flow.yaml files
│   ├── test_flow_loader.py
│   ├── test_orchestrator.py
│   └── test_adapters.py
├── docker/
└── scripts/
```

## `flow.yaml` shape

```yaml
slots:
  researcher:
    coupling: in_process            # or http
    module: my_research_agent       # python_ai_agno_template-derived project
    function: build_orchestrator    # zero-arg fn returning Callable[[str], str]
    shape: text                     # text | retrieval | tool_call | audio

  fact_checker:
    coupling: in_process
    module: my_factcheck_agent
    function: build_orchestrator
    shape: text

  summarizer:
    coupling: http
    url: http://localhost:8001/chat/stream
    shape: text

# Edges declare data flow. Edges with no shared vertex run in parallel.
edges:
  - { from: input,        to: researcher }
  - { from: researcher,   to: fact_checker }
  - { from: fact_checker, to: summarizer }
  - { from: summarizer,   to: output }

# Optional supervisor block (only required when flow_pattern=supervisor):
supervisor:
  routes:
    - { match: "code|debug|stack trace", to: coder }
    - { match: ".*",                     to: generalist }
```

`flow.py` validates the YAML, builds a `networkx.DiGraph`, and rejects cycles.

## Flow pattern examples

The example `flow.yaml` shipped with the project depends on the `flow_pattern` you chose at scaffold time, but **the DAG executor handles all four**:

- `sequential`: `input → A → B → C → output`
- `parallel`: `input → {A, B, C} → output` (fan-out + reduce, results joined)
- `supervisor`: a supervisor block routes input to one of the other slots
- `dag`: arbitrary topology (declared in YAML); independent slots run concurrently

You can edit `flow.yaml` after scaffolding to switch patterns or mix them.

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `COUPLING` | (chosen at scaffold) | `in_process` or `http` (override the default for a slot in `flow.yaml`) |
| `LLM_PROVIDER` | (chosen at scaffold) | `anthropic` or `openai` (used by the supervisor) |
| `ANTHROPIC_API_KEY` | | Required when supervisor uses Anthropic |
| `OPENAI_API_KEY` | | Required when supervisor uses OpenAI |
| `MODEL_ID` | `claude-sonnet-4-6` | Anthropic model |
| `OPENAI_MODEL_ID` | `gpt-4o-mini` | OpenAI model |
| `MAX_PARALLELISM` | `4` | Cap concurrent slot calls in a wave |
| `LOG_LEVEL` | `INFO` | |

## Makefile commands

| Command | Description |
|---------|-------------|
| `make install` | Installs dependencies and pre-commit hooks |
| `make validate` | Parse + topo-check `flow.yaml`; prints the graph as ASCII |
| `make run input="..."` | Execute the flow with `input` |
| `make list-slots` | Print each declared slot with its module/url and shape |
| `make test` | pytest |
| `make lint` | Ruff |
| `make typecheck` | `ty` |
| `make format` | Ruff format |
| `make docs` | MkDocs serve |
| `make docker-build` | Build Docker image |
| `make clean` | Clean caches |

## Update an existing project

```bash
uvx copier update --defaults
```
