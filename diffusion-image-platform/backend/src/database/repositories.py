"""Thin repository layer over SQLAlchemy models."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from src.database.models import GenerationRecord, PromptRefinementLog
from src.utils.ids import new_id


class GenerationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **fields) -> GenerationRecord:
        record = GenerationRecord(id=new_id("gen"), **fields)
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def get(self, record_id: str) -> GenerationRecord | None:
        return self.db.get(GenerationRecord, record_id)

    def list_recent(self, *, limit: int = 50) -> Iterable[GenerationRecord]:
        stmt = select(GenerationRecord).order_by(desc(GenerationRecord.created_at)).limit(limit)
        return list(self.db.execute(stmt).scalars())

    def mark_completed(
        self,
        record: GenerationRecord,
        *,
        image_path: str,
        image_url: str,
        duration_ms: int,
    ) -> GenerationRecord:
        record.status = "completed"
        record.image_path = image_path
        record.image_url = image_url
        record.duration_ms = duration_ms
        record.completed_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(record)
        return record

    def mark_failed(self, record: GenerationRecord, *, error: str) -> GenerationRecord:
        record.status = "failed"
        record.error = error
        record.completed_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(record)
        return record


class PromptRefinementRepository:
    def __init__(self, db: Session):
        self.db = db

    def log(self, original: str, refined: str, style_hints: dict | None = None) -> PromptRefinementLog:
        row = PromptRefinementLog(
            id=new_id("pr"),
            original=original,
            refined=refined,
            style_hints=style_hints,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row
