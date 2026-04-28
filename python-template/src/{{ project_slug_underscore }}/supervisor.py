"""Supervisor — chooses the slot to route to. Two strategies, in order:

1. First matching regex against the input wins (deterministic, free).
2. If no regex matches, ask the configured LLM (anthropic / openai) to pick.

Only loaded when `flow.yaml` declares a `supervisor` block.
"""

import re

from {{ project_slug_underscore }}.flow import SupervisorRoute
from {{ project_slug_underscore }}.settings import get_settings


def classify(input_text: str, routes: list[SupervisorRoute]) -> str:
    for r in routes:
        if re.search(r.pattern, input_text, re.IGNORECASE):
            return r.target
    # Fall through to the LLM picker.
    return _llm_pick(input_text, routes)


def _llm_pick(input_text: str, routes: list[SupervisorRoute]) -> str:
    s = get_settings()
    options = "\n".join(f"- {r.target}: matches {r.pattern!r}" for r in routes)
    prompt = (
        "Given the user input, pick exactly one option name from the list and reply with only that name.\n\n"
        f"Options:\n{options}\n\nInput: {input_text}\n\nAnswer with one option name only:"
    )
    if s.llm_provider == "anthropic":
        from anthropic import Anthropic

        if not s.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY required for supervisor LLM fallback")
        client = Anthropic(api_key=s.anthropic_api_key)
        msg = client.messages.create(
            model=s.model_id,
            max_tokens=64,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(b.text for b in msg.content if b.type == "text").strip()
    else:
        from openai import OpenAI

        if not s.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY required for supervisor LLM fallback")
        client = OpenAI(api_key=s.openai_api_key)
        resp = client.chat.completions.create(
            model=s.openai_model_id,
            max_tokens=64,
            messages=[{"role": "user", "content": prompt}],
        )
        text = (resp.choices[0].message.content or "").strip()

    valid = {r.target for r in routes}
    for line in text.splitlines():
        for token in line.replace(",", " ").split():
            if token in valid:
                return token
    # Last resort: last route.
    return routes[-1].target
