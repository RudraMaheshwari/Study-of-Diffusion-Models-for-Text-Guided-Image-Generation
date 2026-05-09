"""LangChain callback handler that captures LLM traces for persistence."""
from __future__ import annotations

import time
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler

from src.utils.logger import get_logger

logger = get_logger("agent.trace")


class TraceCollector(BaseCallbackHandler):
    """Collects a lightweight trace (LLM calls + durations) for storage alongside
    each generation record."""

    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []
        self._stack: list[float] = []

    def on_llm_start(self, serialized: dict, prompts: list[str], **kwargs) -> None:
        self._stack.append(time.perf_counter())
        self.events.append(
            {
                "event": "llm_start",
                "model": (serialized or {}).get("name", "unknown"),
                "prompt_preview": (prompts[0][:200] if prompts else ""),
            }
        )

    def on_llm_end(self, response, **kwargs) -> None:
        started = self._stack.pop() if self._stack else time.perf_counter()
        duration_ms = int((time.perf_counter() - started) * 1000)
        try:
            text = response.generations[0][0].text
        except Exception:
            text = ""
        self.events.append(
            {
                "event": "llm_end",
                "duration_ms": duration_ms,
                "output_preview": text[:200],
            }
        )

    def on_llm_error(self, error: BaseException, **kwargs) -> None:
        self.events.append({"event": "llm_error", "error": str(error)})

    def snapshot(self) -> dict[str, Any]:
        return {"events": list(self.events)}
