# Diagnostico de arranque local

Fecha de auditoria: 2026-05-31, hora local America/Bogota.

## Resumen

- Servicio ML encontrado: si.
- Ruta ML: `F:/PROYECTO de cosa de sonido/acusticafauna-ML`
- Comando recomendado ML:

```bash
cd "F:/PROYECTO de cosa de sonido/acusticafauna-ML"
source .venv-ml/Scripts/activate
python -m uvicorn ml_api.main:app --host 127.0.0.1 --port 8010 --reload
```

- Backend encontrado: si.
- Ruta backend: `F:/PROYECTO de cosa de sonido/acusticafauna-General/acusticafauna-Back`
- Comando recomendado backend:

```bash
cd "F:/PROYECTO de cosa de sonido/acusticafauna-General/acusticafauna-Back"
source backend/.venv-backend/Scripts/activate
export ACUSTICAFAUNA_ML_API_URL="http://127.0.0.1:8010"
export ML_API_BASE_URL="http://127.0.0.1:8010"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --app-dir backend
```

- Frontend encontrado: si.
- Ruta frontend: `F:/PROYECTO de cosa de sonido/acusticafauna-General/acusticafauna-frontend`
- Comando recomendado frontend:

```bash
cd "F:/PROYECTO de cosa de sonido/acusticafauna-General/acusticafauna-frontend"
npm run dev -- --host 127.0.0.1 --port 5173
```

## Variables necesarias

Backend:

```bash
ACUSTICAFAUNA_ML_API_URL=http://127.0.0.1:8010
ML_API_BASE_URL=http://127.0.0.1:8010
ACUSTICAFAUNA_FRONTEND_URL=http://localhost:5173
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ACUSTICAFAUNA_STORAGE_DIR=./storage
ACUSTICAFAUNA_DATASET_DIR=../../../data/dataset_curado
ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS=F:/PROYECTO de cosa de sonido/dataset_curado;F:/PROYECTO de cosa de sonido/dataset_ranas-20260512T141405Z-3-004;F:/PROYECTO de cosa de sonido/PROYECTOGIT/Proyecto_Ranas_Aves
```

ML:

```bash
ACUSTICAFAUNA_ML_ROOT=.
ACUSTICAFAUNA_MODELS_DIR=./models
ACUSTICAFAUNA_MANIFESTS_DIR=./manifests
ACUSTICAFAUNA_OUTPUTS_DIR=./outputs
ACUSTICAFAUNA_ML_RUNS_DIR=./ml_runs
```

## Health endpoints

- Backend simple: `GET http://127.0.0.1:8000/api/health`
- Backend completo: `GET http://127.0.0.1:8000/api/health/full`
- Backend proxy ML: `GET http://127.0.0.1:8000/api/ml/health`
- ML directo: `GET http://127.0.0.1:8010/health`
- ML modelos: `GET http://127.0.0.1:8010/models`
- Frontend: `GET http://127.0.0.1:5173`

## Estado observado durante auditoria

- `GET http://127.0.0.1:8000/api/health/full` respondio correctamente.
- El backend reporto `backend_status=up`.
- El backend reporto `ml_status=down`.
- `ml_api_base_url` reportado por backend: `http://127.0.0.1:8010`.
- `GET http://127.0.0.1:8010/health` no respondio dentro del timeout corto.
- `GET http://127.0.0.1:5173` no respondio dentro del timeout corto.

## Validacion ejecutada

- Sintaxis Bash de scripts/dev: OK usando `C:/Program Files/Git/bin/bash.exe -n`.
- Import de ML API en `.venv-ml`: OK. App detectada: `AcusticaFauna ML API`.
- Backend pytest: OK, `87 passed, 2 warnings`.
- Frontend test Node: OK, `audioLabFolderBatchCalibration.test.js passed`.
- Frontend build: OK. Vite emitio advertencias no bloqueantes sobre chunk grande y opcion `esbuild` de `vite:react-swc`.
- QA automatico: OK sin problemas criticos. Resultado: backend OK, ML down, 1 dataset encontrado, recomendado `Pristimantis_simoterus/v0.1`.
- `scripts/dev/check_services.sh`: funciona y reporto 2 servicios caidos en el estado actual: ML `8010` y frontend `5173`.

## Problemas encontrados

- CodeGraph no esta inicializado en esta copia del workspace, por lo que la
  auditoria uso busqueda textual y lectura directa.
- El backend esta configurado correctamente para apuntar al puerto `8010`, pero
  la ML API no estaba disponible durante el chequeo.
- El frontend no estaba disponible durante el chequeo.
- Para reproducir audios fuente locales fuera de `dataset_curado`, el backend
  debe arrancar con `ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS`. La variable acepta
  rutas separadas por `;` o `,` y se valida antes de servir archivos.

## Proximos pasos

1. Arrancar ML con `bash scripts/dev/start_ml.sh`.
2. Confirmar `curl -fsS http://127.0.0.1:8010/health`.
3. Arrancar backend con `bash scripts/dev/start_backend.sh`.
4. Confirmar `curl -fsS http://127.0.0.1:8000/api/health/full`.
5. Arrancar frontend con `bash scripts/dev/start_frontend.sh`.
6. Correr `bash scripts/dev/check_services.sh`.
7. Correr QA automatico si el backend esta activo.
