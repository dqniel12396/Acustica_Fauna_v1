import importlib.util
import sys
from pathlib import Path


def load_preflight_module():
    repo_root = Path(__file__).resolve().parents[1]
    scripts_dir = repo_root / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    spec = importlib.util.spec_from_file_location("preflight_github_under_test", scripts_dir / "preflight_github.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_preflight_detects_audio_inside_clean_repo(tmp_path, monkeypatch, capsys):
    preflight = load_preflight_module()
    monkeypatch.setattr(preflight, "REPO_ROOT", tmp_path)
    audio = tmp_path / "unexpected.WAV"
    audio.write_bytes(b"RIFF")

    result = preflight.scan()

    output = capsys.readouterr().out
    assert result == 1
    assert "audio dentro del repo" in output


def test_preflight_skips_forbidden_audio_folders(tmp_path, monkeypatch, capsys):
    preflight = load_preflight_module()
    monkeypatch.setattr(preflight, "REPO_ROOT", tmp_path)
    raw_folder = tmp_path / "pristimantis natalia artos"
    raw_folder.mkdir()
    (raw_folder / "raw.wav").write_bytes(b"RIFF")
    (tmp_path / "README.md").write_text("# ok\n", encoding="utf-8")

    result = preflight.scan()

    output = capsys.readouterr().out
    assert result == 0
    assert "preflight sin errores criticos" in output
