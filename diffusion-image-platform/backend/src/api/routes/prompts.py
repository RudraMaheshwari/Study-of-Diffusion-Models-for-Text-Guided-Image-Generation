from __future__ import annotations

from fastapi import APIRouter, HTTPException

from src.agents.factories.prompt_agent import get_prompt_agent
from src.agents.tools.style_advisor import suggest_styles
from src.api.schemas import (
    EnhancePromptRequest,
    EnhancedPromptPayload,
    StyleSuggestRequest,
    StyleSuggestResponse,
)
from src.utils.exceptions import AppError, PromptSafetyError

router = APIRouter(prefix="/prompts", tags=["prompts"])


@router.post("/enhance", response_model=EnhancedPromptPayload)
def enhance(body: EnhancePromptRequest) -> EnhancedPromptPayload:
    try:
        result = get_prompt_agent().run(body.prompt, style_preference=body.style_preference)
    except PromptSafetyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return EnhancedPromptPayload(**result.enhanced.to_dict())


@router.post("/styles", response_model=StyleSuggestResponse)
def styles(body: StyleSuggestRequest) -> StyleSuggestResponse:
    try:
        tags = suggest_styles(body.subject)
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return StyleSuggestResponse(tags=tags)
