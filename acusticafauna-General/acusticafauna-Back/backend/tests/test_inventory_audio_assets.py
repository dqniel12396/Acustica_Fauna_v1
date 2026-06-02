import csv
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[2]))

from scripts.inventory_audio_assets import (
    build_inventory,
    infer_categories_from_text,
    render_markdown,
    scan_audio_assets,
)


def touch_audio(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"not-a-real-audio-header")
    return path


def write_metadata(path: Path, rows: list[dict[str, str]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "clip_id",
        "split",
        "label",
        "review_status",
        "source_audio_path",
        "processed_clip_path",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def test_classify_folder_by_names_and_paths():
    categories = infer_categories_from_text("negativos lluvia viento aves insectos otras_ranas")

    assert "negatives" in categories
    assert "hard_negatives" in categories
    assert "rain" in categories
    assert "wind" in categories
    assert "bird" in categories
    assert "insect" in categories


def test_detects_metadata_dataset_manifest_and_counts_audio(tmp_path):
    dataset = tmp_path / "audio_lab" / "curated_datasets" / "Pristimantis_simoterus" / "v0.1"
    touch_audio(dataset / "positives" / "clip.wav")
    write_metadata(
        dataset / "metadata.csv",
        [
            {
                "clip_id": "clip-1",
                "split": "train",
                "label": "Pristimantis_simoterus",
                "review_status": "confirmed",
                "source_audio_path": "source-1.wav",
                "processed_clip_path": "clip.wav",
            }
        ],
    )
    (dataset / "dataset_manifest.json").write_text("{}", encoding="utf-8")
    (dataset / "README.md").write_text("# Dataset", encoding="utf-8")

    assets, counts, _risks = scan_audio_assets(tmp_path)
    asset = next(item for item in assets if item.path == str(dataset))

    assert counts[".wav"] == 1
    assert asset.has_metadata is True
    assert asset.has_dataset_manifest is True
    assert asset.has_readme is True
    assert asset.audio_counts[".wav"] == 1


def test_ignores_node_modules_venv_and_git(tmp_path):
    touch_audio(tmp_path / "node_modules" / "pkg" / "ignored.wav")
    touch_audio(tmp_path / ".venv" / "ignored.wav")
    touch_audio(tmp_path / ".git" / "ignored.wav")
    touch_audio(tmp_path / "dataset_ranas" / "Boana_boans" / "kept.wav")

    assets, counts, _risks = scan_audio_assets(tmp_path)
    relatives = [Path(asset.path).relative_to(tmp_path) for asset in assets]

    assert counts[".wav"] == 1
    assert all("node_modules" not in relative.parts for relative in relatives)
    assert all(".venv" not in relative.parts for relative in relatives)
    assert all(".git" not in relative.parts for relative in relatives)


def test_marks_positive_dataset_with_zero_negatives_warning(tmp_path):
    dataset = tmp_path / "audio_lab" / "curated_datasets" / "Pristimantis_simoterus" / "v0.1"
    write_metadata(
        dataset / "metadata.csv",
        [
            {
                "clip_id": "clip-1",
                "split": "train",
                "label": "Pristimantis_simoterus",
                "review_status": "confirmed",
                "source_audio_path": "source-1.wav",
                "processed_clip_path": "clip.wav",
            }
        ],
    )
    (dataset / "dataset_manifest.json").write_text("{}", encoding="utf-8")
    (dataset / "README.md").write_text("# Dataset", encoding="utf-8")

    report = build_inventory(tmp_path, max_depth=None, include_storage=True, include_large_dirs=False, dry_run=True)
    asset = next(item for item in report.assets if item.path == str(dataset))

    assert any("sin negativos" in warning for warning in asset.warnings)


def test_generates_v02_plan_with_negatives_and_hard_negatives(tmp_path):
    touch_audio(tmp_path / "negatives_ruido_lluvia" / "n1.wav")
    touch_audio(tmp_path / "negatives_ruido_lluvia" / "n2.wav")
    touch_audio(tmp_path / "otras_ranas_aves_hard_negatives" / "h1.wav")
    touch_audio(tmp_path / "otras_ranas_aves_hard_negatives" / "h2.wav")
    touch_audio(tmp_path / "audio_lab" / "curated_datasets" / "Pristimantis_simoterus" / "v0.1" / "p1.wav")

    report = build_inventory(tmp_path, max_depth=None, include_storage=True, include_large_dirs=False, dry_run=True)

    assert report.plan_v02_real["version"] == "v0.2"
    assert report.plan_v02_real["negative_imports"]
    assert report.plan_v02_real["hard_negative_imports"]


def test_generates_valid_markdown(tmp_path):
    touch_audio(tmp_path / "negatives_ruido" / "n1.wav")
    report = build_inventory(tmp_path, max_depth=None, include_storage=True, include_large_dirs=False, dry_run=True)

    markdown = render_markdown(report)

    assert "# Inventario de audio assets AcusticaFauna" in markdown
    assert "## 11. Plan recomendado para v0.2_test" in markdown
    assert "| Ruta | Tipo | Audios | Categorias | Uso Pristimantis | Razon |" in markdown
