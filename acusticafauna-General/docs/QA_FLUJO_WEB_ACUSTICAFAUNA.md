# QA flujo web AcusticaFauna

Auditoria de flujo de la web actual. Alcance: navegacion, claridad, dependencias y riesgos. No modifica audios originales, no borra datasets existentes, no toca `dataset_curado` y no entrena modelos.

## Auditoria automatica segura

El script principal es:

```powershell
cd "F:\PROYECTO de cosa de sonido\acusticafauna-General\acusticafauna-Back"
python scripts\qa_flow_acusticafauna.py --base-url http://127.0.0.1:8000 --species Pristimantis_simoterus --write-report --dry-run
```

Tambien puede ejecutarse desde `acusticafauna-General`; si el dataset no esta en la ruta por defecto, usar:

```powershell
python acusticafauna-Back\scripts\qa_flow_acusticafauna.py --dataset-root acusticafauna-Back\backend\storage\audio_lab\curated_datasets --write-report --dry-run
```

El reporte se escribe en `docs/QA_FLUJO_WEB_ACUSTICAFAUNA_RESULTADO.md` solo cuando se pasa `--write-report`. Sin ese flag imprime el resumen en consola y no escribe archivos. El script es de solo lectura para datos: no borra, no mueve audios, no entrena, no promueve modelos, no archiva modelos, no modifica anotaciones y no sobrescribe datasets.

Flags disponibles:

- `--base-url http://127.0.0.1:8000`: backend FastAPI a revisar.
- `--species Pristimantis_simoterus`: especie objetivo para taxonomia y dataset recomendado.
- `--dataset-root backend/storage/audio_lab/curated_datasets`: raiz de datasets creados por AudioLab.
- `--write-report`: genera `docs/QA_FLUJO_WEB_ACUSTICAFAUNA_RESULTADO.md`.
- `--dry-run`: documenta la corrida como dry-run; las acciones de escritura siguen sin ejecutarse.

## Como levantar backend

Desde `acusticafauna-General/acusticafauna-Back/backend`:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Si usas los scripts del proyecto, tambien puedes ejecutar `scripts\start_backend.ps1` desde la raiz del workspace.

## Como levantar frontend

Desde `acusticafauna-General/acusticafauna-frontend`:

```powershell
npm install
npm run dev
```

Abrir la URL que imprima Vite, normalmente `http://localhost:5173`. En Configuracion ya existe diagnostico backend/ML; para el diagnostico completo, ejecutar el script QA desde terminal.

## Que revisar manualmente

- Dashboard, Eventos y Sesiones cargan sin errores de conexion.
- Laboratorio de audio lista jobs, outputs, anotaciones y estados de lote.
- Crear dataset desde revisados aparece solo como accion explicita y no se dispara desde QA.
- Entrenamiento ve los datasets de AudioLab en el selector.
- Modelos ML muestra registry solo si ML esta activo; no promover ni archivar durante QA.
- Taxonomia contiene la especie objetivo y su bandera `use_for_training` es coherente.
- Importacion local y Dataset Crudo diferencian material historico/importado de datasets nuevos de AudioLab.

## Interpretar estados

- `OK`: endpoint, ruta o dataset disponible y sin hallazgos bloqueantes.
- `Advertencia`: funciona parcialmente o falta calidad de datos, por ejemplo ML caido, 0 negativos o splits incompletos.
- `Error`: bloquea el flujo principal, por ejemplo backend caido o `dataset-root` inexistente.
- `No implementado`: el endpoint no aparece en OpenAPI.
- `No probado`: no se pudo confirmar porque backend/OpenAPI no respondio o no habia datos suficientes.

## Si ML esta caido

`/api/health/full` debe responder aunque ML no este disponible. Con ML caido se puede revisar backend, rutas, Dataset Crudo, AudioLab DSP y datasets locales, pero deben considerarse no disponibles prediccion ML, espectrogramas ML, manifests ML, entrenamiento ML y registry de modelos. Levantar `acusticafauna-ML` antes de probar esas secciones.

## Si un dataset tiene 0 negativos

No entrenar. Primero agregar negativos o hard negatives revisados, idealmente desde AudioLab con "Importar negativos" o desde un flujo curado equivalente. Volver a correr:

```powershell
python scripts\qa_flow_acusticafauna.py --write-report --dry-run
```

El reporte debe dejar de marcar `Dataset sin negativos` antes de pasar a una version entrenable.

## Si Entrenamiento no ve datasets de AudioLab

Verificar que el dataset este dentro de `backend/storage/audio_lab/curated_datasets/<species>/<version>/` y que tenga `metadata.csv`, `dataset_manifest.json` y `README.md`. Luego revisar que `GET /api/training-datasets/audio-lab-curated` responda y liste la misma pareja `species/version`. Si el filesystem tiene el dataset pero el endpoint no lo muestra, revisar `settings.STORAGE_DIR` y la ruta configurada por el backend.

## Si un audio existe pero no reproduce

El backend solo sirve audios dentro de rutas permitidas. En Dataset Crudo y
Laboratorio de audio, `Diagnosticar ruta` debe mostrar ruta, allowed roots,
estado `exists/allowed`, sugerencia `.env` y botones para copiar la ruta o la
linea `.env`.

Ejemplo local:

```env
ACUSTICAFAUNA_DATASET_DIR=F:/PROYECTO de cosa de sonido/dataset_curado
ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS=F:/PROYECTO de cosa de sonido/dataset_curado;F:/PROYECTO de cosa de sonido/dataset_ranas-20260512T141405Z-3-004;F:/PROYECTO de cosa de sonido/PROYECTOGIT/Proyecto_Ranas_Aves
```

`ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS` acepta `;` y `,` como separadores. No se
deben copiar audios al repo para resolver el problema; se autoriza la carpeta
real en `.env`.

## Flujo principal esperado

Configuracion -> Laboratorio de audio -> Procesamiento masivo -> Resultados y curacion -> Crear dataset desde revisados -> Importar negativos existentes -> Entrenamiento -> Modelos ML -> Auditoria feedback

## Hallazgos globales

- La app ya separa mejor flujo principal, importacion externa, historico, avanzado y configuracion mediante badges en el encabezado.
- El panel global Estado del sistema ayuda a evitar errores opacos tipo `ERR_CONNECTION_REFUSED`.
- La duplicidad mas riesgosa sigue siendo conceptual: Dataset Crudo muestra material importado/historico; AudioLab crea nuevos clips/datasets desde audios locales; Entrenamiento versiona reglas auditables. Esta diferencia debe mantenerse visible.
- Acciones que escriben archivos o cambian estado deben conservar confirmacion: borrar derivados, archivar/promover modelos, iniciar entrenamiento, sobrescribir manifests, bloquear/archive de datasets.
- Si backend cae, deben considerarse no disponibles todas las secciones con llamadas `/api/*`.
- Si ML cae, deben deshabilitarse o bloquearse acciones de prediccion, manifests ML, entrenamiento ML, registry de modelos, espectrogramas ML y promocion/archivo de modelos.

## Dashboard

1. Objetivo: resumen general de eventos importados, sesiones recientes y estado operativo.
2. Entrada esperada: datos ya importados en backend local.
3. Salida esperada: metricas y accesos rapidos a eventos/sesiones.
4. Botones principales: enlaces a detalle de eventos.
5. Siguiente paso recomendado: ir a Importacion local si no hay datos, o a Eventos si hay detecciones.
6. Errores de flujo: si backend cae queda sin resumen; debe apoyarse en Estado del sistema.
7. Textos confusos: "Importados al PC" puede confundirse con audios copiados; significa registros consolidados localmente.
8. Acciones peligrosas: ninguna.
9. Depende de backend: si, `fetchEvents`, `fetchImportSessions`.
10. Depende de ML: no directo.
11. Deshabilitar si backend/ML cae: enlaces pueden quedar activos, pero la carga debe mostrar error claro si backend cae.

## Eventos

1. Objetivo: listar detecciones importadas y revisar estado de importacion.
2. Entrada esperada: sesiones/eventos importados desde BirdNET/CSV u otros resultados.
3. Salida esperada: tabla filtrable y acceso al detalle de evento.
4. Botones principales: Recargar, filtros, Ver detalle.
5. Siguiente paso recomendado: abrir detalle, diagnosticar audio si no reproduce, luego usar Dataset Crudo/Auditoria segun corresponda.
6. Errores de flujo: eventos no equivalen a dataset listo para entrenar.
7. Textos confusos: "Eventos reales" puede sonar validado por humano; mejor interpretarlo como registros reales en backend.
8. Acciones peligrosas: ninguna.
9. Depende de backend: si, `/events`.
10. Depende de ML: no directo.
11. Deshabilitar si backend/ML cae: Recargar y detalle requieren backend; ML no aplica.

## Dataset Crudo

1. Objetivo: revisar segmentos importados o historicos desde `dataset_curado`/manifests externos.
2. Entrada esperada: dataset importado, segmentos con metadata y rutas de audio autorizadas.
3. Salida esperada: revisiones humanas, diagnostico de rutas, espectrogramas de inspeccion.
4. Botones principales: Importar manifest, Recargar, Diagnosticar ruta, Confirmar como gold, Marcar incierto, Excluir, Corregir etiqueta, generar/guardar/borrar espectrogramas.
5. Siguiente paso recomendado: revisar segmentos pendientes antes de usarlos para entrenamiento.
6. Errores de flujo: usarlo como si fuera dataset entrenable automatico. Ya hay aviso diferenciando AudioLab/Entrenamiento.
7. Textos confusos: "Dataset Curado" historico podia sugerir listo para entrenamiento; se ajusto a Dataset Crudo/importado.
8. Acciones peligrosas: borrar previsualizaciones/espectrogramas confirmados requiere confirmacion; importar manifest escribe registros en DB.
9. Depende de backend: si, curated dataset, media, spectrograms, debug routes.
10. Depende de ML: no directo para revision basica.
11. Deshabilitar si backend/ML cae: todas las acciones de carga/revision/espectrograma si backend cae; ML no aplica.

## Laboratorio de audio

1. Objetivo: flujo principal para nuevos audios locales: calibrar, procesar carpetas, revisar candidatos y crear datasets.
2. Entrada esperada: ruta local de carpeta, parametros/calibracion, modelos opcionales, anotaciones humanas.
3. Salida esperada: derivados en `backend/storage/audio_lab`, anotaciones, dataset versionado desde revisados, metadata/manifest.
4. Botones principales: Reintentar conexion ML, Escanear carpeta, Crear job, Pausar/Reanudar/Cancelar, Exportar manifest, confirmar/excluir/marcar candidatos, Crear dataset desde revisados, Importar negativos.
5. Siguiente paso recomendado: sin job procesar/calibrar; con resultados revisar; con confirmados crear dataset; con dataset sin negativos importar negativos; con dataset completo abrir Entrenamiento.
6. Errores de flujo: confundir procesamiento con entrenamiento; confundir outputs historicos con carpeta actual.
7. Textos confusos: debe sostenerse el aviso "flujo principal para nuevos audios locales".
8. Acciones peligrosas: cancelar job, acciones masivas, limpiar derivados de prueba, borrar outputs/uploads derivados, crear dataset, importar negativos. Ya piden confirmacion en las rutas mas sensibles.
9. Depende de backend: si, AudioLab completo, media, jobs, annotations, datasets.
10. Depende de ML: prediccion, modelos, espectrogramas ML; DSP puede operar parcialmente sin ML.
11. Deshabilitar si backend/ML cae: si backend cae todo AudioLab; si ML cae prediccion/modelos/espectrograma ML y detector rana/sapo, pero no necesariamente escaneo/calibracion DSP.

## Auditoria Feedback

1. Objetivo: revisar correcciones, falsos positivos/negativos y hard negatives para retroalimentar datasets, manifests y modelos futuros.
2. Entrada esperada: anotaciones/feedback acumulado desde AudioLab y manifests base.
3. Salida esperada: resumen de feedback, conflictos, manifests limpios, jobs ML si se decide entrenar.
4. Botones principales: Reintentar conexion ML, filtrar/recargar, dry-run, crear manifest, iniciar entrenamiento, evaluar, calibrar threshold, registrar/promover modelo.
5. Siguiente paso recomendado: usar despues de tener revisiones suficientes; primero dry-run, luego manifest, luego entrenamiento solo si procede.
6. Errores de flujo: mezcla auditoria y entrenamiento en una misma pagina; requiere copy constante de que entrenar es una accion explicita.
7. Textos confusos: "Preparar nuevo modelo ML" puede sonar a entrenamiento inmediato; dry-run obligatorio lo mitiga.
8. Acciones peligrosas: crear/sobrescribir manifests, iniciar entrenamiento, cancelar jobs, registrar/promover modelos. Requieren confirmacion.
9. Depende de backend: si, feedback audit y proxy ML.
10. Depende de ML: si para manifests ML, jobs, modelos, evaluacion y promocion.
11. Deshabilitar si backend/ML cae: todo si backend cae; si ML cae, deshabilitar constructor ML, entrenamiento, job logs, evaluar, calibrar, registrar/promover.

## Explorador ML

1. Objetivo: flujo avanzado para inspeccionar manifests y preparar manifests especializados.
2. Entrada esperada: CSV existente en `acusticafauna-ML/manifests`.
3. Salida esperada: dry-run y nuevo manifest especializado; no entrenamiento automatico.
4. Botones principales: Actualizar/resumen, Buscar candidatos, seleccionar clases, Dry-run, Crear manifest, Crear con sufijo.
5. Siguiente paso recomendado: revisar candidatos, ejecutar dry-run y solo luego crear manifest; despues ir a Entrenamiento/Auditoria feedback.
6. Errores de flujo: usarlo antes de tener dataset base confiable; creer que crea un modelo.
7. Textos confusos: debe mantenerse marcado como Avanzado.
8. Acciones peligrosas: crear manifest nuevo o con sufijo; sobrescritura no debe ser silenciosa.
9. Depende de backend: si, proxy `/ml/*`.
10. Depende de ML: si, manifests y resumen/candidatos.
11. Deshabilitar si backend/ML cae: todas las acciones principales.

## Modelos ML

1. Objetivo: administrar modelos activos, experimentales, archivados y descartados.
2. Entrada esperada: registry de modelos expuesto por ML API via backend.
3. Salida esperada: notas, archivo/rechazo/promocion de modelos.
4. Botones principales: Actualizar, Comparar modelos, Abrir en laboratorio, Promover a activo, Archivar, Marcar como descartado, Guardar notas.
5. Siguiente paso recomendado: comparar modelos antes de promover uno como activo.
6. Errores de flujo: pensar que esta pagina entrena modelos; se ajusto el texto para aclarar que no entrena.
7. Textos confusos: "Promover" es operacionalmente fuerte; debe conservar warnings de rendimiento.
8. Acciones peligrosas: promover activo, archivar, rechazar. Promover modelos no confiables pide confirmacion fuerte.
9. Depende de backend: si, proxy `/ml/models/registry`.
10. Depende de ML: si.
11. Deshabilitar si backend/ML cae: cargar registry, editar notas, archivar/rechazar/promover y abrir modelo en laboratorio si requiere ML.

## Taxonomia

1. Objetivo: administrar especies, etiquetas, alias, entrenabilidad y revision taxonomica.
2. Entrada esperada: etiquetas vistas en datasets/segmentos y aliases iniciales.
3. Salida esperada: taxonomia normalizada y banderas `use_for_training`/`needs_review`.
4. Botones principales: Sugerir desde dataset, Recargar, Crear alias, Editar, Entrenable/No entrenar, Requiere revision, Ejemplos, Desactivar, Fusionar.
5. Siguiente paso recomendado: marcar entrenables antes de crear datasets/versiones ML.
6. Errores de flujo: cambiar entrenabilidad sin revisar ejemplos suficientes.
7. Textos confusos: "Entrenable" debe entenderse como permiso de uso, no como entrenamiento inmediato.
8. Acciones peligrosas: desactivar, fusionar, cambiar entrenabilidad; deben requerir confirmacion si afectan muchas filas.
9. Depende de backend: si, taxonomy endpoints.
10. Depende de ML: no directo.
11. Deshabilitar si backend/ML cae: todas las escrituras y ejemplos si backend cae; ML no aplica.

## Entrenamiento

1. Objetivo: crear versiones auditables de dataset para entrenamiento futuro.
2. Entrada esperada: dataset curado/crudo revisado o dataset versionado desde AudioLab.
3. Salida esperada: version de dataset, build auditado, CSV completo/solo incluidos, stats y warnings.
4. Botones principales: seleccionar dataset AudioLab, aplicar presets, Crear version, Construir dataset, CSV completo, CSV incluidos, Lock, Archive.
5. Siguiente paso recomendado: crear version entrenable desde dataset curado; no entrenar si hay pocos positivos/negativos.
6. Errores de flujo: pensar que "Construir dataset" entrena modelo; no lo hace.
7. Textos confusos: "Entrenamiento" como nombre de seccion puede sonar a entrenar; el texto ya aclara que no entrena.
8. Acciones peligrosas: lock/archive version, construir/reconstruir version; no borra audios pero cambia estado.
9. Depende de backend: si, training dataset endpoints y listado AudioLab.
10. Depende de ML: no directo para versionar dataset.
11. Deshabilitar si backend/ML cae: todo si backend cae; ML no aplica hasta pasar a Explorador/Auditoria/Modelos.

## Sesiones de analisis

1. Objetivo: listar lotes importados y su resumen.
2. Entrada esperada: sesiones creadas por Importacion local.
3. Salida esperada: tabla de sesiones con conteos.
4. Botones principales: Recargar.
5. Siguiente paso recomendado: abrir Eventos o Dataset Crudo segun el estado de importacion.
6. Errores de flujo: sesion importada no significa audios disponibles/autorizados.
7. Textos confusos: "Sesiones de analisis" podria sonar a jobs ML; aqui son importaciones.
8. Acciones peligrosas: ninguna.
9. Depende de backend: si, `/sessions`.
10. Depende de ML: no.
11. Deshabilitar si backend/ML cae: Recargar si backend cae; ML no aplica.

## Mapa

1. Objetivo: vista geografica cuando existan metadatos.
2. Entrada esperada: eventos con latitud/longitud.
3. Salida esperada: distribucion espacial o placeholder.
4. Botones principales: actualmente ninguno critico.
5. Siguiente paso recomendado: completar metadatos o revisar Eventos.
6. Errores de flujo: usa datos mock/placeholder, no debe interpretarse como inventario final.
7. Textos confusos: aclarar cuando faltan coordenadas reales.
8. Acciones peligrosas: ninguna.
9. Depende de backend: no en la version actual si usa mock/placeholder.
10. Depende de ML: no.
11. Deshabilitar si backend/ML cae: no aplica salvo que pase a datos reales.

## Estadisticas

1. Objetivo: metricas generales para lectura rapida.
2. Entrada esperada: actualmente mock metrics.
3. Salida esperada: tarjetas/graficos de resumen.
4. Botones principales: ninguno critico.
5. Siguiente paso recomendado: usar Dashboard/Eventos para datos vivos.
6. Errores de flujo: si usa mock, puede confundirse con estadisticas reales.
7. Textos confusos: debe marcarse como historico/resumen y aclarar fuente cuando sea mock.
8. Acciones peligrosas: ninguna.
9. Depende de backend: no actualmente.
10. Depende de ML: no.
11. Deshabilitar si backend/ML cae: no aplica.

## Importacion local

1. Objetivo: importar resultados externos ya generados como BirdNET, CSV, espectrogramas o sesiones.
2. Entrada esperada: carpeta raiz local con resultados externos y modo de importacion.
3. Salida esperada: sesiones, eventos, segmentos enlazados y diagnostico de rutas.
4. Botones principales: Importar, Limpiar formulario, Diagnosticar rutas.
5. Siguiente paso recomendado: Importacion local -> Eventos -> Dataset Crudo -> Auditoria feedback -> Entrenamiento.
6. Errores de flujo: confundir importacion externa con procesamiento nuevo de audios locales; para nuevos audios usar AudioLab.
7. Textos confusos: "Sincronizacion" en ruta/codigo puede sonar a nube; UI dice Importacion local.
8. Acciones peligrosas: importacion escribe registros en DB, pero no modifica audios originales.
9. Depende de backend: si, imports/sessions/diagnostics.
10. Depende de ML: no directo.
11. Deshabilitar si backend/ML cae: importar y diagnosticar si backend cae; ML no aplica.

## Configuracion

1. Objetivo: revisar rutas, sistema, perfil de recursos y diagnostico backend/ML.
2. Entrada esperada: `.env`, rutas locales, backend activo.
3. Salida esperada: estado de backend/ML, rutas permitidas, ejemplo `.env`, perfil local guardado en navegador.
4. Botones principales: Reintentar diagnostico, Guardar ruta, Guardar perfil, Probar rutas, Copiar ejemplo `.env`.
5. Siguiente paso recomendado: corregir backend/ML/rutas antes de usar AudioLab o Importacion.
6. Errores de flujo: guardar perfil en navegador no aplica al backend hasta cambiar `.env`.
7. Textos confusos: "Guardar ruta" es local del navegador, no configuracion backend persistente.
8. Acciones peligrosas: copiar ejemplo `.env` no escribe; no hay accion destructiva.
9. Depende de backend: si para diagnostico/rutas/hardware.
10. Depende de ML: solo reporta estado; no llama ML directamente.
11. Deshabilitar si backend/ML cae: Probar rutas/hardware dependen de backend; ML caido debe dejar claro que paginas ML no estan disponibles.

## Correcciones pequenas aplicadas en esta auditoria

- Configuracion ahora incluye tarjeta "Diagnostico backend/ML" con estado, `ML_API_BASE_URL`, mensaje de backend caido y accion de reintento.
- Auditoria feedback ahora aclara que su objetivo es retroalimentar datasets, manifests y modelos futuros.
- Modelos ML ahora aclara que administra modelos y no entrena.

## Riesgos pendientes recomendados

- Crear un estado global compartido de health para deshabilitar botones por backend/ML caido sin duplicar fetches por pagina.
- Reemplazar datos mock de Mapa/Estadisticas por fuente real o mostrar etiqueta visible "datos de ejemplo".
- Separar visualmente en Auditoria feedback las acciones de solo auditoria frente a las acciones que inician entrenamiento ML.
- Agregar confirmacion en acciones taxonomicas de alto impacto si afectan muchas etiquetas.
