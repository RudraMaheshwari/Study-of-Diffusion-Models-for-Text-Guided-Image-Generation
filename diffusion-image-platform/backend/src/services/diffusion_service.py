"""Stable Diffusion pipeline wrapper.

Loads a HuggingFace `diffusers` pipeline on first use and caches it.
In mock mode (DIFFUSION_MOCK=true) returns a deterministic placeholder image —
useful for developing the API/UI without a GPU.
"""
from __future__ import annotations

import hashlib
import io
import random
import threading
import time
from dataclasses import dataclass
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from src.config.settings import settings
from src.utils.exceptions import GenerationError, ModelLoadError
from src.utils.logger import get_logger

logger = get_logger("diffusion")


@dataclass
class GenerationRequest:
    prompt: str
    negative_prompt: str | None = None
    steps: int | None = None
    guidance_scale: float | None = None
    width: int | None = None
    height: int | None = None
    seed: int | None = None


@dataclass
class GenerationResult:
    image: Image.Image
    seed: int
    duration_ms: int


class DiffusionService:
    """Lazily constructs and serves a Stable Diffusion pipeline."""

    def __init__(self) -> None:
        self._pipeline: Any | None = None
        self._lock = threading.Lock()
        # Serializes inference: the pipeline isn't thread-safe and on CPU
        # parallel calls would just thrash the cores against each other.
        self._gen_lock = threading.Lock()

    # ---------- pipeline management ----------

    def _load_pipeline(self) -> Any:
        import torch
        from diffusers import AutoPipelineForText2Image, LCMScheduler

        dtype_map = {
            "float16": torch.float16,
            "float32": torch.float32,
            "bfloat16": torch.bfloat16,
        }
        dtype = dtype_map.get(settings.diffusion_dtype.lower(), torch.float32)

        logger.info(
            f"loading diffusion pipeline model={settings.diffusion_model_id} "
            f"device={settings.diffusion_device} dtype={settings.diffusion_dtype}"
        )
        try:
            pipeline = AutoPipelineForText2Image.from_pretrained(
                settings.diffusion_model_id,
                torch_dtype=dtype,
                cache_dir=settings.hf_cache_dir,
                safety_checker=None,
            )
        except Exception as exc:  # pragma: no cover - env dependent
            raise ModelLoadError(f"failed to load diffusion pipeline: {exc}") from exc

        # LCM-LoRA gives base SD models 30-step quality at 4-8 steps. Skip for
        # already-distilled checkpoints (sd-turbo, sdxl-turbo, lcm-*).
        model_lc = settings.diffusion_model_id.lower()
        already_fast = any(tag in model_lc for tag in ("turbo", "lcm", "lightning"))
        if settings.diffusion_lcm_lora and not already_fast:
            try:
                logger.info(f"applying LCM-LoRA: {settings.diffusion_lcm_lora_id}")
                pipeline.scheduler = LCMScheduler.from_config(pipeline.scheduler.config)
                pipeline.load_lora_weights(
                    settings.diffusion_lcm_lora_id,
                    cache_dir=settings.hf_cache_dir,
                )
                pipeline.fuse_lora()
            except Exception as exc:  # pragma: no cover - env dependent
                raise ModelLoadError(f"failed to apply LCM-LoRA: {exc}") from exc

        if settings.diffusion_device != "cpu":
            try:
                pipeline = pipeline.to(settings.diffusion_device)
            except Exception as exc:  # pragma: no cover
                raise ModelLoadError(f"failed to move pipeline to device: {exc}") from exc
        return pipeline

    def _get_pipeline(self) -> Any:
        if self._pipeline is None:
            with self._lock:
                if self._pipeline is None:
                    self._pipeline = self._load_pipeline()
        return self._pipeline

    def warmup(self) -> None:
        if settings.diffusion_mock:
            logger.info("diffusion in mock mode; skipping warmup")
            return
        self._get_pipeline()

    # ---------- generation ----------

    def generate(self, request: GenerationRequest) -> GenerationResult:
        started = time.perf_counter()
        steps = request.steps or settings.diffusion_default_steps
        guidance = request.guidance_scale or settings.diffusion_default_guidance
        width = request.width or settings.diffusion_default_width
        height = request.height or settings.diffusion_default_height
        seed = request.seed if request.seed is not None else random.randint(0, 2**31 - 1)

        if settings.diffusion_mock:
            image = self._mock_image(request.prompt, seed, width, height)
        else:
            image = self._real_generate(request, steps, guidance, width, height, seed)

        duration_ms = int((time.perf_counter() - started) * 1000)
        logger.info(f"generation done seed={seed} steps={steps} duration_ms={duration_ms}")
        return GenerationResult(image=image, seed=seed, duration_ms=duration_ms)

    def _real_generate(
        self,
        request: GenerationRequest,
        steps: int,
        guidance: float,
        width: int,
        height: int,
        seed: int,
    ) -> Image.Image:
        import torch

        pipeline = self._get_pipeline()
        generator = torch.Generator(device=settings.diffusion_device).manual_seed(seed)
        # sd-turbo (and other distilled models) run with guidance_scale<=1, in which
        # case the negative prompt has no effect and diffusers warns about it.
        kwargs: dict[str, Any] = {
            "prompt": request.prompt,
            "num_inference_steps": steps,
            "guidance_scale": guidance,
            "width": width,
            "height": height,
            "generator": generator,
        }
        if guidance > 1.0 and request.negative_prompt:
            kwargs["negative_prompt"] = request.negative_prompt

        with self._gen_lock:
            try:
                output = pipeline(**kwargs)
            except Exception as exc:
                raise GenerationError(f"diffusion pipeline failed: {exc}") from exc
        return output.images[0]

    # ---------- mock ----------

    @staticmethod
    def _mock_image(prompt: str, seed: int, width: int, height: int) -> Image.Image:
        """Procedurally render a deterministic placeholder so the UI has something to display."""
        digest = hashlib.md5(f"{prompt}:{seed}".encode()).digest()
        r, g, b = digest[0], digest[1], digest[2]
        r2, g2, b2 = digest[3], digest[4], digest[5]

        img = Image.new("RGB", (width, height), (r, g, b))
        draw = ImageDraw.Draw(img)
        # radial-ish gradient using concentric rectangles
        cx, cy = width // 2, height // 2
        max_r = max(width, height) // 2
        for i, radius in enumerate(range(max_r, 0, -20)):
            t = i / max(1, max_r // 20)
            color = (
                int(r + (r2 - r) * t) & 0xFF,
                int(g + (g2 - g) * t) & 0xFF,
                int(b + (b2 - b) * t) & 0xFF,
            )
            draw.rectangle(
                (cx - radius, cy - radius, cx + radius, cy + radius),
                outline=color,
                width=6,
            )
        try:
            font = ImageFont.load_default()
            label = f"MOCK · seed={seed}"
            draw.text((16, height - 28), label, fill=(255, 255, 255), font=font)
            snippet = (prompt[:60] + "…") if len(prompt) > 60 else prompt
            draw.text((16, 16), snippet, fill=(255, 255, 255), font=font)
        except Exception:  # pragma: no cover
            pass
        return img


_service: DiffusionService | None = None


def get_diffusion_service() -> DiffusionService:
    global _service
    if _service is None:
        _service = DiffusionService()
    return _service


def image_to_bytes(image: Image.Image, fmt: str = "PNG") -> bytes:
    buf = io.BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()
