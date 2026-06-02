from __future__ import annotations

import argparse
import csv
import json
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


STATUSES = {"OK", "Advertencia", "Error", "No implementado", "No probado"}
READ_ONLY_NOTE = (
    "Modo seguro: este script no borra, no mueve audios, no entrena modelos, "
    "no promueve modelos y no modifica anotaciones ni datasets."
)


@dataclass
class ApiResult:
    path: str
    ok: bool
    status_code: int | None = None
    data: Any = None
    error: str | None = None


@dataclass
class ReportRow:
    section: str
    status: str
    findings: list[str] = field(default_factory=list)
    risk: str = ""
    action: str = ""

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"Estado invalido: {self.status}")


@dataclass
class DatasetAudit:
    species: str
    version: str
    path: Path
    has_metadata: bool
    has_manifest: bool
    has_readme: bool
    counts: Counter
    splits: Counter
    duplicate_source_splits: dict[str, set[str]]
    row_count: int
    warnings: list[str]


class SafeHttpClient:
    def __init__(self, base_url: str, timeout_seconds: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> ApiResult:
        query = ""
        if params:
            query = "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        url = f"{self.base_url}{path}{query}"
        request = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read().decode("utf-8", errors="replace")
                data = json.loads(raw) if raw else None
                return ApiResult(path=path, ok=True, status_code=response.status, data=data)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")[:500]
            return ApiResult(path=path, ok=False, status_code=exc.code, error=safe_text(raw or str(exc)))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            return ApiResult(path=path, ok=False, error=safe_text(str(exc)))


def safe_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(text))
    return normalized.encode("ascii", errors="ignore").decode("ascii")


def discover_project_paths(start: Path) -> tuple[Path, Path]:
    current = start.resolve()
    if (current / "backend" / "app").exists() and (current / "scripts").exists():
        backend_root = current
    elif (current / "acusticafauna-Back" / "backend" / "app").exists():
        backend_root = current / "acusticafauna-Back"
    elif (current.parent / "backend" / "app").exists():
        backend_root = current.parent
    else:
        backend_root = Path(__file__).resolve().parents[1]

    project_root = backend_root.parent if (backend_root.parent / "docs").exists() else backend_root
    return backend_root, project_root


def default_dataset_root(backend_root: Path) -> Path:
    return backend_root / "backend" / "storage" / "audio_lab" / "curated_datasets"


def load_openapi(client: SafeHttpClient) -> dict[str, Any] | None:
    result = client.get_json("/openapi.json")
    if result.ok and isinstance(result.data, dict):
        return result.data
    return None


def endpoint_exists(openapi: dict[str, Any] | None, path: str, method: str = "get") -> bool | None:
    if openapi is None:
        return None
    methods = openapi.get("paths", {}).get(path)
    if not isinstance(methods, dict):
        return False
    return method.lower() in methods


def first_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        items = payload.get("items") or payload.get("outputs") or payload.get("models") or []
    elif isinstance(payload, list):
        items = payload
    else:
        items = []
    return [item for item in items if isinstance(item, dict)]


def parse_metadata_csv(metadata_path: Path) -> list[dict[str, str]]:
    with metadata_path.open("r", newline="", encoding="utf-8-sig") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def value(row: dict[str, str], *keys: str) -> str:
    for key in keys:
        raw = row.get(key)
        if raw is not None and str(raw).strip():
            return str(raw).strip()
    return ""


def normalized_status(row: dict[str, str]) -> str:
    return value(row, "review_status", "status", "label_type", "user_feedback").lower()


def classify_row(row: dict[str, str], species: str) -> str:
    status = normalized_status(row)
    label = value(row, "label", "taxonomy_label", "final_label").lower()
    group_type = value(row, "group_type", "item_role", "recommended_training_use").lower()
    hard_negative = value(row, "hard_negative", "is_hard_negative").lower()

    if status in {"unsure", "uncertain", "dudoso", "sin_confirmar"} or group_type in {"unsure", "exclude_species_training"}:
        return "unsure"
    if status in {"human_voice", "car_motor", "bird", "contaminant", "contaminante"} or group_type in {"contaminant", "voz_humana"}:
        return "contaminants"
    if status in {"hard_negative", "negative_hard"} or hard_negative in {"1", "true", "yes", "si"} or "hard" in group_type:
        return "hard_negatives"
    if status in {"negative", "excluded", "excluded_from_training", "rejected"} or "negativo" in group_type or group_type == "background":
        return "negatives"
    if status in {"confirmed", "accepted", "positive", "gold"} or label == species.lower():
        return "positives"
    return "unsure"


def find_source_split_conflicts(rows: list[dict[str, str]]) -> dict[str, set[str]]:
    source_to_splits: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        source = value(row, "source_audio_path", "source_path", "original_audio_path")
        split = value(row, "split", "dataset_split").lower()
        if split == "val":
            split = "validation"
        if source and split and split not in {"sin_split", "none", "na", "n/a"}:
            source_to_splits[source].add(split)
    return {source: splits for source, splits in source_to_splits.items() if len(splits) > 1}


def audit_dataset_dir(dataset_dir: Path) -> DatasetAudit:
    species = dataset_dir.parent.name
    version = dataset_dir.name
    metadata_path = dataset_dir / "metadata.csv"
    manifest_path = dataset_dir / "dataset_manifest.json"
    readme_path = dataset_dir / "README.md"
    rows = parse_metadata_csv(metadata_path) if metadata_path.exists() else []

    counts: Counter = Counter()
    splits: Counter = Counter()
    for row in rows:
        counts[classify_row(row, species)] += 1
        split = value(row, "split", "dataset_split").lower() or "sin_split"
        if split == "val":
            split = "validation"
        splits[split] += 1

    warnings: list[str] = []
    missing = [
        name
        for name, exists in (
            ("metadata.csv", metadata_path.exists()),
            ("dataset_manifest.json", manifest_path.exists()),
            ("README.md", readme_path.exists()),
        )
        if not exists
    ]
    if missing:
        warnings.append("Faltan archivos obligatorios: " + ", ".join(missing))
    if counts["negatives"] == 0:
        warnings.append("Dataset sin negativos.")
    if counts["hard_negatives"] == 0:
        warnings.append("Dataset sin hard negatives.")
    if counts["positives"] < 20:
        warnings.append(f"Pocos positivos ({counts['positives']}).")

    required_splits = {"train", "validation", "test"}
    missing_splits = sorted(required_splits - set(splits))
    if missing_splits:
        warnings.append("Faltan splits: " + ", ".join(missing_splits))

    duplicate_source_splits = find_source_split_conflicts(rows)
    if duplicate_source_splits:
        warnings.append(f"{len(duplicate_source_splits)} source_audio_path aparecen en mas de un split.")

    return DatasetAudit(
        species=species,
        version=version,
        path=dataset_dir,
        has_metadata=metadata_path.exists(),
        has_manifest=manifest_path.exists(),
        has_readme=readme_path.exists(),
        counts=counts,
        splits=splits,
        duplicate_source_splits=duplicate_source_splits,
        row_count=len(rows),
        warnings=warnings,
    )


def find_dataset_dirs(dataset_root: Path) -> list[Path]:
    if not dataset_root.exists():
        return []
    dataset_dirs: list[Path] = []
    for species_dir in sorted([path for path in dataset_root.iterdir() if path.is_dir()], key=lambda path: path.name.lower()):
        for version_dir in sorted([path for path in species_dir.iterdir() if path.is_dir()], key=lambda path: path.name.lower()):
            if any((version_dir / name).exists() for name in ("metadata.csv", "dataset_manifest.json", "README.md")):
                dataset_dirs.append(version_dir)
    return dataset_dirs


def audit_backend(client: SafeHttpClient) -> tuple[ReportRow, dict[str, Any]]:
    health = client.get_json("/api/health")
    full = client.get_json("/api/health/full")
    context: dict[str, Any] = {
        "backend_status": "down",
        "ml_status": "unknown",
        "ml_api_base_url": "",
        "allowed_audio_roots": [],
    }
    findings: list[str] = []
    status = "OK"
    risk = "Bajo"
    action = "Continuar con AudioLab y datasets."

    if not health.ok:
        return (
            ReportRow(
                "Backend",
                "Error",
                [f"GET /api/health fallo: {health.error or health.status_code}"],
                "Alto",
                "Levantar FastAPI y repetir la auditoria.",
            ),
            context,
        )

    findings.append("GET /api/health responde.")
    context["backend_status"] = "up"

    if full.ok and isinstance(full.data, dict):
        context.update(
            {
                "backend_status": full.data.get("backend_status", "up"),
                "ml_status": full.data.get("ml_status", "unknown"),
                "ml_api_base_url": full.data.get("ml_api_base_url", ""),
                "allowed_audio_roots": full.data.get("allowed_audio_roots", []),
            }
        )
        findings.append(
            f"GET /api/health/full responde; ML={context['ml_status']}; "
            f"ML_API_BASE_URL={context['ml_api_base_url'] or '-'}."
        )
        findings.append(f"allowed_audio_roots={len(context['allowed_audio_roots'])}.")
        if context["ml_status"] != "up":
            status = "Advertencia"
            risk = "Medio"
            action = "Trabajar en modo backend/DSP; levantar ML antes de prediccion, modelos o entrenamiento ML."
    else:
        status = "Error"
        risk = "Alto"
        action = "Revisar /api/health/full; debe tolerar ML caido."
        findings.append(f"GET /api/health/full fallo: {full.error or full.status_code}")

    return ReportRow("Backend", status, findings, risk, action), context


def audit_audio_lab(client: SafeHttpClient, openapi: dict[str, Any] | None) -> tuple[ReportRow, dict[str, Any]]:
    findings: list[str] = []
    context: dict[str, Any] = {"latest_job_id": None, "jobs_count": 0, "outputs_count": None}
    status = "OK"
    risk = "Bajo"
    action = "Revisar outputs del ultimo job y anotar candidatos antes de crear dataset."

    jobs_exists = endpoint_exists(openapi, "/api/audio-lab/folder-batch/jobs", "get")
    annotations_exists = endpoint_exists(openapi, "/api/audio-lab/annotations", "get")
    bulk_exists = endpoint_exists(openapi, "/api/audio-lab/annotations/bulk", "post")
    undo_exists = endpoint_exists(openapi, "/api/audio-lab/annotations/undo-last-bulk", "post")
    dry_clean_exists = endpoint_exists(openapi, "/api/audio-lab/clean-manifest/dry-run", "post")

    if jobs_exists is False:
        return ReportRow("AudioLab", "No implementado", ["No existe GET /api/audio-lab/folder-batch/jobs."], "Medio", "Implementar listado de jobs o ajustar UI."), context
    if jobs_exists is None:
        status = "No probado"
        findings.append("No se pudo leer OpenAPI para confirmar endpoints.")

    jobs = client.get_json("/api/audio-lab/folder-batch/jobs", {"limit": 10})
    if jobs.ok:
        items = first_items(jobs.data)
        context["jobs_count"] = len(items)
        findings.append(f"Listado folder-batch OK: {len(items)} jobs visibles.")
        if items:
            latest = items[0]
            job_id = latest.get("id") or latest.get("job_id")
            context["latest_job_id"] = job_id
            if job_id:
                outputs = client.get_json(f"/api/audio-lab/folder-batch/jobs/{job_id}/outputs", {"limit": 50})
                if outputs.ok and isinstance(outputs.data, dict):
                    count = outputs.data.get("count", len(first_items(outputs.data)))
                    context["outputs_count"] = count
                    findings.append(f"Outputs del ultimo job ({job_id}) OK: {count}.")
                else:
                    status = "Advertencia"
                    findings.append(f"No se pudieron listar outputs de {job_id}: {outputs.error or outputs.status_code}.")

                annotations = client.get_json("/api/audio-lab/annotations", {"job_id": job_id})
                if annotations.ok:
                    findings.append(f"Annotations OK para job_id={job_id}.")
                else:
                    status = "Advertencia"
                    findings.append(f"Annotations no respondio para job_id={job_id}: {annotations.error or annotations.status_code}.")
    else:
        status = "Advertencia" if status != "No probado" else status
        risk = "Medio"
        findings.append(f"No se pudo listar folder-batch jobs: {jobs.error or jobs.status_code}.")

    endpoint_findings = [
        ("GET annotations", annotations_exists),
        ("POST bulk annotations", bulk_exists),
        ("POST undo last bulk", undo_exists),
        ("POST clean-manifest dry-run", dry_clean_exists),
    ]
    for label, exists in endpoint_findings:
        if exists is True:
            findings.append(f"{label}: implementado (no ejecutado si escribe).")
        elif exists is False:
            status = "Advertencia" if status == "OK" else status
            findings.append(f"{label}: no implementado.")
    return ReportRow("AudioLab", status, findings, risk, action), context


def audit_datasets(dataset_root: Path) -> tuple[ReportRow, list[DatasetAudit]]:
    dataset_dirs = find_dataset_dirs(dataset_root)
    audits = [audit_dataset_dir(path) for path in dataset_dirs]
    if not dataset_root.exists():
        return (
            ReportRow(
                "Datasets curados",
                "Error",
                [f"No existe dataset_root: {dataset_root}"],
                "Alto",
                "Verificar --dataset-root o generar un dataset desde AudioLab.",
            ),
            audits,
        )
    if not audits:
        return (
            ReportRow(
                "Datasets curados",
                "Advertencia",
                [f"No se encontraron datasets versionados en {dataset_root}."],
                "Medio",
                "Crear dataset desde revisados de AudioLab.",
            ),
            audits,
        )

    findings = [f"Datasets encontrados: {len(audits)}."]
    status = "OK"
    risk = "Bajo"
    for audit in audits:
        counts = audit.counts
        split_text = ", ".join(f"{key}={value}" for key, value in sorted(audit.splits.items())) or "sin filas"
        findings.append(
            f"{audit.species}/{audit.version}: rows={audit.row_count}, "
            f"pos={counts['positives']}, neg={counts['negatives']}, hard_neg={counts['hard_negatives']}, "
            f"cont={counts['contaminants']}, unsure={counts['unsure']}; splits={split_text}."
        )
        if audit.warnings:
            status = "Advertencia"
            risk = "Medio"
            findings.extend([f"{audit.species}/{audit.version}: {warning}" for warning in audit.warnings[:5]])

    action = "Completar metadata/manifest/README, splits y negativos antes de pasar a entrenamiento."
    if status == "OK":
        action = "Usar el dataset mas reciente para crear/versionar entrenamiento."
    return ReportRow("Datasets curados", status, findings, risk, action), audits


def audit_training(client: SafeHttpClient, openapi: dict[str, Any] | None, dataset_audits: list[DatasetAudit]) -> ReportRow:
    findings: list[str] = []
    status = "OK"
    risk = "Bajo"
    if endpoint_exists(openapi, "/api/training-datasets/audio-lab-curated", "get") is False:
        return ReportRow("Entrenamiento", "No implementado", ["No existe GET /api/training-datasets/audio-lab-curated."], "Medio", "Exponer datasets AudioLab al selector de Entrenamiento.")

    audio_lab = client.get_json("/api/training-datasets/audio-lab-curated")
    versions = client.get_json("/api/training-datasets")
    if audio_lab.ok:
        items = first_items(audio_lab.data)
        findings.append(f"Entrenamiento ve {len(items)} datasets AudioLab.")
        local_keys = {(audit.species, audit.version) for audit in dataset_audits}
        api_keys = {(item.get("species"), item.get("version")) for item in items}
        missing = sorted(local_keys - api_keys)
        if missing:
            status = "Advertencia"
            risk = "Medio"
            findings.append("Datasets locales no visibles en Entrenamiento: " + ", ".join(f"{s}/{v}" for s, v in missing[:5]))
    else:
        status = "Advertencia"
        risk = "Medio"
        findings.append(f"No se pudo consultar audio-lab-curated: {audio_lab.error or audio_lab.status_code}.")

    if versions.ok:
        findings.append(f"Versiones entrenables registradas: {len(first_items(versions.data))}.")
    else:
        status = "Advertencia"
        findings.append(f"No se pudo listar /api/training-datasets: {versions.error or versions.status_code}.")

    return ReportRow("Entrenamiento", status, findings, risk, "Crear version solo manualmente desde UI/API cuando el dataset este completo.")


def audit_ml_models(client: SafeHttpClient, openapi: dict[str, Any] | None) -> ReportRow:
    if endpoint_exists(openapi, "/api/ml/models/registry", "get") is False:
        return ReportRow("Modelos ML", "No implementado", ["No existe GET /api/ml/models/registry."], "Medio", "Implementar registry o documentar que ML no esta disponible.")

    result = client.get_json("/api/ml/models/registry")
    if not result.ok:
        return ReportRow(
            "Modelos ML",
            "Advertencia",
            [f"No se pudo listar registry: {result.error or result.status_code}."],
            "Medio",
            "Levantar ML API antes de administrar modelos; no promover ni archivar desde QA.",
        )

    data = result.data if isinstance(result.data, dict) else {}
    items = first_items(data)
    active = data.get("active_model") or data.get("active") or data.get("current_model") or "no reportado"
    counts = Counter(str(item.get("status") or item.get("stage") or "unknown").lower() for item in items)
    findings = [
        f"Modelos registrados: {len(items)}.",
        f"Modelo activo: {active}.",
        f"experimentales={counts['experimental'] + counts['candidate']}, archivados={counts['archived']}, descartados={counts['rejected'] + counts['discarded']}.",
    ]
    return ReportRow("Modelos ML", "OK", findings, "Bajo", "Comparar metricas antes de promover manualmente cualquier modelo.")


def audit_taxonomy(client: SafeHttpClient, species: str) -> ReportRow:
    result = client.get_json("/api/taxonomy", {"label": species, "limit": 10})
    if not result.ok:
        return ReportRow("Taxonomia", "Advertencia", [f"No se pudo consultar taxonomia para {species}: {result.error or result.status_code}."], "Medio", "Revisar backend y sugerir taxonomia desde dataset.")
    items = first_items(result.data)
    if not items:
        return ReportRow("Taxonomia", "Advertencia", [f"{species} no existe en taxonomia."], "Medio", "Crear o sugerir taxonomia desde dataset antes de entrenamiento.")
    item = items[0]
    trainable = item.get("use_for_training")
    aliases = item.get("aliases") or "-"
    code = item.get("code") or "-"
    status = "OK" if trainable in {1, True, "1", "true", "True"} else "Advertencia"
    findings = [
        f"{species} existe en taxonomia.",
        f"Entrenable={trainable}; aliases={aliases}; code={code}.",
    ]
    return ReportRow("Taxonomia", status, findings, "Bajo" if status == "OK" else "Medio", "Marcar como entrenable solo si la especie esta revisada.")


def audit_imports(client: SafeHttpClient, openapi: dict[str, Any] | None) -> ReportRow:
    findings: list[str] = []
    status = "OK"
    local_exists = endpoint_exists(openapi, "/api/imports/local", "post")
    advanced_exists = endpoint_exists(openapi, "/api/imports/local-advanced", "post")
    stats_exists = endpoint_exists(openapi, "/api/curated-dataset/stats", "get")
    segments_exists = endpoint_exists(openapi, "/api/curated-dataset/segments", "get")

    for label, exists in (
        ("POST /api/imports/local", local_exists),
        ("POST /api/imports/local-advanced", advanced_exists),
        ("GET /api/curated-dataset/stats", stats_exists),
        ("GET /api/curated-dataset/segments", segments_exists),
    ):
        if exists is True:
            findings.append(f"{label}: implementado.")
        elif exists is False:
            status = "Advertencia"
            findings.append(f"{label}: no implementado.")

    stats = client.get_json("/api/curated-dataset/stats")
    if stats.ok and isinstance(stats.data, dict):
        findings.append(f"Segmentos importados reportados: {stats.data.get('total_segments', 'no reportado')}.")
    else:
        status = "Advertencia" if status == "OK" else status
        findings.append(f"No se pudo leer stats de Dataset Crudo: {stats.error or stats.status_code}.")

    pending = client.get_json("/api/curated-dataset/segments", {"review_status": "pending", "limit": 1})
    if pending.ok and isinstance(pending.data, dict):
        findings.append(f"Pendientes reportados por listado: {pending.data.get('total', 'no reportado')}.")
    else:
        findings.append("No se probo conteo de pendientes por listado.")

    return ReportRow("Importacion local / Dataset Crudo", status, findings, "Bajo", "Importar solo manualmente; revisar pendientes antes de entrenamiento.")


def markdown_escape(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", "<br>")


def render_markdown_report(rows: list[ReportRow], summary: dict[str, Any]) -> str:
    lines = [
        "# QA flujo web AcusticaFauna - resultado",
        "",
        f"Generado: {datetime.now(timezone.utc).isoformat()}",
        "",
        READ_ONLY_NOTE,
        "",
        "## Resumen",
        "",
        f"- Backend: {summary.get('backend_status', 'unknown')}",
        f"- ML: {summary.get('ml_status', 'unknown')}",
        f"- Datasets encontrados: {summary.get('datasets_found', 0)}",
        f"- Dataset recomendado: {summary.get('recommended_dataset', 'no disponible')}",
        f"- Problemas criticos: {summary.get('critical_count', 0)}",
        "",
        "## Tabla",
        "",
        "| Seccion | Estado | Hallazgos | Riesgo | Accion recomendada |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        findings = "<br>".join(markdown_escape(item) for item in row.findings) or "-"
        lines.append(
            f"| {markdown_escape(row.section)} | {row.status} | {findings} | "
            f"{markdown_escape(row.risk)} | {markdown_escape(row.action)} |"
        )
    lines.append("")
    return "\n".join(lines)


def recommended_dataset(audits: list[DatasetAudit], species: str) -> str:
    candidates = [audit for audit in audits if audit.species == species] or audits
    if not candidates:
        return "no disponible"
    candidates = sorted(candidates, key=lambda audit: (len(audit.warnings), -audit.row_count, audit.species, audit.version))
    best = candidates[0]
    return f"{best.species}/{best.version}"


def print_console_summary(summary: dict[str, Any], rows: list[ReportRow]) -> None:
    critical = [row for row in rows if row.status == "Error"]
    next_actions = [row.action for row in rows if row.status in {"Error", "Advertencia"}][:5]
    print("Resumen QA AcusticaFauna")
    print(f"- Backend: {summary.get('backend_status', 'unknown')}")
    print(f"- ML: {summary.get('ml_status', 'unknown')}")
    print(f"- Datasets encontrados: {summary.get('datasets_found', 0)}")
    print(f"- Dataset recomendado para siguiente paso: {summary.get('recommended_dataset', 'no disponible')}")
    print(f"- Problemas criticos: {len(critical)}")
    for row in critical:
        print(f"  * {row.section}: {'; '.join(row.findings[:2])}")
    print("- Proximas acciones:")
    if next_actions:
        for action in next_actions:
            print(f"  * {action}")
    else:
        print("  * Continuar con revision manual de UI y preparar version de entrenamiento si aplica.")


def run_audit(args: argparse.Namespace) -> tuple[list[ReportRow], dict[str, Any]]:
    backend_root, project_root = discover_project_paths(Path.cwd())
    dataset_root = Path(args.dataset_root) if args.dataset_root else default_dataset_root(backend_root)
    if not dataset_root.is_absolute():
        dataset_root = (Path.cwd() / dataset_root).resolve()

    client = SafeHttpClient(args.base_url)
    openapi = load_openapi(client)

    rows: list[ReportRow] = []
    backend_row, backend_context = audit_backend(client)
    rows.append(backend_row)
    audio_lab_row, _audio_lab_context = audit_audio_lab(client, openapi)
    rows.append(audio_lab_row)
    datasets_row, dataset_audits = audit_datasets(dataset_root)
    rows.append(datasets_row)
    rows.append(audit_training(client, openapi, dataset_audits))
    rows.append(audit_ml_models(client, openapi))
    rows.append(audit_taxonomy(client, args.species))
    rows.append(audit_imports(client, openapi))

    summary = {
        "backend_status": "OK" if backend_context.get("backend_status") == "up" else "down",
        "ml_status": "OK" if backend_context.get("ml_status") == "up" else "down",
        "datasets_found": len(dataset_audits),
        "recommended_dataset": recommended_dataset(dataset_audits, args.species),
        "critical_count": sum(1 for row in rows if row.status == "Error"),
        "project_root": str(project_root),
        "backend_root": str(backend_root),
        "dataset_root": str(dataset_root),
        "dry_run": bool(args.dry_run),
    }

    if args.write_report:
        report_path = project_root / "docs" / "QA_FLUJO_WEB_ACUSTICAFAUNA_RESULTADO.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(render_markdown_report(rows, summary), encoding="utf-8")
        summary["report_path"] = str(report_path)

    return rows, summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Auditoria segura de flujo web AcusticaFauna.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="URL base del backend FastAPI.")
    parser.add_argument("--species", default="Pristimantis_simoterus", help="Especie objetivo para taxonomia/dataset.")
    parser.add_argument(
        "--dataset-root",
        default=None,
        help="Raiz de datasets AudioLab. Default: backend/storage/audio_lab/curated_datasets.",
    )
    parser.add_argument("--write-report", action="store_true", help="Escribe docs/QA_FLUJO_WEB_ACUSTICAFAUNA_RESULTADO.md.")
    parser.add_argument("--dry-run", action="store_true", help="Marca la auditoria como dry-run; no ejecuta acciones destructivas.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    rows, summary = run_audit(args)
    print_console_summary(summary, rows)
    if summary.get("report_path"):
        print(f"- Reporte escrito: {summary['report_path']}")
    else:
        print("- Reporte no escrito. Usa --write-report para generar docs/QA_FLUJO_WEB_ACUSTICAFAUNA_RESULTADO.md.")
    return 1 if summary.get("critical_count", 0) else 0


if __name__ == "__main__":
    sys.exit(main())
