# Auditoria de rutas de audio

Fecha: 2026-06-01.

## Rutas permitidas recomendadas

Para este workspace local, configurar el backend con:

```env
ACUSTICAFAUNA_DATASET_DIR=F:/PROYECTO de cosa de sonido/dataset_curado
ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS=F:/PROYECTO de cosa de sonido/dataset_curado;F:/PROYECTO de cosa de sonido/dataset_ranas-20260512T141405Z-3-004;F:/PROYECTO de cosa de sonido/PROYECTOGIT/Proyecto_Ranas_Aves
```

`ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS` acepta separador `;` y tambien `,`. El
backend normaliza rutas Windows y bloquea archivos fuera de las raices
permitidas.

## Carpetas detectadas con audios

- `dataset_curado`: 16476 audios locales.
- `PROYECTOGIT`: 6289 audios locales.
- `ESC-50-master`: 2000 audios locales.
- `acusticafauna-General`: 1440 audios, principalmente derivados/storage local.
- `segmentos entrenamiento-20260420T144832Z-3-001`: 402 audios locales.
- `dataset_ranas-20260512T141405Z-3-004`: 372 audios locales.
- `wetransfer_20251213_180000-wav_2026-04-20_1448`: 330 audios locales.
- `wetransfer_aparco-14-y-15-20260315t202226z-1-001-zip_2026-04-20_1436`: 198 audios locales.
- `pristimantis natalia artos`: 185 audios locales.
- `wetransfer_boapla_2026-04-20_1444`: 155 audios locales.
- `wetransfer_prisim-40-wav_2026-05-18_2228`: 89 audios locales.
- `wetransfer_prisim-14-wav_2026-04-20_1434`: 40 audios locales.
- `acusticafauna-ML`: 23 audios locales/derivados.
- `Birdnet`: 12 audios locales.
- `prueba de Pristimantis simoterus`: 10 audios locales.
- `pruebas de audio`: 3 audios locales.

## Carpetas excluidas de Git

La raiz `.gitignore`, `scripts/sync_to_github_clean.sh` y
`scripts/preflight_github.py` excluyen audios y carpetas pesadas: `*.wav`,
`*.WAV`, `*.flac`, `*.FLAC`, `*.mp3`, `*.MP3`, `*.ogg`, `*.OGG`, `*.m4a`,
`*.M4A`, `dataset_curado/`, `dataset_ranas*/`, `wetransfer*/`,
`segmentos entrenamiento*/`, `pristimantis natalia artos/`, `storage/`,
`outputs/`, `models/`, `node_modules/`, `.venv*/`, `.env` y `.codegraph/`.

## Warnings aceptables

- Rutas absolutas en documentacion local cuando aparecen como ejemplos marcados.
- Rutas absolutas en reportes de diagnostico del workspace local.
- Rutas historicas en manifests o base de datos, siempre que la UI muestre
  diagnostico y el backend valide allowed roots antes de servir archivos.

## Warnings a corregir despues

- Manifests versionables con rutas absolutas no marcadas como historicas.
- Codigo frontend/backend con rutas absolutas embebidas fuera de ejemplos o tests.
- Documentos duplicados que usen rutas locales sin indicar que son ejemplos.

## Arrancar backend con allowed roots

Git Bash:

```bash
cd "F:/PROYECTO de cosa de sonido/acusticafauna-General/acusticafauna-Back"
source backend/.venv-backend/Scripts/activate
export ACUSTICAFAUNA_DATASET_DIR="F:/PROYECTO de cosa de sonido/dataset_curado"
export ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS="F:/PROYECTO de cosa de sonido/dataset_curado;F:/PROYECTO de cosa de sonido/dataset_ranas-20260512T141405Z-3-004;F:/PROYECTO de cosa de sonido/PROYECTOGIT/Proyecto_Ranas_Aves"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --app-dir backend
```

## Limpiar copia GitHub si entraron audios

Estos comandos solo aplican a la copia `AcusticaFauna-GitHub`, no al origen real:

```bash
cd "F:/PROYECTO de cosa de sonido"
rm -rf "AcusticaFauna-GitHub/pristimantis natalia artos"
rm -rf "AcusticaFauna-GitHub/dataset_curado" "AcusticaFauna-GitHub/dataset_ranas-20260512T141405Z-3-004"
rm -rf "AcusticaFauna-GitHub/wetransfer_20251213_180000-wav_2026-04-20_1448"
rm -rf "AcusticaFauna-GitHub/segmentos entrenamiento-20260420T144832Z-3-001"
bash scripts/sync_to_github_clean.sh
```
