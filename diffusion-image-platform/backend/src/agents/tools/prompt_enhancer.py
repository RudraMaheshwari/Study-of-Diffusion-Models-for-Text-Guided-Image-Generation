"""Prompt enhancer tool. Given a raw user prompt, returns a refined prompt +
negative prompt + style tags using Gemini through LangChain."""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any

from langchain_core.output_parsers import StrOutputParser

from src.agents.prompts.templates import REFINE_PROMPT
from src.services.gemini_service import get_gemini_llm
from src.utils.exceptions import PromptSafetyError
from src.utils.logger import get_logger

logger = get_logger("tool.enhancer")


@dataclass
class EnhancedPrompt:
    refined_prompt: str
    negative_prompt: str
    style_tags: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _extract_json(text: str) -> dict[str, Any]:
    """Gemini sometimes wraps JSON in ```json fences or prose — pull out the first object."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fenced:
        return json.loads(fenced.group(1))
    brace = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if brace:
        return json.loads(brace.group(0))
    raise ValueError(f"no JSON object found in model output: {text!r}")


def enhance_prompt(user_prompt: str, style_preference: str | None = None) -> EnhancedPrompt:
    user_prompt = (user_prompt or "").strip()
    if not user_prompt:
        raise ValueError("prompt is empty")

    chain = REFINE_PROMPT | get_gemini_llm() | StrOutputParser()
    raw = chain.invoke(
        {
            "user_prompt": user_prompt,
            "style_preference": style_preference or "none",
        }
    )
    logger.debug(f"gemini raw output: {raw[:200]}")

    try:
        parsed = _extract_json(raw)
    except Exception as exc:
        logger.warning(f"failed to parse gemini JSON: {exc}; falling back to raw prompt")
        return EnhancedPrompt(
            refined_prompt=user_prompt,
            negative_prompt="blurry, lowres, artifacts, watermark, text",
            style_tags=[],
        )

    if parsed.get("unsafe"):
        raise PromptSafetyError(parsed.get("reason", "Prompt was flagged as unsafe."))

    return EnhancedPrompt(
        refined_prompt=str(parsed.get("refined_prompt") or user_prompt),
        negative_prompt=str(
            parsed.get("negative_prompt") or "blurry, lowres, artifacts, watermark, text"
        ),
        style_tags=[str(t) for t in (parsed.get("style_tags") or [])],
    )
