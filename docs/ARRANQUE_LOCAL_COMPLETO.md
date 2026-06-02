# Arranque local completo de AcusticaFauna

Este documento describe el arranque local de AcusticaFauna en Windows usando
Git Bash. No requiere borrar datos, mover audios, entrenar modelos ni modificar
`dataset_curado`.

## Requisitos

- Windows con Git Bash.
- Python 3.11 recomendado para los entornos virtuales existentes.
- Node.js y npm.
- Backend con entorno virtual en `acusticafauna-General/acusticafauna-Back/backend/.venv-backend`.
- ML API con entorno virtual en `acusticafauna-ML/.venv-ml`.
- Puertos locales:
  - ML API: `http://127.0.0.1:8010`
  - Backend FastAPI: `http://127.0.0.1:8000`
  - Frontend Vite: `http://127.0.0.1:5173`

## Servicio ML encontrado

- Ruta: `F:/PROYECTO de cosa de sonido/acusticafauna-ML`
- Entrypoint: `ml_api/main.py`
- Objeto FastAPI: `ml_api.main:app`
- Entorno virtual: `.venv-ml`
- Requirements: `requirements-ml.txt`
- Puerto documentado y esperado por backend: `8010`
- Health endpoint: `GET /health`
- Docs OpenAPI: `http://127.0.0.1:8010/docs`

Variables ML relevantes:

```bash
ACUSTICAFAUNA_ML_ROOT=.
ACUSTICAFAUNA_MODELS_DIR=./models
ACUSTICAFAUNA_MANIFESTS_DIR=./manifests
ACUSTICAFAUNA_OUTPUTS_DIR=./outputs
ACUSTICAFAUNA_ML_RUNS_DIR=./ml_runs
ACUSTICAFAUNA_ML_UPLOAD_TTL_SECONDS=86400
ACUSTICAFAUNA_RESOURCE_PROFILE=auto
ACUSTICAFAUNA_MAX_CPU_THREADS=auto
ACUSTICAFAUNA_MAX_WORKERS=auto
ACUSTICAFAUNA_DEVICE=auto
```

Endpoints ML disponibles:

- `GET /health`
- `GET /system/hardware-profile`
- `GET /models`
- `GET /models/registry`
- `POST /models/{model_id}/promote`
- `POST /models/{model_id}/archive`
- `POST /models/{model_id}/reject`
- `PATCH /models/{model_id}/notes`
- `POST /predict/audio-path`
- `POST /identify/audio-path`
- `POST /predict/upload`
- `POST /spectrogram/audio-path`
- `GET /training/presets`
- `GET /training/manifests`
- `GET /training/manifest-summary`
- `GET /training/manifest-candidates`
- `POST /training/clean-manifest/dry-run`
- `POST /training/clean-manifest`
- `POST /training/specialized-manifest/dry-run`
- `POST /training/specialized-manifest`
- `POST /training/jobs`
- `GET /training/jobs`
- `GET /training/jobs/{job_id}`
- `GET /training/jobs/{job_id}/logs`
- `GET /training/jobs/{job_id}/artifacts/{filename}`
- `POST /training/jobs/{job_id}/cancel`
- `POST /training/jobs/{job_id}/evaluate`
- `POST /training/jobs/{job_id}/calibrate-threshold`
- `POST /training/jobs/{job_id}/register-model`

## Terminal 1: arrancar ML API

```bash
cd "F:/PROYECTO de cosa de sonido/acusticafauna-ML"
source .venv-ml/Scripts/activate
python -m uvicorn ml_api.main:app --host 127.0.0.1 --port 8010 --reload
```

Script equivalente:

```bash
cd "F:/PROYECTO de cosa de sonido"
bash scripts/dev/start_ml.sh
```

## Terminal 2: arrancar Backend FastAPI

El backend lee `ACUSTICAFAUNA_ML_API_URL` primero y luego `ML_API_BASE_URL`.
El valor correcto para conectar con la ML API local es `http://127.0.0.1:8010`.

```bash
cd "F:/PROYECTO de cosa de sonido/acusticafauna-General/acusticafauna-Back"
source backend/.venv-backend/Scripts/activate
export ACUSTICAFAUNA_ML_API_URL="http://127.0.0.1:8010"
export ML_API_BASE_URL="http://127.0.0.1:8010"
export ACUSTICAFAUNA_DATASET_DIR="F:/PROYECTO de cosa de sonido/dataset_curado"
export ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS="F:/PROYECTO de cosa de sonido/dataset_curado;F:/PROYECTO de cosa de sonido/dataset_ranas-20260512T141405Z-3-004;F:/PROYECTO de cosa de sonido/PROYECTOGIT/Proyecto_Ranas_Aves"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --app-dir backend
```

Script equivalente:

```bash
cd "F:/PROYECTO de cosa de sonido"
bash scripts/dev/start_backend.sh
```

## Terminal 3: arrancar Frontend Vite

```bash
cd "F:/PROYECTO de cosa de sonido/acusticafauna-General/acusticafauna-frontend"
npm run dev -- --host 127.0.0.1 --port 5173
```

Script equivalente:

```bash
cd "F:/PROYECTO de cosa de sonido"
bash scripts/dev/start_frontend.sh
```

## Terminal 4: correr QA automatico

El QA necesita el backend levantado en `http://127.0.0.1:8000`.

```bash
cd "F:/PROYECTO de cosa de sonido/acusticafauna-General/acusticafauna-Back"
source backend/.venv-backend/Scripts/activate
python scripts/qa_flow_acusticafauna.py --base-url http://127.0.0.1:8000 --species Pristimantis_simoterus --dataset-root "backend/storage/audio_lab/curated_datasets" --write-report
```

## Diagnostico rapido

```bash
curl -fsS http://127.0.0.1:8010/health
curl -fsS http://127.0.0.1:8010/models
curl -fsS http://127.0.0.1:8000/api/health
curl -fsS http://127.0.0.1:8000/api/health/full
curl -fsS http://127.0.0.1:5173
```

URLs utiles:

- Backend docs: `http://127.0.0.1:8000/docs`
- ML docs: `http://127.0.0.1:8010/docs`
- Frontend: `http://127.0.0.1:5173`

Script de chequeo:

```bash
cd "F:/PROYECTO de cosa de sonido"
bash scripts/dev/check_services.sh
```

## Conexion Backend a ML

- Configuracion backend: `backend/app/core/config.py`
- Valor por defecto actual: `http://127.0.0.1:8010`
- Variables aceptadas:
  - `ACUSTICAFAUNA_ML_API_URL`
  - `ML_API_BASE_URL`
- `GET /api/health/full` llama a `GET {ML_API_BASE_URL}/health`.
- Si ML esta caido, `/api/health/full` sigue respondiendo con
  `backend_status=up`, `ml_status=down` y detalle del error.
- Los endpoints bajo `/api/ml/*` dependen directamente del servicio ML y devuelven
  `503` si no esta activo.
- El laboratorio de audio puede llamar a ML para el detector rana/sapo cuando se
  habilita `run_detector`; si ML falla, la ruta registra el error y continua con
  el flujo que no depende de inferencia.

## Errores comunes

- `No module named uvicorn`: activaste la venv equivocada o faltan requirements.
  Usa `.venv-ml` para ML y `.venv-backend` para backend.
- `ERR_CONNECTION_REFUSED`: el servicio no esta levantado o usa otro puerto.
- Backend down: confirma `http://127.0.0.1:8000/api/health`.
- ML down: confirma `http://127.0.0.1:8010/health`.
- Puerto ocupado: cambia `--port` o cierra el proceso que ocupa `8000`, `8010`
  o `5173`.
- Python no esta en PATH: usa el ejecutable de la venv:
  `.venv-ml/Scripts/python.exe` o `backend/.venv-backend/Scripts/python.exe`.
- CORS: revisa `CORS_ORIGINS` y `ACUSTICAFAUNA_FRONTEND_URL` en el backend.
- `ML_API_BASE_URL` vacio: define `ACUSTICAFAUNA_ML_API_URL=http://127.0.0.1:8010`.
- `audio_path_not_allowed`: el archivo existe, pero esta fuera de las carpetas
  permitidas del backend. Configura `ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS` con
  rutas separadas por `;` o `,`. En este workspace local se recomienda:

```bash
ACUSTICAFAUNA_DATASET_DIR="F:/PROYECTO de cosa de sonido/dataset_curado"
ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS="F:/PROYECTO de cosa de sonido/dataset_curado;F:/PROYECTO de cosa de sonido/dataset_ranas-20260512T141405Z-3-004;F:/PROYECTO de cosa de sonido/PROYECTOGIT/Proyecto_Ranas_Aves"
```

## Que funciona sin ML

- Curacion manual de audio y anotaciones.
- Crear datasets curados desde el laboratorio.
- Importar negativos.
- QA de datasets y de endpoints que no requieren inferencia.
- Generacion local de espectrogramas del backend para segmentos curados, cuando
  sus dependencias Python estan instaladas.

## Que requiere ML

- Inferencias reales sobre audio.
- Detector rana/sapo por modelo.
- Identificacion por modelos registrados.
- Espectrogramas servidos por la ML API.
- Explorador y registro de modelos reales.
- Entrenamiento, evaluacion y comparacion de modelos ML.
