import json
import os
from typing import Callable, TypeVar

from openai import APIConnectionError, InternalServerError, OpenAI, RateLimitError
from pydantic import BaseModel, ValidationError
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from . import config  # noqa: F401  (loads .env)
from .schemas import RunMetrics

T = TypeVar("T", bound=BaseModel)
RETRYABLE = (APIConnectionError, InternalServerError, RateLimitError, ValidationError, json.JSONDecodeError)


def providers() -> list[dict]:
    gemini = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    found = []
    if gemini:
        found.append(dict(name="gemini", key=gemini, model=os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
                          url="https://generativelanguage.googleapis.com/v1beta/openai/", budget=45_000))
    if os.getenv("OPENAI_API_KEY"):
        found.append(dict(name="openai", key=os.environ["OPENAI_API_KEY"], url=None, budget=45_000,
                          model=os.getenv("OPENAI_MODEL", "gpt-4o-mini")))
    found.append(dict(name="ollama", key="ollama", model=os.getenv("OLLAMA_MODEL", "llama3.2"),
                      url="http://localhost:11434/v1", budget=16_000))
    choice = os.getenv("LLM_PROVIDER", "auto")
    return found if choice == "auto" else [p for p in found if p["name"] == choice]


class Router:
    def __init__(self):
        self.metrics = RunMetrics()

    def ask(self, system: str, user: Callable[[int], str], schema: type[T]) -> T:
        """user(budget) builds the prompt, so each provider gets evidence that fits it."""
        errors = []
        spec = json.dumps(schema.model_json_schema())
        for p in providers():
            client = OpenAI(api_key=p["key"], base_url=p["url"], timeout=90, max_retries=0)
            try:
                for attempt in Retrying(stop=stop_after_attempt(3), wait=wait_exponential(max=10),
                                        retry=retry_if_exception_type(RETRYABLE), reraise=True):
                    with attempt:
                        r = client.chat.completions.create(
                            model=p["model"],
                            response_format={"type": "json_object"},
                            messages=[
                                {"role": "system", "content": f"{system}\nReply with JSON matching this schema: {spec}"},
                                {"role": "user", "content": user(p["budget"])},
                            ],
                        )
                        self.metrics.calls += 1
                        if r.usage:
                            self.metrics.input_tokens += r.usage.prompt_tokens
                            self.metrics.output_tokens += r.usage.completion_tokens
                        result = schema.model_validate_json(r.choices[0].message.content or "")
                        self.metrics.provider, self.metrics.model = p["name"], p["model"]
                        return result
            except Exception as e:
                errors.append(f"{p['name']}: {type(e).__name__}")
        raise RuntimeError("All LLM providers failed: " + "; ".join(errors))
