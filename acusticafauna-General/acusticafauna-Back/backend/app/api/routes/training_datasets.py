from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.core.config import settings
from app.services.training_dataset_service import (
    archive_dataset_version,
    assign_splits,
    build_dataset_version,
    create_dataset_version,
    export_dataset_manifest,
    get_dataset_audit,
    get_dataset_items,
    get_dataset_presets,
    get_dataset_stats,
    get_dataset_version,
    list_dataset_versions,
    lock_dataset_version,
)


router = APIRouter(prefix="/training-datasets", tags=["training-datasets"])


class DatasetVersionPayload(BaseModel):
    version_name: str
    description: str | None = None
    created_by: str | None = None
    notes: str | None = None
    include_imported_candidates: bool | None = None
    include_gold: bool | None = None
    include_corrected: bool | None = None
    include_background: bool | None = None
    include_target_negatives: bool | None = None
    exclude_needs_review: bool | None = None
    exclude_uncertain: bool | None = None
    exclude_rejected: bool | None = None
    min_duration_seconds: float | None = None
    max_duration_seconds: float | None = None
    min_examples_per_label: int | None = None
    max_examples_per_label: int | None = None
    max_background_examples: int | None = None
    include_label_types: list[str] | None = None
    exclude_label_types: list[str] | None = None
    include_group_names: list[str] | None = None
    exclude_group_names: list[str] | None = None
    map_species_to_group: bool | None = None
    target_mode: str | None = None
    balance_strategy: str | None = None
    background_ratio: float | None = None
    split_strategy: str | None = None
    train_ratio: float | None = None
    val_ratio: float | None = None
    test_ratio: float | None = None
    random_seed: int | None = None
    audio_lab_dataset_path: str | None = None
    audio_lab_metadata_path: str | None = None
    audio_lab_manifest_path: str | None = None


class SplitPayload(BaseModel):
    split_strategy: str | None = None
    train_ratio: float | None = None
    val_ratio: float | None = None
    test_ratio: float | None = None
    random_seed: int | None = None


def model_to_dict(payload: BaseModel) -> dict[str, Any]:
    if hasattr(payload, "model_dump"):
        return payload.model_dump(exclude_unset=True)
    return payload.dict(exclude_unset=True)


@router.get("")
def list_versions():
    return list_dataset_versions()


@router.post("")
def create_version(payload: DatasetVersionPayload):
    return create_dataset_version(model_to_dict(payload))


@router.get("/presets")
def presets():
    return get_dataset_presets()


def audio_lab_dataset_summary(dataset_dir: Path) -> dict[str, Any]:
    metadata_path = dataset_dir / "metadata.csv"
    manifest_path = dataset_dir / "dataset_manifest.json"
    readme_path = dataset_dir / "README.md"
    counts = {"rows": 0, "positives": 0, "negatives": 0, "hard_negatives": 0, "contaminants": 0}
    if metadata_path.exists():
        import csv

        with metadata_path.open("r", newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                counts["rows"] += 1
                review_status = row.get("review_status") or ""
                label = row.get("label") or ""
                if review_status == "confirmed" or label == dataset_dir.parent.name:
                    counts["positives"] += 1
                elif review_status == "hard_negative":
                    counts["hard_negatives"] += 1
                elif review_status in {"human_voice", "car_motor", "bird"}:
                    counts["contaminants"] += 1
                else:
                    counts["negatives"] += 1
    return {
        "species": dataset_dir.parent.name,
        "version": dataset_dir.name,
        "dataset_dir": str(dataset_dir),
        "metadata_path": str(metadata_path),
        "manifest_path": str(manifest_path),
        "readme_path": str(readme_path),
        "has_metadata": metadata_path.exists(),
        "has_manifest": manifest_path.exists(),
        "has_readme": readme_path.exists(),
        "counts": counts,
    }


@router.get("/audio-lab-curated")
def list_audio_lab_curated_datasets():
    root = settings.STORAGE_DIR / "audio_lab" / "curated_datasets"
    if not root.exists():
        return {"root": str(root), "items": []}
    items: list[dict[str, Any]] = []
    for species_dir in sorted([path for path in root.iterdir() if path.is_dir()], key=lambda path: path.name.lower()):
        for dataset_dir in sorted([path for path in species_dir.iterdir() if path.is_dir()], key=lambda path: path.name.lower(), reverse=True):
            if (dataset_dir / "metadata.csv").exists() or (dataset_dir / "dataset_manifest.json").exists():
                items.append(audio_lab_dataset_summary(dataset_dir))
    return {"root": str(root), "items": items}


@router.get("/{version_id}")
def get_version(version_id: str):
    return get_dataset_version(version_id)


@router.post("/{version_id}/build")
def build_version(version_id: str):
    return build_dataset_version(version_id)


@router.get("/{version_id}/items")
def list_items(
    version_id: str,
    normalized_label: str | None = None,
    item_role: str | None = None,
    confidence_source: str | None = None,
    split: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    return get_dataset_items(
        version_id,
        {
            "normalized_label": normalized_label,
            "item_role": item_role,
            "confidence_source": confidence_source,
            "split": split,
            "limit": limit,
            "offset": offset,
        },
    )


@router.get("/{version_id}/stats")
def stats(version_id: str):
    return get_dataset_stats(version_id)


@router.get("/{version_id}/audit")
def audit(version_id: str):
    return get_dataset_audit(version_id)


@router.post("/{version_id}/splits")
def split(version_id: str, payload: SplitPayload):
    return assign_splits(version_id, model_to_dict(payload))


@router.get("/{version_id}/export")
def export(version_id: str, format: str = "csv", included_only: bool = False):
    output_path = export_dataset_manifest(version_id, format=format, included_only=included_only)
    return FileResponse(output_path, filename=output_path.name)


@router.post("/{version_id}/lock")
def lock(version_id: str):
    return lock_dataset_version(version_id)


@router.post("/{version_id}/archive")
def archive(version_id: str):
    return archive_dataset_version(version_id)
