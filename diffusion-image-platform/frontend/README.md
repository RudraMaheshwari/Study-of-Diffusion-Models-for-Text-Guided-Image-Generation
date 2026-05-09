# Frontend — Diffusion Image Platform

Next.js 14 (App Router) UI for the diffusion backend. Talks to FastAPI via `lib/api.ts`.

---

## Setup

```bash
cd frontend
npm install
npm run dev
```

The UI is served at `http://localhost:3000`. The backend must be running at `http://localhost:8000` (or wherever `NEXT_PUBLIC_API_BASE_URL` points).

### Build / start

```bash
npm run build
npm run start
```

### Lint

```bash
npm run lint
```

---

## Environment variables

Create `frontend/.env.local` if you need to override the defaults:

| Variable                   | Default                  | Notes                                          |
| -------------------------- | ------------------------ | ---------------------------------------------- |
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000`  | Backend base URL. Read in `lib/api.ts:1`.      |

`NEXT_PUBLIC_*` variables are inlined at build time, so rebuild after changing them.

---

## How latent vs original images get rendered

The UI itself doesn't pick latent-consistency vs original diffusion — that is decided **on the backend** via the `DIFFUSION_MOCK` and `DIFFUSION_LCM_LORA` env vars (see `backend/README.md`).

| Backend setting                                    | What the gallery shows                                  |
| -------------------------------------------------- | ------------------------------------------------------- |
| `DIFFUSION_MOCK=true`                              | Procedurally-drawn mock placeholder (good for UI work)  |
| `DIFFUSION_MOCK=false`, `DIFFUSION_LCM_LORA=true`  | Real, fast latent-consistency image (~4–8 steps)        |
| `DIFFUSION_MOCK=false`, `DIFFUSION_LCM_LORA=false` | Real, original full-step diffusion image (~25–50 steps) |

The frontend reads `image_url`, `model_id`, `steps`, and `duration_ms` off the generation response (`lib/api.ts:4`) and renders whatever the backend produced — so to switch between latent and original output, restart the backend with the corresponding flags. No frontend changes needed.

### Model latency, from a UI perspective

Latency the user sees is dominated by `DIFFUSION_MODEL_ID` on the backend:

- **Lower latency** (sub-second to a few seconds): `sd-turbo`, `sdxl-turbo`, LCM checkpoints, or any base SD model with `DIFFUSION_LCM_LORA=true`.
- **Higher latency** (tens of seconds to minutes on CPU): `runwayml/stable-diffusion-v1-5`, `stable-diffusion-2-1`, `stable-diffusion-xl-base-1.0` with `DIFFUSION_LCM_LORA=false`.

The polling helper in `lib/api.ts` (`pollGeneration`) defaults to a 10-minute timeout, which comfortably covers both tiers.

---

## Project layout

```
frontend/
├── app/                # Next.js App Router pages
│   ├── page.tsx        # Generate page
│   └── history/        # Gallery / history view
├── components/         # UI components (prompt form, gallery, etc.)
├── lib/
│   └── api.ts          # Typed client for the FastAPI backend
├── public/
├── tailwind.config.ts
└── next.config.mjs
```
