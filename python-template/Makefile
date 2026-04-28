.PHONY: install run validate list-slots test lint typecheck format docs docker-build docker-run clean

install:
	uv sync --all-groups
	uv run pre-commit install

run:
	uv run {{ project_slug_underscore }} run "$(input)"

validate:
	uv run {{ project_slug_underscore }} validate

list-slots:
	uv run {{ project_slug_underscore }} list-slots

test:
	uv run pytest

lint:
	uv run ruff check .

typecheck:
	uv run ty check src

format:
	uv run ruff format .

docs:
	uv run mkdocs serve

docker-build:
	docker build -f docker/Dockerfile -t {{ project_slug }}:latest .

docker-run:
	docker run --rm -e ANTHROPIC_API_KEY=$(ANTHROPIC_API_KEY) {{ project_slug }}:latest run "$(input)"

clean:
	rm -rf .venv .pytest_cache .ruff_cache htmlcov dist build
