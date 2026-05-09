"""Application settings loaded from environment variables.

All env access lives here; every other module imports `settings` rather than
reading `os.environ` directly.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ----- App -----
    app_name: str = "Diffusion Image Platform"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_debug: bool = True
    cors_allow_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    # ----- Google Gemini -----
    google_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    gemini_temperature: float = 0.4

    # ----- Diffusion -----
    diffusion_model_id: str = "runwayml/stable-diffusion-v1-5"
    diffusion_device: str = "cpu"
    diffusion_dtype: str = "float32"
    diffusion_default_steps: int = 8
    diffusion_default_guidance: float = 1.5
    diffusion_default_width: int = 512
    diffusion_default_height: int = 512
    diffusion_mock: bool = True
    diffusion_lcm_lora: bool = True  # apply LCM-LoRA to base SD models for 4-8 step inference
    diffusion_lcm_lora_id: str = "latent-consistency/lcm-lora-sdv1-5"
    hf_cache_dir: str = "./hf_cache"

    # ----- Storage -----
    database_url: str = "sqlite:///./storage/diffusion.db"
    image_storage_dir: str = "./storage/images"
    public_image_base_url: str = "/static/images"

    @field_validator("cors_allow_origins", mode="before")
    @classmethod
    def _split_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @property
    def image_storage_path(self) -> Path:
        path = Path(self.image_storage_dir).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
