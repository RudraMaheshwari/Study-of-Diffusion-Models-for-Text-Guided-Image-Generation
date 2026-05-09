from __future__ import annotations

from fastapi import APIRouter

from src.api.schemas import HealthResponse
from src.config.settings import settings

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        mock_mode=settings.diffusion_mock,
        gemini_configured=bool(settings.google_api_key),
        model_id=settings.diffusion_model_id,
    )
