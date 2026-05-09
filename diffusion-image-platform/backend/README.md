# Backend — Diffusion Image Platform

FastAPI service that orchestrates a Gemini/LangChain prompt agent and a HuggingFace `diffusers` Stable Diffusion pipeline.

API entrypoint: `app.py` · Settings: `src/config/settings.py` · Pipeline: `src/services/diffusion_service.py`

---

## Setup

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env             # then set GOOGLE_API_KEY
python app.py
```

The API is served at `http://localhost:8000` (Swagger UI at `/docs`).

### Endpoints

| Method | Path                | Purpose                                       |
| ------ | ------------------- | --------------------------------------------- |
| POST   | `/generate`         | Run a generation (optionally Gemini-refined)  |
| GET    | `/generate/{id}`    | Fetch a single generation by id               |
| GET    | `/history`          | List recent generations                       |
| POST   | `/prompts/enhance`  | Refine a prompt via the LangChain agent       |
| POST   | `/prompts/styles`   | Suggest style tags for a subject              |
| GET    | `/health`           | Health check (reports `mock_mode`, `model_id`)|

---

## Environment variables

All env access lives in `src/config/settings.py`. Copy `.env.example` to `.env` and edit.

### App / CORS

| Variable             | Default                  | Notes                                    |
| -------------------- | ------------------------ | ---------------------------------------- |
| `APP_HOST`           | `0.0.0.0`                |                                          |
| `APP_PORT`           | `8000`                   |                                          |
| `APP_DEBUG`          | `true`                   |                                          |
| `CORS_ALLOW_ORIGINS` | `http://localhost:3000`  | Comma-separated list                     |

### Gemini (LangChain)

| Variable             | Default              | Notes                                    |
| -------------------- | -------------------- | ---------------------------------------- |
| `GOOGLE_API_KEY`     | *(required)*         | Needed for `/prompts/*` and refinement   |
| `GEMINI_MODEL`       | `gemini-2.5-flash`   |                                          |
| `GEMINI_TEMPERATURE` | `0.4`                |                                          |

### Diffusion pipeline

| Variable                    | Default                                  | Notes                                                                 |
| --------------------------- | ---------------------------------------- | --------------------------------------------------------------------- |
| `DIFFUSION_MODEL_ID`        | `runwayml/stable-diffusion-v1-5`         | Any HF text-to-image checkpoint                                       |
| `DIFFUSION_DEVICE`          | `cpu`                                    | Set to `cuda` if a GPU is available                                   |
| `DIFFUSION_DTYPE`           | `float32`                                | `float16` / `bfloat16` recommended on GPU                             |
| `DIFFUSION_DEFAULT_STEPS`   | `8`                                      | LCM models work well at 4–8; full SD wants 25–50                      |
| `DIFFUSION_DEFAULT_GUIDANCE`| `1.5`                                    | LCM uses ~1.0–2.0; full SD uses ~7.0–8.0                              |
| `DIFFUSION_DEFAULT_WIDTH`   | `512`                                    |                                                                       |
| `DIFFUSION_DEFAULT_HEIGHT`  | `512`                                    |                                                                       |
| `DIFFUSION_MOCK`            | `true`                                   | **See toggle table below**                                            |
| `DIFFUSION_LCM_LORA`        | `true`                                   | **See toggle table below**                                            |
| `DIFFUSION_LCM_LORA_ID`     | `latent-consistency/lcm-lora-sdv1-5`     | Auto-skipped on already-distilled checkpoints (turbo / lcm / lightning)|
| `HF_CACHE_DIR`              | `./hf_cache`                             | Where `diffusers` caches model weights                                |

### Storage

| Variable                | Default                              |
| ----------------------- | ------------------------------------ |
| `DATABASE_URL`          | `sqlite:///./storage/diffusion.db`   |
| `IMAGE_STORAGE_DIR`     | `./storage/images`                   |
| `PUBLIC_IMAGE_BASE_URL` | `/static/images`                     |

---

## Toggle: latent-consistency vs original diffusion

Two boolean flags decide what kind of image comes out of `/generate`:

| Flag                 | `true`                                                       | `false`                                                |
| -------------------- | ------------------------------------------------------------ | ------------------------------------------------------ |
| `DIFFUSION_MOCK`     | Returns a **mock placeholder** (procedurally drawn, no model)| Runs the **real** diffusion pipeline                   |
| `DIFFUSION_LCM_LORA` | Applies **LCM-LoRA** → fast, latent-consistency output       | Uses the **original** full-step diffusion (best fidelity) |

So:

- **Quick mock for UI work** → `DIFFUSION_MOCK=true` (no GPU, no download, instant)
- **Real fast image (latent-consistency, ~4–8 steps)** → `DIFFUSION_MOCK=false`, `DIFFUSION_LCM_LORA=true`
- **Real original image (full diffusion, ~25–50 steps)** → `DIFFUSION_MOCK=false`, `DIFFUSION_LCM_LORA=false`

When `DIFFUSION_LCM_LORA=true`, the service swaps the scheduler for `LCMScheduler` and fuses the LCM-LoRA weights at load time (`src/services/diffusion_service.py:85`). Already-distilled checkpoints (anything matching `turbo` / `lcm` / `lightning`) skip the LoRA automatically.

---

## Model latency

Lower latency comes from distilled / few-step models; higher latency comes from full-step base models. Set `DIFFUSION_MODEL_ID` accordingly.

| Tier              | `DIFFUSION_MODEL_ID`                          | Steps | Notes                                                  |
| ----------------- | --------------------------------------------- | ----- | ------------------------------------------------------ |
| **Lower latency** | `stabilityai/sd-turbo`                        | 1–4   | Single-step capable; set `GUIDANCE` ≤ 1.0              |
|                   | `stabilityai/sdxl-turbo`                      | 1–4   | SDXL-quality at turbo speed; needs more VRAM           |
|                   | `latent-consistency/lcm-lora-sdv1-5` (LoRA)   | 4–8   | Default — LCM-LoRA on top of SD 1.5                    |
|                   | `SimianLuo/LCM_Dreamshaper_v7`                | 4–8   | Native LCM checkpoint                                  |
| **Higher latency**| `runwayml/stable-diffusion-v1-5`              | 25–50 | Default base model with `DIFFUSION_LCM_LORA=false`     |
|                   | `stabilityai/stable-diffusion-2-1`            | 25–50 |                                                        |
|                   | `stabilityai/stable-diffusion-xl-base-1.0`    | 30–50 | Highest quality, highest VRAM/time cost                |

Rule of thumb: **turbo / lcm / lightning checkpoints → low latency**; **base SD / SDXL with full steps → high latency**. On CPU, expect minutes per image for the high-latency tier; on a single modern GPU, low-latency models run in well under a second.

---

## Notes

- First non-mock run downloads weights into `HF_CACHE_DIR`. This can be several GB.
- The pipeline is loaded lazily on first request and cached in memory; inference is serialized via an internal lock (CPU thrashes badly otherwise).
- If `DIFFUSION_DEVICE=cpu` is set without `DIFFUSION_MOCK=true`, generation will work but will be slow — fine for smoke-testing the path.

## Tests

```bash
pytest
```
