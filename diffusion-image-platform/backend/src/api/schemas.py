"""Pydantic request/response schemas for the public API."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class EnhancePromptRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    style_preference: str | None = None


class EnhancedPromptPayload(BaseModel):
    refined_prompt: str
    negative_prompt: str
    style_tags: list[str]


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    negative_prompt: str | None = Field(default=None, max_length=1000)
    style_preference: str | None = None
    steps: int | None = Field(default=None, ge=1, le=150)
    guidance_scale: float | None = Field(default=None, ge=0.0, le=30.0)
    width: int | None = Field(default=None, ge=64, le=1024)
    height: int | None = Field(default=None, ge=64, le=1024)
    seed: int | None = Field(default=None, ge=0)
    refine_prompt: bool = True


class GenerationResponse(BaseModel):
    id: str
    status: str
    image_url: str | None
    original_prompt: str
    refined_prompt: str | None
    negative_prompt: str | None
    style_tags: list[str] = []
    model_id: str
    steps: int
    guidance_scale: float
    width: int
    height: int
    seed: int | None
    duration_ms: int | None
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class HistoryResponse(BaseModel):
    items: list[GenerationResponse]


class StyleSuggestRequest(BaseModel):
    subject: str = Field(..., min_length=1, max_length=300)


class StyleSuggestResponse(BaseModel):
    tags: list[str]


class HealthResponse(BaseModel):
    status: str
    mock_mode: bool
    gemini_configured: bool
    model_id: str
