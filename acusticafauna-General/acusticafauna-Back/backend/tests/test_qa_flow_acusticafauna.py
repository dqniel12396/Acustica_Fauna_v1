import csv
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[2]))

from scripts.qa_flow_acusticafauna import (
    ReportRow,
    audit_dataset_dir,
    find_source_split_conflicts,
    parse_metadata_csv,
    render_markdown_report,
)


FIELDNAMES = [
    "clip_id",
    "split",
    "label",
    "review_status",
    "source_audio_path",
    "processed_clip_path",
]


def write_metadata(path: Path, rows: list[dict[str, str]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    return path


def test_parse_metadata_csv_reads_rows(tmp_path):
    metadata = write_metadata(
        tmp_path / "Pristimantis_simoterus" / "v0.1" / "metadata.csv",
        [
            {
                "clip_id": "clip-1",
                "split": "train",
                "label": "Pristimantis_simoterus",
                "review_status": "confirmed",
                "source_audio_path": "source-a.wav",
                "processed_clip_path": "clip-a.wav",
            }
        ],
    )

    rows = parse_metadata_csv(metadata)

    assert rows[0]["clip_id"] == "clip-1"
    assert rows[0]["label"] == "Pristimantis_simoterus"


def test_find_source_split_conflicts_detects_leakage():
    rows = [
        {"source_audio_path": "same.wav", "split": "train"},
        {"source_audio_path": "same.wav", "split": "validation"},
        {"source_audio_path": "other.wav", "split": "test"},
    ]

    conflicts = find_source_split_conflicts(rows)

    assert conflicts == {"same.wav": {"train", "validation"}}


def test_audit_dataset_without_negatives_warns(tmp_path):
    dataset = tmp_path / "Pristimantis_simoterus" / "v0.1"
    write_metadata(
        dataset / "metadata.csv",
        [
            {
                "clip_id": "clip-1",
                "split": "train",
                "label": "Pristimantis_simoterus",
                "review_status": "confirmed",
                "source_audio_path": "source-a.wav",
                "processed_clip_path": "clip-a.wav",
            },
            {
                "clip_id": "clip-2",
                "split": "validation",
                "label": "Pristimantis_simoterus",
                "review_status": "confirmed",
                "source_audio_path": "source-b.wav",
                "processed_clip_path": "clip-b.wav",
            },
            {
                "clip_id": "clip-3",
                "split": "test",
                "label": "Pristimantis_simoterus",
                "review_status": "confirmed",
                "source_audio_path": "source-c.wav",
                "processed_clip_path": "clip-c.wav",
            },
        ],
    )
    (dataset / "dataset_manifest.json").write_text("{}", encoding="utf-8")
    (dataset / "README.md").write_text("# Dataset", encoding="utf-8")

    audit = audit_dataset_dir(dataset)

    assert audit.counts["positives"] == 3
    assert audit.counts["negatives"] == 0
    assert "Dataset sin negativos." in audit.warnings


def test_audit_dataset_without_manifest_warns(tmp_path):
    dataset = tmp_path / "Pristimantis_simoterus" / "v0.1"
    write_metadata(
        dataset / "metadata.csv",
        [
            {
                "clip_id": "clip-1",
                "split": "train",
                "label": "Pristimantis_simoterus",
                "review_status": "confirmed",
                "source_audio_path": "source-a.wav",
                "processed_clip_path": "clip-a.wav",
            }
        ],
    )
    (dataset / "README.md").write_text("# Dataset", encoding="utf-8")

    audit = audit_dataset_dir(dataset)

    assert audit.has_manifest is False
    assert any("dataset_manifest.json" in warning for warning in audit.warnings)


def test_render_markdown_report_generates_table():
    rows = [
        ReportRow(
            section="Backend",
            status="OK",
            findings=["GET /api/health responde."],
            risk="Bajo",
            action="Continuar.",
        )
    ]

    markdown = render_markdown_report(
        rows,
        {
            "backend_status": "OK",
            "ml_status": "down",
            "datasets_found": 1,
            "recommended_dataset": "Pristimantis_simoterus/v0.1",
            "critical_count": 0,
        },
    )

    assert "| Seccion | Estado | Hallazgos | Riesgo | Accion recomendada |" in markdown
    assert "| Backend | OK | GET /api/health responde. | Bajo | Continuar. |" in markdown
