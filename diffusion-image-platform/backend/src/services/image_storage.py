"""Persist generated images to local disk and mint URLs the frontend can fetch."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from src.config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("image_storage")


class ImageStorageService:
    def __init__(self) -> None:
        self.base_path: Path = settings.image_storage_path
        self.base_url: str = settings.public_image_base_url.rstrip("/")

    def save(self, image: Image.Image, record_id: str, fmt: str = "PNG") -> tuple[str, str]:
        ext = fmt.lower()
        filename = f"{record_id}.{ext}"
        path = self.base_path / filename
        image.save(path, format=fmt)
        url = f"{self.base_url}/{filename}"
        logger.info(f"saved image record_id={record_id} path={path}")
        return str(path), url


_storage: ImageStorageService | None = None


def get_image_storage() -> ImageStorageService:
    global _storage
    if _storage is None:
        _storage = ImageStorageService()
    return _storage
