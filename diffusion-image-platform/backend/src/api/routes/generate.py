"""/generate and /history endpoints — the core user-facing surface.

POST /generate enqueues a job and returns immediately with a `pending` record.
The diffusion call runs in a FastAPI BackgroundTask. The frontend polls
GET /generate/{id} until status flips to `completed` or `failed`.
"""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.agents.factories.prompt_agent import get_prompt_agent
from src.api.schemas import GenerateRequest, GenerationResponse, HistoryResponse
from src.config.settings import settings
from src.database.models import GenerationRecord
from src.database.repositories import GenerationRepository
from src.database.session import get_db, session_scope
from src.services.diffusion_service import GenerationRequest as DiffusionRequest
from src.services.diffusion_service import get_diffusion_service
from src.services.image_storage import get_image_storage
from src.utils.exceptions import AppError, PromptSafetyError
from src.utils.logger import get_logger

router = APIRouter(tags=["generate"])
logger = get_logger("api.generate")


def _to_response(record: GenerationRecord, style_tags: list[str] | None = None) -> GenerationResponse:
    tags: list[str] = style_tags or []
    if not tags and record.agent_trace:
        for event in record.agent_trace.get("events", []):
            if event.get("event") == "enhanced":
                tags = event.get("style_tags") or []
                break
    return GenerationResponse(
        id=record.id,
        status=record.status,
        image_url=record.image_url,
        original_prompt=record.original_prompt,
        refined_prompt=record.refined_prompt,
        negative_prompt=record.negative_prompt,
        style_tags=tags,
        model_id=record.model_id,
        steps=record.steps,
        guidance_scale=record.guidance_scale,
        width=record.width,
        height=record.height,
        seed=record.seed,
        duration_ms=record.duration_ms,
        created_at=record.created_at,
        completed_at=record.completed_at,
    )


@router.post("/generate", response_model=GenerationResponse, status_code=202)
def generate(
    body: GenerateRequest,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
) -> GenerationResponse:
    repo = GenerationRepository(db)

    # 1. Prompt refinement (safety + Gemini enhancement) — runs synchronously
    #    because it's fast (~1s) and we want the refined prompt visible immediately.
    refined_prompt = body.prompt
    negative_prompt = body.negative_prompt
    style_tags: list[str] = []
    agent_trace: dict | None = None

    if body.refine_prompt:
        try:
            agent_result = get_prompt_agent().run(body.prompt, style_preference=body.style_preference)
        except PromptSafetyError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        except AppError as exc:
            logger.warning(f"prompt refinement skipped: {exc.message}")
        else:
            refined_prompt = agent_result.enhanced.refined_prompt
            negative_prompt = body.negative_prompt or agent_result.enhanced.negative_prompt
            style_tags = agent_result.enhanced.style_tags
            agent_trace = agent_result.trace

    # 2. Persist a pending record so the client immediately gets an id to poll.
    record = repo.create(
        original_prompt=body.prompt,
        refined_prompt=refined_prompt,
        negative_prompt=negative_prompt,
        model_id=settings.diffusion_model_id,
        steps=body.steps or settings.diffusion_default_steps,
        guidance_scale=body.guidance_scale if body.guidance_scale is not None else settings.diffusion_default_guidance,
        width=body.width or settings.diffusion_default_width,
        height=body.height or settings.diffusion_default_height,
        seed=body.seed,
        status="pending",
        agent_trace=agent_trace,
    )

    # 3. Schedule the heavy diffusion call to run after the response is sent.
    background.add_task(_run_diffusion_job, record.id, refined_prompt, negative_prompt)

    return _to_response(record, style_tags=style_tags)


@router.get("/generate/{record_id}", response_model=GenerationResponse)
def get_generation(record_id: str, db: Session = Depends(get_db)) -> GenerationResponse:
    record = GenerationRepository(db).get(record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="not found")
    return _to_response(record)


@router.get("/history", response_model=HistoryResponse)
def list_history(
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=200),
) -> HistoryResponse:
    records = GenerationRepository(db).list_recent(limit=limit)
    return HistoryResponse(items=[_to_response(r) for r in records])


# ---------- background worker ----------


def _run_diffusion_job(record_id: str, prompt: str, negative_prompt: str | None) -> None:
    """Runs in FastAPI's threadpool after the POST response has been sent.

    Loads its own DB session (the request-scoped one is already closed by now).
    """
    with session_scope() as db:
        repo = GenerationRepository(db)
        record = repo.get(record_id)
        if record is None:
            logger.error(f"job {record_id} vanished before worker picked it up")
            return

        record.status = "running"
        db.commit()
        db.refresh(record)

        try:
            result = get_diffusion_service().generate(
                DiffusionRequest(
                    prompt=prompt,
                    negative_prompt=negative_prompt,
                    steps=record.steps,
                    guidance_scale=record.guidance_scale,
                    width=record.width,
                    height=record.height,
                    seed=record.seed,
                )
            )
        except AppError as exc:
            logger.warning(f"job {record_id} failed: {exc.message}")
            repo.mark_failed(record, error=exc.message)
            return
        except Exception as exc:
            logger.exception(f"job {record_id} crashed")
            repo.mark_failed(record, error=str(exc))
            return

        image_path, image_url = get_image_storage().save(result.image, record.id)
        record.seed = result.seed
        repo.mark_completed(
            record,
            image_path=image_path,
            image_url=image_url,
            duration_ms=result.duration_ms,
        )
