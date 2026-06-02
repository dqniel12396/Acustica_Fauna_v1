# QA flujo web AcusticaFauna - resultado

Generado: 2026-06-01T02:46:37.269227+00:00

Modo seguro: este script no borra, no mueve audios, no entrena modelos, no promueve modelos y no modifica anotaciones ni datasets.

## Resumen

- Backend: OK
- ML: down
- Datasets encontrados: 1
- Dataset recomendado: Pristimantis_simoterus/v0.1
- Problemas criticos: 0

## Tabla

| Seccion | Estado | Hallazgos | Riesgo | Accion recomendada |
|---|---|---|---|---|
| Backend | Advertencia | GET /api/health responde.<br>GET /api/health/full responde; ML=down; ML_API_BASE_URL=http://127.0.0.1:8010.<br>allowed_audio_roots=7. | Medio | Trabajar en modo backend/DSP; levantar ML antes de prediccion, modelos o entrenamiento ML. |
| AudioLab | OK | Listado folder-batch OK: 10 jobs visibles.<br>Outputs del ultimo job (b660d44c-f357-40a6-9268-a01e47350dc6) OK: 50.<br>Annotations OK para job_id=b660d44c-f357-40a6-9268-a01e47350dc6.<br>GET annotations: implementado (no ejecutado si escribe).<br>POST bulk annotations: implementado (no ejecutado si escribe).<br>POST undo last bulk: implementado (no ejecutado si escribe).<br>POST clean-manifest dry-run: implementado (no ejecutado si escribe). | Bajo | Revisar outputs del ultimo job y anotar candidatos antes de crear dataset. |
| Datasets curados | Advertencia | Datasets encontrados: 1.<br>Pristimantis_simoterus/v0.1: rows=51, pos=51, neg=0, hard_neg=0, cont=0, unsure=0; splits=test=5, train=34, validation=12.<br>Pristimantis_simoterus/v0.1: Dataset sin negativos.<br>Pristimantis_simoterus/v0.1: Dataset sin hard negatives. | Medio | Completar metadata/manifest/README, splits y negativos antes de pasar a entrenamiento. |
| Entrenamiento | OK | Entrenamiento ve 1 datasets AudioLab.<br>Versiones entrenables registradas: 7. | Bajo | Crear version solo manualmente desde UI/API cuando el dataset este completo. |
| Modelos ML | Advertencia | No se pudo listar registry: {"detail":"El servicio ML no esta activo. Inicialo desde acusticafauna-ML para usar prediccion."}. | Medio | Levantar ML API antes de administrar modelos; no promover ni archivar desde QA. |
| Taxonomia | Advertencia | Pristimantis_simoterus no existe en taxonomia. | Medio | Crear o sugerir taxonomia desde dataset antes de entrenamiento. |
| Importacion local / Dataset Crudo | OK | POST /api/imports/local: implementado.<br>POST /api/imports/local-advanced: implementado.<br>GET /api/curated-dataset/stats: implementado.<br>GET /api/curated-dataset/segments: implementado.<br>Segmentos importados reportados: 16476.<br>Pendientes reportados por listado: 0. | Bajo | Importar solo manualmente; revisar pendientes antes de entrenamiento. |
