from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter

from app.core.config import settings
from app.services.audio_path_service import allowed_audio_roots, path_to_dict

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def storage_status() -> dict[str, dict[str, Any]]:
    paths = {
        "storage_dir": settings.STORAGE_DIR,
        "db_dir": settings.DB_DIR,
        "audio_dir": settings.AUDIO_DIR,
        "imports_dir": settings.IMPORTS_DIR,
        "logs_dir": settings.LOGS_DIR,
        "audio_lab_dir": settings.STORAGE_DIR / "audio_lab",
        "audio_lab_curated_datasets_dir": settings.STORAGE_DIR / "audio_lab" / "curated_datasets",
    }
    return {key: path_to_dict(Path(value)) for key, value in paths.items()}


async def check_ml_status() -> dict[str, Any]:
    ml_api_base_url = (settings.ML_API_BASE_URL or "").rstrip("/")
    if not ml_api_base_url:
        return {
            "status": "down",
            "error": "ML_API_BASE_URL no esta configurado.",
        }

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(2.0, connect=0.5)) as client:
            response = await client.get(f"{ml_api_base_url}/health")
        if response.status_code >= 400:
            return {
                "status": "down",
                "status_code": response.status_code,
                "error": response.text[:300],
            }
        try:
            detail = response.json()
        except ValueError:
            detail = {"raw": response.text[:300]}
        return {
            "status": "up",
            "status_code": response.status_code,
            "detail": detail,
        }
    except httpx.RequestError as exc:
        return {
            "status": "down",
            "error": str(exc),
        }


@router.get("/health/full")
async def full_health() -> dict[str, Any]:
    ml = await check_ml_status()
    return {
        "backend_status": "up",
        "ml_status": ml["status"],
        "ml_detail": ml,
        "ml_api_base_url": settings.ML_API_BASE_URL or "",
        "allowed_audio_roots": [path_to_dict(path) for path in allowed_audio_roots()],
        "storage_status": storage_status(),
        "version": {
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        },
    }
