"""Agent factory that wires prompt-enhancement, safety, and style tools together.

The agent runs a deterministic 3-step pipeline rather than a free-form ReAct loop —
diffusion prompt refinement doesn't need tool *selection*, it needs a reliable
chain of preprocessing steps.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.agents.monitoring.callbacks import TraceCollector
from src.agents.tools.prompt_enhancer import EnhancedPrompt, enhance_prompt
from src.agents.tools.safety_filter import is_safe
from src.utils.exceptions import PromptSafetyError
from src.utils.logger import get_logger

logger = get_logger("agent.prompt")


@dataclass
class PromptAgentResult:
    enhanced: EnhancedPrompt
    trace: dict[str, Any]


class PromptRefinementAgent:
    """Orchestrates safety -> enhancement using Gemini-backed tools."""

    def run(self, user_prompt: str, style_preference: str | None = None) -> PromptAgentResult:
        tracer = TraceCollector()

        logger.info(f"agent running safety check for prompt={user_prompt[:60]!r}")
        safe, reason = is_safe(user_prompt)
        tracer.events.append({"event": "safety_check", "safe": safe, "reason": reason})
        if not safe:
            raise PromptSafetyError(f"Prompt rejected by safety filter: {reason}")

        logger.info("agent calling prompt enhancer")
        enhanced = enhance_prompt(user_prompt, style_preference=style_preference)
        tracer.events.append(
            {
                "event": "enhanced",
                "refined_preview": enhanced.refined_prompt[:200],
                "style_tags": enhanced.style_tags,
            }
        )

        return PromptAgentResult(enhanced=enhanced, trace=tracer.snapshot())


_agent: PromptRefinementAgent | None = None


def get_prompt_agent() -> PromptRefinementAgent:
    global _agent
    if _agent is None:
        _agent = PromptRefinementAgent()
    return _agent
