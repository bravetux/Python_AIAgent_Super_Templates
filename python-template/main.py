"""Convenience launcher. Equivalent to `python -m {{ project_slug_underscore }}.cli`."""

from {{ project_slug_underscore }}.cli import app

if __name__ == "__main__":
    app()
