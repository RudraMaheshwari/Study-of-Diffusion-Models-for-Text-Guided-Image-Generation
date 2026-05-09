"""Suggests visual style descriptors for a subject — used by the UI's
'inspire me' button."""
from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser

from src.agents.prompts.templates import STYLE_ADVISOR_PROMPT
from src.services.gemini_service import get_gemini_llm
from src.utils.logger import get_logger

logger = get_logger("tool.style")


def suggest_styles(subject: str) -> list[str]:
    subject = (subject or "").strip()
    if not subject:
        return []
    chain = STYLE_ADVISOR_PROMPT | get_gemini_llm() | StrOutputParser()
    raw = chain.invoke({"subject": subject})
    tags = [t.strip() for t in raw.split(",") if t.strip()]
    return tags[:8]
