# Diffusion Image Platform

End-to-end text-guided image generation platform built on latent diffusion models, Google Gemini (via LangChain) for prompt orchestration, FastAPI backend, and a Next.js frontend.

Inspired by: *Study of Diffusion Models for Text-Guided Image Generation* (Dr. Ajay Kumar Sharma, Himangi Ahuja, GITS Udaipur).

## Architecture

```
+------------------+       +-----------------------+       +--------------------+
|  Next.js (UI)    | <---> |  FastAPI (backend)    | <---> |  Diffusion Pipeline|
|  - Prompt input  |  REST |  - /generate          |       |  (Stable Diffusion)|
|  - Gallery       |       |  - /history           |       +---------+----------+
|  - Parameters    |       |  - /prompts/enhance   |                 |
+------------------+       |  - Gemini/LangChain   |                 v
                           |    agent for prompt   |       +--------------------+
                           |    refinement & safety|       |  Storage + SQLite  |
                           +-----------------------+       +--------------------+
```

## Tech Stack

- **Backend:** FastAPI, LangChain, `langchain-google-genai` (Gemini), HuggingFace `diffusers`, PyTorch, SQLAlchemy
- **Frontend:** Next.js 14 (App Router), TypeScript, Tailwind CSS
- **LLM orchestration:** LangChain agents with tools for prompt enhancement and safety filtering
- **Image generation:** Stable Diffusion (latent diffusion) via `diffusers`
- **Storage:** SQLite (dev) / Postgres (prod), local filesystem / S3 (configurable)

## Project layout

```
diffusion-image-platform/
├── backend/
│   ├── src/
│   │   ├── agents/
│   │   │   ├── factories/      # LangChain agent builders
│   │   │   ├── monitoring/     # callback handlers for tracing
│   │   │   ├── prompts/        # PromptTemplates
│   │   │   └── tools/          # enhancer, safety filter, style advisor
│   │   ├── api/routes/         # FastAPI routers
│   │   ├── config/settings.py  # pydantic-settings env loader
│   │   ├── database/           # SQLAlchemy models + repositories
│   │   ├── services/           # gemini, diffusion, storage services
│   │   └── utils/              # logger, exceptions
│   ├── app.py                  # FastAPI entrypoint
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/                   # Next.js 14 app
├── docker-compose.yml
├── azure-pipeline.yml
└── README.md
```

## Local development

1. **Backend**

   ```bash
   cd backend
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env      # then set GOOGLE_API_KEY
   python app.py
   ```

   The API is served at `http://localhost:8000` (docs at `/docs`).

2. **Frontend**

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   The UI is served at `http://localhost:3000`.

3. **Docker (both services)**

   ```bash
   docker-compose up --build
   ```

## Environment variables

See `backend/.env.example`. Required: `GOOGLE_API_KEY` (for Gemini). Other vars have sensible defaults for local dev.

## Notes on the diffusion backend

- Default model: `runwayml/stable-diffusion-v1-5`. Override via `DIFFUSION_MODEL_ID`.
- On first run the pipeline is lazily downloaded and cached under `HF_CACHE_DIR`.
- If `DIFFUSION_DEVICE=cpu` or no CUDA is present, generation will fall back to CPU (slow). For real use set `DIFFUSION_DEVICE=cuda`.
- Set `DIFFUSION_MOCK=true` to short-circuit the pipeline and return a placeholder image — useful for UI/API development without a GPU.
