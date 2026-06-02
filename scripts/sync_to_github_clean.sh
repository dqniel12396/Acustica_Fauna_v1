#!/usr/bin/env bash
set -euo pipefail

SOURCE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_ROOT="${SOURCE_ROOT}/AcusticaFauna-GitHub"

if [ ! -d "$TARGET_ROOT" ]; then
  echo "ERROR: no existe la carpeta destino: $TARGET_ROOT"
  echo "Crea o clona AcusticaFauna-GitHub primero, luego vuelve a ejecutar este script."
  exit 1
fi

if [ "$SOURCE_ROOT" = "$TARGET_ROOT" ]; then
  echo "ERROR: SOURCE_ROOT y TARGET_ROOT son iguales; se cancela para evitar sobrescrituras."
  exit 1
fi

EXCLUDES=(
  "--exclude=./.git"
  "--exclude=./.codegraph"
  "--exclude=./AcusticaFauna-GitHub"
  "--exclude=./*.pdf"
  "--exclude=*.pdf"
  "--exclude=./Codigos para arrancaar las cosas.txt"
  "--exclude=./package-lock.json"
  "--exclude=./tools"
  "--exclude=./acusticafauna-ML/="
  "--exclude=./acusticafauna-General/acusticafauna-frontend/26.1.1"
  "--exclude=./acusticafauna-ML/manifests/clean"
  "--exclude=./node_modules"
  "--exclude=./*/node_modules"
  "--exclude=node_modules"
  "--exclude=./dist"
  "--exclude=./*/dist"
  "--exclude=dist"
  "--exclude=./dist-ssr"
  "--exclude=./*/dist-ssr"
  "--exclude=dist-ssr"
  "--exclude=./.venv"
  "--exclude=./.venv-*"
  "--exclude=./venv"
  "--exclude=./env"
  "--exclude=./*/.venv"
  "--exclude=./*/.venv-*"
  "--exclude=./*/venv"
  "--exclude=./*/env"
  "--exclude=.venv"
  "--exclude=.venv-*"
  "--exclude=venv"
  "--exclude=env"
  "--exclude=./data"
  "--exclude=./dataset_curado"
  "--exclude=dataset_curado"
  "--exclude=./dataset_ranas-*"
  "--exclude=./dataset_ranas*"
  "--exclude=./segmentos entrenamiento-*"
  "--exclude=./segmentos entrenamiento*"
  "--exclude=./wetransfer_*"
  "--exclude=./wetransfer*"
  "--exclude=./Articulos"
  "--exclude=./Birdnet"
  "--exclude=./ESC-50-master"
  "--exclude=./PROYECTOGIT"
  "--exclude=./pristimantis natalia artos"
  "--exclude=./pruebas de audio"
  "--exclude=./videos"
  "--exclude=./models"
  "--exclude=./*/models"
  "--exclude=models"
  "--exclude=./storage"
  "--exclude=./*/storage"
  "--exclude=storage"
  "--exclude=./outputs"
  "--exclude=./*/outputs"
  "--exclude=outputs"
  "--exclude=./ml_runs"
  "--exclude=./*/ml_runs"
  "--exclude=ml_runs"
  "--exclude=./tmp"
  "--exclude=./*/tmp"
  "--exclude=tmp"
  "--exclude=./.pytest_cache"
  "--exclude=./*/.pytest_cache"
  "--exclude=.pytest_cache"
  "--exclude=./__pycache__"
  "--exclude=./*/__pycache__"
  "--exclude=__pycache__"
  "--exclude=./*.tmp"
  "--exclude=*.tmp"
  "--exclude=./*.crdownload"
  "--exclude=*.crdownload"
  "--exclude=./*.aux"
  "--exclude=*.aux"
  "--exclude=./*.bbl"
  "--exclude=*.bbl"
  "--exclude=./*.bcf"
  "--exclude=*.bcf"
  "--exclude=./*.blg"
  "--exclude=*.blg"
  "--exclude=./*.fff"
  "--exclude=*.fff"
  "--exclude=./*.lof"
  "--exclude=*.lof"
  "--exclude=./*.lot"
  "--exclude=*.lot"
  "--exclude=./*.out"
  "--exclude=*.out"
  "--exclude=./*.toc"
  "--exclude=*.toc"
  "--exclude=./*.ttt"
  "--exclude=*.ttt"
  "--exclude=./*.log"
  "--exclude=*.log"
  "--exclude=./*.local"
  "--exclude=*.local"
  "--exclude=./.env"
  "--exclude=./.env.*"
  "--exclude=./*.wav"
  "--exclude=*.wav"
  "--exclude=./*.WAV"
  "--exclude=*.WAV"
  "--exclude=./*.flac"
  "--exclude=*.flac"
  "--exclude=./*.FLAC"
  "--exclude=*.FLAC"
  "--exclude=./*.mp3"
  "--exclude=*.mp3"
  "--exclude=./*.MP3"
  "--exclude=*.MP3"
  "--exclude=./*.ogg"
  "--exclude=*.ogg"
  "--exclude=./*.OGG"
  "--exclude=*.OGG"
  "--exclude=./*.m4a"
  "--exclude=*.m4a"
  "--exclude=./*.M4A"
  "--exclude=*.M4A"
  "--exclude=./*.model"
  "--exclude=*.model"
  "--exclude=./*.pt"
  "--exclude=*.pt"
  "--exclude=./*.pth"
  "--exclude=*.pth"
  "--exclude=./*.ckpt"
  "--exclude=*.ckpt"
  "--exclude=./*.onnx"
  "--exclude=*.onnx"
  "--exclude=./*.pkl"
  "--exclude=*.pkl"
  "--exclude=./.DS_Store"
  "--exclude=.DS_Store"
  "--exclude=./Thumbs.db"
  "--exclude=Thumbs.db"
)

echo "Origen:  $SOURCE_ROOT"
echo "Destino: $TARGET_ROOT"
echo
echo "Copiando archivos versionables. No se borrara nada en el origen; se limpiaran rutas prohibidas solo en el destino GitHub."

clean_target_path() {
  local relative="$1"
  local target="${TARGET_ROOT}/${relative}"
  case "$target" in
    "$TARGET_ROOT"/*)
      if [ -e "$target" ]; then
        echo "Limpiando del destino GitHub: $relative"
        rm -rf -- "$target"
      fi
      ;;
    *)
      echo "ERROR: ruta de limpieza fuera del destino: $target"
      exit 1
      ;;
  esac
}

TARGET_CLEAN_PATHS=(
  ".codegraph"
  ".pytest_cache"
  ".venv"
  ".venv-backend"
  ".venv-ml"
  "data"
  "dataset_curado"
  "dataset_ranas-20260512T141405Z-3-004"
  "dataset_ranas-20260512T141405Z-3-04"
  "pristimantis natalia artos"
  "PROYECTOGIT"
  "segmentos entrenamiento-20260420T144832Z-3-001"
  "storage"
  "outputs"
  "models"
  "wetransfer_20251213_180000-wav_2026-04-20_1448"
  "wetransfer_aparco-14-y-15-20260315t202226z-1-001-zip_2026-04-20_1436"
  "wetransfer_boapla_2026-04-20_1444"
  "wetransfer_prisim-14-wav_2026-04-20_1434"
  "wetransfer_prisim-40-wav_2026-05-18_2228"
  "acusticafauna-General/.codegraph"
  "acusticafauna-General/acusticafauna-Back/.pytest_cache"
  "acusticafauna-General/acusticafauna-Back/backend/.pytest_cache"
  "acusticafauna-General/acusticafauna-Back/backend/.venv-backend"
  "acusticafauna-General/acusticafauna-Back/backend/storage"
  "acusticafauna-General/acusticafauna-frontend/node_modules"
  "acusticafauna-General/acusticafauna-frontend/dist"
  "acusticafauna-ML/.venv-ml"
  "acusticafauna-ML/models"
  "acusticafauna-ML/outputs"
  "acusticafauna-ML/ml_runs"
)

for path in "${TARGET_CLEAN_PATHS[@]}"; do
  clean_target_path "$path"
done

find "$TARGET_ROOT" -type f \( \
  -iname "*.crdownload" -o \
  -iname "*.aux" -o \
  -iname "*.bbl" -o \
  -iname "*.bcf" -o \
  -iname "*.blg" -o \
  -iname "*.fff" -o \
  -iname "*.lof" -o \
  -iname "*.lot" -o \
  -iname "*.out" -o \
  -iname "*.toc" -o \
  -iname "*.ttt" \
\) -print -delete

if command -v tar >/dev/null 2>&1; then
  (
    cd "$SOURCE_ROOT"
    tar "${EXCLUDES[@]}" -cf - .
  ) | (
    cd "$TARGET_ROOT"
    tar -xf -
  )
elif command -v powershell.exe >/dev/null 2>&1; then
  SOURCE_ROOT_PS="$SOURCE_ROOT"
  TARGET_ROOT_PS="$TARGET_ROOT"
  if command -v cygpath >/dev/null 2>&1; then
    SOURCE_ROOT_PS="$(cygpath -w "$SOURCE_ROOT")"
    TARGET_ROOT_PS="$(cygpath -w "$TARGET_ROOT")"
  fi

  SYNC_SOURCE_ROOT="$SOURCE_ROOT_PS" SYNC_TARGET_ROOT="$TARGET_ROOT_PS" powershell.exe -NoProfile -ExecutionPolicy Bypass -Command '
    $ErrorActionPreference = "Stop"
    $source = $env:SYNC_SOURCE_ROOT
    $target = $env:SYNC_TARGET_ROOT
    $skipDirs = @(
      ".git", ".codegraph", "AcusticaFauna-GitHub", "tools", "node_modules", "dist", "dist-ssr",
      ".venv", ".venv-ml", "venv", "env",
      "dataset_curado", "Articulos", "Birdnet", "ESC-50-master",
      "PROYECTOGIT", "pristimantis natalia artos", "pruebas de audio", "videos", "models", "storage",
      "outputs", "ml_runs", "tmp", ".pytest_cache", "__pycache__"
    )
    $skipExts = @(
      ".tmp", ".crdownload", ".aux", ".bbl", ".bcf", ".blg", ".fff", ".lof", ".lot", ".out", ".toc", ".ttt",
      ".log", ".local", ".wav", ".flac", ".mp3", ".ogg", ".m4a",
      ".model", ".pt", ".pth", ".ckpt", ".onnx", ".pkl", ".pdf"
    )
    $skipFiles = @(".env", ".DS_Store", "Thumbs.db")
    $skipRelatives = @(
      "Codigos para arrancaar las cosas.txt",
      "package-lock.json",
      "data",
      "acusticafauna-ML\=",
      "acusticafauna-General\acusticafauna-frontend\26.1.1",
      "acusticafauna-ML\manifests\clean"
    )

    function Test-SkipDir([string] $name) {
      return (
        $name -in $skipDirs -or
        $name -like "dataset_ranas-*" -or
        $name -like "dataset_ranas*" -or
        $name -like "segmentos entrenamiento-*" -or
        $name -like "segmentos entrenamiento*" -or
        $name -like "wetransfer_*" -or
        $name -like "wetransfer*"
      )
    }

    function Copy-CleanTree([string] $current) {
      Get-ChildItem -LiteralPath $current -Force | ForEach-Object {
        $relative = [System.IO.Path]::GetRelativePath($source, $_.FullName)
        $destination = Join-Path $target $relative
        $name = $_.Name
        $relativeKey = $relative -replace "/", "\"

        if ($relativeKey -in $skipRelatives) { return }
        if ($skipRelatives | Where-Object { $relativeKey.StartsWith($_ + "\") }) { return }

        if ($_.PSIsContainer) {
          if (Test-SkipDir $name) { return }
          New-Item -ItemType Directory -Force -Path $destination | Out-Null
          Copy-CleanTree $_.FullName
          return
        }

        if ($name -in $skipFiles) { return }
        if ([System.IO.Path]::GetExtension($name).ToLowerInvariant() -in $skipExts) { return }
        if ($name -like ".env.*" -and $name -ne ".env.example") { return }

        $parent = Split-Path -Parent $destination
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
        Copy-Item -LiteralPath $_.FullName -Destination $destination -Force
      }
    }

    Copy-CleanTree $source
  '
else
  echo "ERROR: no se encontro tar ni powershell.exe en PATH."
  exit 1
fi

if [ -f "$SOURCE_ROOT/.env.example" ]; then
  cp "$SOURCE_ROOT/.env.example" "$TARGET_ROOT/.env.example"
fi

echo
echo "Ejecutando preflight en AcusticaFauna-GitHub..."
(
  cd "$TARGET_ROOT"
  if command -v python >/dev/null 2>&1; then
    python scripts/preflight_github.py
  elif command -v py >/dev/null 2>&1; then
    py scripts/preflight_github.py
  else
    echo "ERROR: no se encontro Python para ejecutar scripts/preflight_github.py"
    exit 1
  fi
)

echo
echo "Listo. Revisa y publica desde el destino con:"
echo "  cd \"$TARGET_ROOT\""
echo "  git status"
echo "  git add ."
echo "  git commit -m \"Sync clean release\""
echo "  git push"
