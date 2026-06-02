from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import wave
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


AUDIO_EXTENSIONS = {".wav", ".flac", ".mp3", ".ogg", ".m4a"}
MANIFEST_NAMES = {
    "metadata.csv",
    "dataset_manifest.json",
    "manifest.json",
    "manifest.csv",
    "annotations.json",
    "labels.csv",
    "README.md",
}
IGNORED_DIRS = {".git", ".venv", ".venv-ml", "node_modules", "__pycache__", ".pytest_cache", "dist", "site-packages"}
STORAGE_HEAVY_DIRS = {"outputs", "uploads", "folder_batch_jobs", "batch_jobs", "calibration_reports", "spectrograms"}
KEYWORD_MANIFEST_PARTS = (
    "dataset",
    "manifest",
    "annotation",
    "label",
    "negative",
    "negatives",
    "false",
    "falso",
    "hard_negative",
    "contaminant",
    "ruido",
    "lluvia",
    "viento",
    "ave",
    "bird",
    "insecto",
    "humano",
    "voz",
    "carro",
    "motor",
    "rana",
    "sapo",
    "pristimantis",
)
TARGET_SPECIES = "Pristimantis_simoterus"
TARGET_DATASET = "Pristimantis_simoterus_semilla"
READ_ONLY_NOTE = (
    "Modo solo lectura: no copia, no mueve, no borra audios, no modifica dataset_curado, "
    "no sobrescribe datasets y no entrena modelos."
)


@dataclass
class AudioAsset:
    path: str
    probable_type: str
    audio_counts: dict[str, int] = field(default_factory=dict)
    metadata_rows: int = 0
    approximate_duration_seconds: float | None = None
    duration_files_checked: int = 0
    manifests: list[str] = field(default_factory=list)
    labels_detected: list[str] = field(default_factory=list)
    species_detected: list[str] = field(default_factory=list)
    categories_detected: list[str] = field(default_factory=list)
    has_metadata: bool = False
    has_dataset_manifest: bool = False
    has_readme: bool = False
    splits: dict[str, int] = field(default_factory=dict)
    ready_for_training: bool = False
    negative_source_only: bool = False
    ambiguous_or_risky: bool = False
    use_for_pristimantis: str = "do_not_use_until_review"
    use_reason: str = ""
    warnings: list[str] = field(default_factory=list)


@dataclass
class InventoryReport:
    root: str
    generated_at: str
    dry_run: bool
    total_audio_folders: int
    total_audio_files_by_extension: dict[str, int]
    assets: list[AudioAsset]
    risks: list[str]
    plan_v02_test: dict[str, Any]
    plan_v02_real: dict[str, Any]


def safe_text(value: Any) -> str:
    return str(value or "").strip()


def normalized_path_text(path: Path) -> str:
    return str(path).replace("\\", "/").lower()


def depth_from(root: Path, path: Path) -> int:
    try:
        return len(path.relative_to(root).parts)
    except ValueError:
        return 0


def should_skip_dir(path: Path, root: Path, include_storage: bool, include_large_dirs: bool, max_depth: int | None) -> bool:
    if path.name in IGNORED_DIRS:
        return True
    if max_depth is not None and depth_from(root, path) > max_depth:
        return True
    text = normalized_path_text(path)
    if "/backend/storage" in text and not include_storage:
        return True
    if not include_large_dirs and "/backend/storage/audio_lab/" in text and path.name in STORAGE_HEAVY_DIRS:
        return True
    return False


def is_inside_ignored_dir(path: Path) -> bool:
    return any(part in IGNORED_DIRS for part in path.parts)


def recursive_audio_counts(path: Path, include_storage: bool, include_large_dirs: bool, max_files: int = 10000) -> Counter:
    counts: Counter = Counter()
    checked = 0
    for current, dirs, files in os.walk(path):
        current_path = Path(current)
        dirs[:] = [
            name
            for name in dirs
            if not should_skip_dir(current_path / name, path, include_storage, include_large_dirs, None)
        ]
        for filename in files:
            suffix = Path(filename).suffix.lower()
            if suffix in AUDIO_EXTENSIONS:
                counts[suffix] += 1
                checked += 1
                if checked >= max_files:
                    return counts
    return counts


def is_manifest_candidate(path: Path) -> bool:
    name = path.name.lower()
    if name in {item.lower() for item in MANIFEST_NAMES}:
        return True
    if path.suffix.lower() not in {".csv", ".json", ".md"}:
        return False
    return any(part in name for part in KEYWORD_MANIFEST_PARTS)


def audio_duration_seconds(path: Path) -> float | None:
    if path.suffix.lower() != ".wav":
        return None
    try:
        with wave.open(str(path), "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            if rate:
                return frames / float(rate)
    except (wave.Error, OSError, EOFError):
        return None
    return None


def read_csv_rows(path: Path, max_rows: int = 5000) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as handle:
            for index, row in enumerate(csv.DictReader(handle)):
                if index >= max_rows:
                    break
                rows.append(dict(row))
    except (OSError, UnicodeDecodeError, csv.Error):
        return []
    return rows


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def row_value(row: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def tokenize(text: str) -> set[str]:
    lowered = text.replace("\\", "/").lower()
    for char in " ()[]{}.,;:-":
        lowered = lowered.replace(char, "_")
    return {part for part in lowered.split("_") if part}


def infer_categories_from_text(text: str, target_species: str = TARGET_SPECIES) -> set[str]:
    tokens = tokenize(text)
    categories: set[str] = set()
    lowered = text.lower()
    target_lower = target_species.lower()

    if target_lower in lowered or target_lower.replace("_", " ") in lowered:
        categories.add("positives")
    if tokens & {"positive", "positives", "positivo", "positivos"}:
        categories.add("positives")
    if tokens & {"negative", "negatives", "negativo", "negativos", "no", "non", "no_pristimantis", "otros", "ruido", "ruidos", "noise"}:
        categories.add("negatives")
    if tokens & {"hard", "hardnegative", "hardnegatives"} or "hard_negative" in lowered or "hard-neg" in lowered:
        categories.add("hard_negatives")
    if tokens & {"contaminant", "contaminants", "contaminante", "contaminantes"}:
        categories.add("contaminants")
    if tokens & {"unsure", "uncertain", "dudoso", "revisar", "review"}:
        categories.add("unsure")
    if tokens & {"humano", "human", "voz", "voice"}:
        categories.update({"contaminants", "human_voice"})
    if tokens & {"carro", "car", "motor", "motores", "vehicle"}:
        categories.update({"contaminants", "car_motor"})
    if tokens & {"ave", "aves", "bird", "birds"}:
        categories.update({"hard_negatives", "bird"})
    if tokens & {"insecto", "insectos", "insect", "insects"}:
        categories.update({"hard_negatives", "insect"})
    if tokens & {"lluvia", "rain"}:
        categories.update({"negatives", "rain"})
    if tokens & {"viento", "wind"}:
        categories.update({"negatives", "wind"})
    if tokens & {"silencio", "silence", "silent"}:
        categories.update({"negatives", "silence"})
    if tokens & {
        "rana",
        "ranas",
        "sapo",
        "sapos",
        "frog",
        "frogs",
        "lepfus",
        "lepins",
        "boapla",
        "rhihor",
        "scirub",
        "boana",
        "allobates",
        "andinobates",
        "atelopus",
        "centrolene",
        "dendropsophus",
        "hyalinobatrachium",
        "nymphargus",
        "rhinella",
        "teratohyla",
    }:
        if target_lower not in lowered:
            categories.update({"hard_negatives", "other_frogs"})
    return categories or {"unknown"}


def infer_probable_type(path: Path, categories: set[str], has_metadata: bool, has_manifest: bool) -> str:
    text = normalized_path_text(path)
    if has_metadata and has_manifest and "audio_lab/curated_datasets" in text:
        return "audio_lab_dataset"
    if has_metadata and has_manifest:
        return "curated_dataset"
    if "segmentos entrenamiento" in text or "/train/" in text or "/validation/" in text or "/test/" in text:
        return "training_segments"
    if "dataset_curado" in text or "dataset_ranas" in text:
        return "curated_dataset"
    if categories & {"hard_negatives"}:
        return "hard_negative_pool"
    if categories & {"human_voice", "car_motor", "contaminants"}:
        return "contaminants_pool"
    if categories & {"negatives", "rain", "wind", "silence"}:
        return "negative_pool"
    if "wetransfer" in text or "uploads" in text:
        return "raw_audio_folder"
    if "imports" in text or "manifest" in text:
        return "external_import"
    return "unknown_audio_pool"


def classify_use_for_pristimantis(path: Path, probable_type: str, categories: set[str], audio_counts: Counter) -> tuple[str, str]:
    text = normalized_path_text(path)
    leaf_categories = infer_categories_from_text(path.name)
    total_audio = sum(audio_counts.values())
    if "dataset_curado" in text and TARGET_SPECIES.lower() not in text:
        return "do_not_use_until_review", "dataset_curado es historico y no debe modificarse; revisar/exportar solo con trazabilidad."
    if "audio_lab/curated_datasets/pristimantis_simoterus" in text:
        return "positives", "Dataset AudioLab de la especie objetivo ya revisado."
    if "pristimantis_simoterus" in text and categories == {"positives"}:
        return "positives", "Ruta/metadata apunta a la especie objetivo."
    if categories & {"human_voice", "car_motor"}:
        return "contaminants", "Voz humana/carro/motor conviene mantener separado como contaminante."
    if leaf_categories & {"rain", "wind", "silence", "negatives"} and not (leaf_categories & {"other_frogs", "bird", "insect"}):
        return "negatives", "La carpeta hoja indica ruido/no objetivo; usar como negativo si no contiene la especie objetivo."
    if categories & {"other_frogs", "bird", "insect"}:
        return "hard_negatives", "Son biofonias o especies cercanas que pueden confundir al clasificador."
    if categories & {"rain", "wind", "silence", "negatives"}:
        if probable_type == "raw_audio_folder" and total_audio:
            return "source_for_sampling_negatives", "Audios crudos/largos: usar como fuente para muestrear negativos, no como clips directos."
        return "negatives", "Fuente con ruido/no objetivo apropiada como negativo si la duracion y etiquetas son validas."
    if probable_type == "raw_audio_folder" and total_audio:
        return "do_not_use_until_review", "Audios crudos sin etiquetas claras; revisar antes de usarlos."
    return "do_not_use_until_review", "No hay etiquetas suficientes para reutilizacion automatica."


def collect_metadata_signals(asset_dir: Path) -> tuple[set[str], set[str], Counter, dict[str, set[str]], list[str], int]:
    labels: set[str] = set()
    species: set[str] = set()
    splits: Counter = Counter()
    source_splits: dict[str, set[str]] = defaultdict(set)
    warnings: list[str] = []
    metadata_rows = 0

    metadata = asset_dir / "metadata.csv"
    labels_csv = asset_dir / "labels.csv"
    for csv_path in [metadata, labels_csv]:
        if not csv_path.exists():
            continue
        rows = read_csv_rows(csv_path)
        if csv_path == metadata:
            metadata_rows = len(rows)
        if csv_path == metadata and not rows:
            warnings.append("metadata.csv no se pudo leer o esta vacio.")
        for row in rows:
            label = row_value(row, "label", "taxonomy_label", "final_label", "reviewed_label", "target_species")
            if label:
                labels.add(label)
                if "_" in label and not label.startswith("no_"):
                    species.add(label)
            split = row_value(row, "split", "dataset_split").lower()
            if split:
                if split == "val":
                    split = "validation"
                splits[split] += 1
            source = row_value(row, "source_audio_path", "source_path", "original_audio_path")
            if source and split and split not in {"excluded", "sin_split", "none", "n/a"}:
                source_splits[source].add(split)

    manifest = read_json(asset_dir / "dataset_manifest.json") if (asset_dir / "dataset_manifest.json").exists() else None
    if isinstance(manifest, dict):
        for key in ("species_label", "target_species", "label", "dataset_name"):
            value = safe_text(manifest.get(key))
            if value and "_" in value:
                species.add(value)
                labels.add(value)
        items = manifest.get("items") or manifest.get("clips") or []
        if isinstance(items, list):
            for item in items[:5000]:
                if not isinstance(item, dict):
                    continue
                label = row_value(item, "label", "target_species", "category")
                if label:
                    labels.add(label)
                split = row_value(item, "split", "dataset_split").lower()
                if split:
                    if split == "val":
                        split = "validation"
                    splits[split] += 1

    return labels, species, splits, source_splits, warnings, metadata_rows


def scan_audio_assets(
    root: Path,
    max_depth: int | None = None,
    include_storage: bool = False,
    include_large_dirs: bool = False,
    duration_limit_per_folder: int = 80,
) -> tuple[list[AudioAsset], Counter, list[str]]:
    assets: list[AudioAsset] = []
    total_counts: Counter = Counter()
    global_source_splits: dict[str, set[str]] = defaultdict(set)
    root = root.resolve()

    for current, dirs, files in os.walk(root):
        current_path = Path(current)
        if is_inside_ignored_dir(current_path.relative_to(root)):
            dirs[:] = []
            continue
        dirs[:] = [
            name
            for name in dirs
            if not should_skip_dir(current_path / name, root, include_storage, include_large_dirs, max_depth)
        ]

        audio_counts: Counter = Counter()
        audio_files: list[Path] = []
        manifest_files: list[str] = []
        for filename in files:
            file_path = current_path / filename
            suffix = file_path.suffix.lower()
            if suffix in AUDIO_EXTENSIONS:
                audio_counts[suffix] += 1
                audio_files.append(file_path)
            elif is_manifest_candidate(file_path):
                manifest_files.append(filename)

        if not audio_counts and not manifest_files:
            continue

        total_counts.update(audio_counts)
        has_metadata = "metadata.csv" in manifest_files
        has_dataset_manifest = "dataset_manifest.json" in manifest_files
        has_readme = "README.md" in manifest_files
        if has_metadata or has_dataset_manifest:
            nested_counts = recursive_audio_counts(current_path, include_storage, include_large_dirs)
            if nested_counts:
                audio_counts = nested_counts
        labels, species, splits, source_splits, warnings, metadata_rows = collect_metadata_signals(current_path)
        for source, split_set in source_splits.items():
            global_source_splits[source].update(split_set)

        categories = infer_categories_from_text(str(current_path))
        categories.update(infer_categories_from_text(" ".join(labels)))
        if labels and TARGET_SPECIES not in labels and any(label for label in labels if not label.startswith("no_")):
            categories.add("other_frogs")
            categories.add("hard_negatives")
        if labels and TARGET_SPECIES in labels:
            categories.add("positives")
        if len(categories) > 1:
            categories.discard("unknown")

        duration_total = 0.0
        duration_checked = 0
        for audio_file in audio_files[:duration_limit_per_folder]:
            duration = audio_duration_seconds(audio_file)
            if duration is not None:
                duration_total += duration
                duration_checked += 1
        approximate_duration = duration_total if duration_checked else None

        probable_type = infer_probable_type(current_path, categories, has_metadata, has_dataset_manifest)
        use_for, reason = classify_use_for_pristimantis(current_path, probable_type, categories, audio_counts)
        ready = (
            has_metadata
            and has_dataset_manifest
            and has_readme
            and {"train", "validation", "test"}.issubset(set(splits))
            and "positives" in categories
            and ("negatives" in categories or "hard_negatives" in categories)
        )
        negative_only = use_for in {"negatives", "hard_negatives", "contaminants", "source_for_sampling_negatives"}
        ambiguous = use_for == "do_not_use_until_review" or "unknown" in categories

        if has_metadata and ("negatives" not in categories and "hard_negatives" not in categories) and "positives" in categories:
            warnings.append("Dataset/carpeta con positivos pero sin negativos detectados.")
        if has_metadata and not has_dataset_manifest:
            warnings.append("Tiene metadata.csv pero falta dataset_manifest.json.")
        if has_dataset_manifest and not has_metadata:
            warnings.append("Tiene dataset_manifest.json pero falta metadata.csv.")
        if audio_counts and not manifest_files and probable_type != "raw_audio_folder":
            warnings.append("Audio sin metadata/manifest local; revisar etiquetas antes de usar.")
        if approximate_duration and duration_checked and approximate_duration / duration_checked > 30:
            warnings.append("Duracion media mayor a 30s en WAV revisados; no usar como clips directos.")

        assets.append(
            AudioAsset(
                path=str(current_path),
                probable_type=probable_type,
                audio_counts=dict(sorted(audio_counts.items())),
                metadata_rows=metadata_rows,
                approximate_duration_seconds=round(approximate_duration, 3) if approximate_duration is not None else None,
                duration_files_checked=duration_checked,
                manifests=sorted(manifest_files),
                labels_detected=sorted(labels),
                species_detected=sorted(species),
                categories_detected=sorted(categories),
                has_metadata=has_metadata,
                has_dataset_manifest=has_dataset_manifest,
                has_readme=has_readme,
                splits=dict(sorted(splits.items())),
                ready_for_training=ready,
                negative_source_only=negative_only,
                ambiguous_or_risky=ambiguous,
                use_for_pristimantis=use_for,
                use_reason=reason,
                warnings=warnings,
            )
        )

    risks: list[str] = []
    leakage = {source: splits for source, splits in global_source_splits.items() if len(splits) > 1}
    if leakage:
        risks.append(f"Posible leakage: {len(leakage)} source_audio_path aparecen en mas de un split.")
    if any("dataset_curado" in normalized_path_text(Path(asset.path)) for asset in assets):
        risks.append("dataset_curado fue inventariado solo para lectura; no modificar ni copiar masivamente.")
    if any("/backend/storage" in normalized_path_text(Path(asset.path)) for asset in assets):
        risks.append("backend/storage contiene derivados/outputs que no deben subirse a Git.")
    return assets, total_counts, risks


def score_source(asset: AudioAsset, desired: str) -> int:
    total_audio = max(sum(asset.audio_counts.values()), asset.metadata_rows)
    score = total_audio
    if asset.has_metadata:
        score += 50
    if asset.has_dataset_manifest:
        score += 30
    if asset.ambiguous_or_risky:
        score -= 100
    if desired == "negatives" and asset.use_for_pristimantis in {"negatives", "source_for_sampling_negatives"}:
        score += 200
    if desired == "hard_negatives" and asset.use_for_pristimantis == "hard_negatives":
        score += 200
    if desired == "contaminants" and asset.use_for_pristimantis == "contaminants":
        score += 200
    return score


def recommended_sources(assets: list[AudioAsset], desired: str, limit: int = 6) -> list[AudioAsset]:
    if desired == "negatives":
        allowed = {"negatives", "source_for_sampling_negatives"}
    elif desired == "hard_negatives":
        allowed = {"hard_negatives"}
    elif desired == "contaminants":
        allowed = {"contaminants"}
    else:
        allowed = {desired}
    candidates = [
        asset
        for asset in assets
        if asset.use_for_pristimantis in allowed and max(sum(asset.audio_counts.values()), asset.metadata_rows) > 0
    ]
    return sorted(candidates, key=lambda asset: score_source(asset, desired), reverse=True)[:limit]


def allocate_counts(sources: list[AudioAsset], target: int) -> list[dict[str, Any]]:
    if not sources:
        return []
    remaining = target
    allocations: list[dict[str, Any]] = []
    for index, source in enumerate(sources):
        available = max(sum(source.audio_counts.values()), source.metadata_rows, 1)
        slots_left = len(sources) - index
        proposed = min(available, max(1, remaining // slots_left))
        if index == len(sources) - 1:
            proposed = min(available, remaining)
        allocations.append({"path": source.path, "max_files": proposed, "why": source.use_reason})
        remaining -= proposed
        if remaining <= 0:
            break
    return allocations


def build_plan(assets: list[AudioAsset], version: str, negatives_target: int, hard_target: int) -> dict[str, Any]:
    negative_sources = recommended_sources(assets, "negatives")
    hard_sources = recommended_sources(assets, "hard_negatives")
    contaminants = recommended_sources(assets, "contaminants", limit=4)
    positives = [asset for asset in assets if asset.use_for_pristimantis == "positives"]
    review_first = [asset for asset in assets if asset.use_for_pristimantis == "do_not_use_until_review" and sum(asset.audio_counts.values()) > 0][:10]
    return {
        "dataset_name": TARGET_DATASET,
        "species_label": TARGET_SPECIES,
        "version": version,
        "copy_files": False,
        "split_by_source_audio_path": True,
        "positive_sources": [{"path": asset.path, "audio_files": max(sum(asset.audio_counts.values()), asset.metadata_rows)} for asset in positives[:5]],
        "negative_imports": allocate_counts(negative_sources, negatives_target),
        "hard_negative_imports": allocate_counts(hard_sources, hard_target),
        "contaminants_keep_separate": [{"path": asset.path, "audio_files": max(sum(asset.audio_counts.values()), asset.metadata_rows)} for asset in contaminants],
        "review_before_use": [{"path": asset.path, "reason": asset.use_reason} for asset in review_first],
        "do_not_use_yet": [
            {"path": asset.path, "reason": "ambigua o sin metadata clara"}
            for asset in review_first[:5]
        ],
    }


def global_risks(assets: list[AudioAsset], scanner_risks: list[str]) -> list[str]:
    risks = list(scanner_risks)
    positives = sum(max(sum(asset.audio_counts.values()), asset.metadata_rows) for asset in assets if asset.use_for_pristimantis == "positives")
    negatives = sum(max(sum(asset.audio_counts.values()), asset.metadata_rows) for asset in assets if asset.use_for_pristimantis in {"negatives", "source_for_sampling_negatives"})
    if positives and negatives > positives * 20:
        risks.append(f"Hay muchos negativos potenciales ({negatives}) frente a pocos positivos ({positives}); balancear muestreo.")
    for asset in assets:
        risks.extend([f"{asset.path}: {warning}" for warning in asset.warnings[:2]])
    return risks[:80]


def markdown_escape(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", "<br>")


def asset_rows(assets: list[AudioAsset], predicate, limit: int = 20) -> list[str]:
    rows: list[str] = []
    for asset in [item for item in assets if predicate(item)][:limit]:
        count = max(sum(asset.audio_counts.values()), asset.metadata_rows)
        rows.append(
            f"| {markdown_escape(asset.path)} | {asset.probable_type} | {count} | "
            f"{', '.join(asset.categories_detected) or '-'} | {asset.use_for_pristimantis} | {markdown_escape(asset.use_reason)} |"
        )
    if not rows:
        rows.append("| - | - | 0 | - | - | No se encontraron fuentes claras. |")
    return rows


def render_plan_commands(plan: dict[str, Any], max_examples: int = 3) -> list[str]:
    lines: list[str] = []
    for import_type, key in (("negatives", "negative_imports"), ("hard_negatives", "hard_negative_imports")):
        for item in plan.get(key, [])[:max_examples]:
            payload = {
                "species_label": plan["species_label"],
                "dataset_name": plan["dataset_name"],
                "version": plan["version"],
                "negative_source_path": item["path"],
                "import_type": import_type,
                "copy_files": False,
                "max_files": item["max_files"],
                "notes": f"Inventario automatico {plan['version']}",
            }
            lines.extend(
                [
                    "```json",
                    json.dumps(payload, ensure_ascii=False, indent=2),
                    "```",
                ]
            )
    return lines


def render_markdown(report: InventoryReport) -> str:
    assets = report.assets
    curated = [asset for asset in assets if asset.probable_type in {"curated_dataset", "audio_lab_dataset"}]
    lines = [
        "# Inventario de audio assets AcusticaFauna",
        "",
        f"Generado: {report.generated_at}",
        "",
        READ_ONLY_NOTE,
        "",
        "## 1. Resumen ejecutivo",
        "",
        f"- Raiz auditada: `{report.root}`",
        f"- Carpetas con audio/manifests: {report.total_audio_folders}",
        f"- Archivos por extension: {', '.join(f'{k}={v}' for k, v in sorted(report.total_audio_files_by_extension.items())) or '0'}",
        f"- Datasets curados detectados: {len(curated)}",
        "- Recomendacion: crear `Pristimantis_simoterus_semilla v0.2` sin sobrescribir `v0.1`, con `copy_files=false` y split por `source_audio_path`.",
        "",
        "## 2. Total de carpetas con audio",
        "",
        f"{report.total_audio_folders}",
        "",
        "## 3. Total de archivos por extension",
        "",
        "| Extension | Archivos |",
        "|---|---:|",
    ]
    for extension, count in sorted(report.total_audio_files_by_extension.items()):
        lines.append(f"| {extension} | {count} |")

    lines.extend(
        [
            "",
            "## 4. Datasets curados encontrados",
            "",
            "| Ruta | Tipo | Audios | Categorias | Uso Pristimantis | Razon |",
            "|---|---|---:|---|---|---|",
            *asset_rows(assets, lambda item: item.probable_type in {"curated_dataset", "audio_lab_dataset"}, limit=30),
            "",
            "## 5. Fuentes positivas para Pristimantis",
            "",
            "| Ruta | Tipo | Audios | Categorias | Uso Pristimantis | Razon |",
            "|---|---|---:|---|---|---|",
            *asset_rows(assets, lambda item: item.use_for_pristimantis == "positives", limit=20),
            "",
            "## 6. Fuentes negativas recomendadas",
            "",
            "| Ruta | Tipo | Audios | Categorias | Uso Pristimantis | Razon |",
            "|---|---|---:|---|---|---|",
            *asset_rows(recommended_sources(assets, "negatives", limit=20), lambda _item: True, limit=20),
            "",
            "## 7. Fuentes hard negative recomendadas",
            "",
            "| Ruta | Tipo | Audios | Categorias | Uso Pristimantis | Razon |",
            "|---|---|---:|---|---|---|",
            *asset_rows(recommended_sources(assets, "hard_negatives", limit=20), lambda _item: True, limit=20),
            "",
            "## 8. Fuentes contaminantes",
            "",
            "| Ruta | Tipo | Audios | Categorias | Uso Pristimantis | Razon |",
            "|---|---|---:|---|---|---|",
            *asset_rows(recommended_sources(assets, "contaminants", limit=20), lambda _item: True, limit=20),
            "",
            "## 9. Fuentes dudosas/no usar",
            "",
            "| Ruta | Tipo | Audios | Categorias | Uso Pristimantis | Razon |",
            "|---|---|---:|---|---|---|",
            *asset_rows(assets, lambda item: item.use_for_pristimantis == "do_not_use_until_review" and sum(item.audio_counts.values()) > 0, limit=30),
            "",
            "## 10. Riesgos",
            "",
        ]
    )
    if report.risks:
        lines.extend(f"- {risk}" for risk in report.risks)
    else:
        lines.append("- No se detectaron riesgos globales en el muestreo.")

    lines.extend(
        [
            "",
            "## 11. Plan recomendado para v0.2_test",
            "",
            f"- Dataset: `{report.plan_v02_test['dataset_name']}`",
            f"- Version: `{report.plan_v02_test['version']}`",
            "- Conservar positivos de `Pristimantis_simoterus/v0.1`.",
            "- Importar pocos negativos/hard negatives para validar flujo antes del real.",
            "- `copy_files=false`; no copiar audios masivamente.",
            "",
            "Negativos test:",
        ]
    )
    lines.extend(f"- {item['max_files']} desde `{item['path']}`" for item in report.plan_v02_test["negative_imports"][:5])
    lines.append("")
    lines.append("Hard negatives test:")
    lines.extend(f"- {item['max_files']} desde `{item['path']}`" for item in report.plan_v02_test["hard_negative_imports"][:5])

    lines.extend(
        [
            "",
            "## 12. Plan recomendado para v0.2 real",
            "",
            "- Objetivo inicial: 51 positivos de v0.1, 300 negativos variados, 50 hard negatives, contaminantes separados.",
            "- No sobrescribir `v0.1`; usar version nueva `v0.2`.",
            "- Split por `source_audio_path` para evitar leakage.",
            "",
            "Negativos reales:",
        ]
    )
    lines.extend(f"- {item['max_files']} desde `{item['path']}`" for item in report.plan_v02_real["negative_imports"][:8])
    lines.append("")
    lines.append("Hard negatives reales:")
    lines.extend(f"- {item['max_files']} desde `{item['path']}`" for item in report.plan_v02_real["hard_negative_imports"][:8])
    lines.append("")
    lines.append("Revisar manualmente antes de usar:")
    lines.extend(f"- `{item['path']}`: {item['reason']}" for item in report.plan_v02_real["review_before_use"][:10])

    lines.extend(
        [
            "",
            "## 13. Comandos o pasos para importar desde la UI",
            "",
            "En UI: AudioLab -> Crear/actualizar dataset -> Importar negativos. Usar estos valores base:",
            "",
            "- `dataset_name = Pristimantis_simoterus_semilla`",
            "- `species_label = Pristimantis_simoterus`",
            "- `copy_files = false`",
            "- `overwrite = false`",
            "",
            "Payloads sugeridos para `POST /api/audio-lab/curated-datasets/import-negatives`:",
            "",
            "### v0.2_test",
            "",
            *render_plan_commands(report.plan_v02_test),
            "",
            "### v0.2 real",
            "",
            *render_plan_commands(report.plan_v02_real),
            "",
            "## 14. Que falta antes de entrenar",
            "",
            "- Ejecutar primero importacion test con pocos archivos y revisar `metadata.csv`/`dataset_manifest.json` generados.",
            "- Confirmar que los negativos no contienen Pristimantis_simoterus.",
            "- Mantener contaminantes separados; decidir luego si cuentan como negativos.",
            "- Verificar splits train/validation/test por `source_audio_path`.",
            "- Repetir QA de flujo y no entrenar hasta tener negativos y hard negatives suficientes.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_json(report: InventoryReport, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(report)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_inventory(root: Path, max_depth: int | None, include_storage: bool, include_large_dirs: bool, dry_run: bool) -> InventoryReport:
    assets, total_counts, scanner_risks = scan_audio_assets(
        root=root,
        max_depth=max_depth,
        include_storage=include_storage,
        include_large_dirs=include_large_dirs,
    )
    plan_test = build_plan(assets, "v0.2_test", negatives_target=10, hard_target=5)
    plan_real = build_plan(assets, "v0.2", negatives_target=300, hard_target=50)
    risks = global_risks(assets, scanner_risks)
    return InventoryReport(
        root=str(root.resolve()),
        generated_at=datetime.now(timezone.utc).isoformat(),
        dry_run=dry_run,
        total_audio_folders=len([asset for asset in assets if sum(asset.audio_counts.values()) > 0]),
        total_audio_files_by_extension=dict(sorted(total_counts.items())),
        assets=assets,
        risks=risks,
        plan_v02_test=plan_test,
        plan_v02_real=plan_real,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inventario seguro de audio assets AcusticaFauna.")
    parser.add_argument("--root", default=str(Path.cwd()), help="Raiz a auditar.")
    parser.add_argument("--output", default="docs/INVENTARIO_AUDIO_ASSETS.md", help="Salida markdown.")
    parser.add_argument("--json-output", default="docs/inventario_audio_assets.json", help="Salida JSON.")
    parser.add_argument("--max-depth", type=int, default=None, help="Profundidad maxima relativa a --root.")
    parser.add_argument("--include-storage", action="store_true", help="Incluye backend/storage.")
    parser.add_argument("--include-large-dirs", action="store_true", help="Incluye subdirectorios pesados de storage como outputs/jobs.")
    parser.add_argument("--dry-run", action="store_true", help="Marca el inventario como dry-run; el script sigue siendo solo lectura.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root)
    if not root.exists():
        print(f"Root no existe: {root}", file=sys.stderr)
        return 2

    report = build_inventory(
        root=root,
        max_depth=args.max_depth,
        include_storage=args.include_storage,
        include_large_dirs=args.include_large_dirs,
        dry_run=args.dry_run,
    )
    output = Path(args.output)
    json_output = Path(args.json_output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_markdown(report), encoding="utf-8")
    write_json(report, json_output)

    print("Inventario audio assets AcusticaFauna")
    print(f"- Carpetas con audio: {report.total_audio_folders}")
    print(f"- Archivos por extension: {report.total_audio_files_by_extension}")
    print(f"- Reporte markdown: {output}")
    print(f"- Reporte JSON: {json_output}")
    print(f"- Riesgos: {len(report.risks)}")
    print(READ_ONLY_NOTE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
