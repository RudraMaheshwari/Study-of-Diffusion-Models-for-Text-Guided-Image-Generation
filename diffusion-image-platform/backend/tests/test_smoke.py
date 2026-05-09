"""Smoke tests that don't require Gemini or a GPU."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("DIFFUSION_MOCK", "true")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("GOOGLE_API_KEY", "test-key")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app import app  # noqa: E402


client = TestClient(app)


def test_health_ok():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["mock_mode"] is True


def test_generate_mock_flow():
    payload = {"prompt": "a serene mountain lake at sunrise", "refine_prompt": False}
    r = client.post("/generate", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "completed"
    assert body["image_url"].endswith(".png") or body["image_url"].endswith(".PNG")


def test_history_lists_recent():
    client.post("/generate", json={"prompt": "golden retriever puppy", "refine_prompt": False})
    r = client.get("/history?limit=5")
    assert r.status_code == 200
    assert len(r.json()["items"]) >= 1
