# QA flujo web AcusticaFauna

Checklist de QA local. Alcance: navegacion web, diagnostico de rutas de audio,
estado backend/ML y validacion de que no se entrenan modelos durante QA.

## Flujo principal

- Dashboard: revisar estado general y enlaces a sesiones/eventos.
- Dataset Crudo: abrir segmentos importados, diagnosticar ruta si el audio no reproduce y revisar pendientes.
- Configuracion -> Laboratorio de audio: confirmar rutas permitidas, procesar audios locales solo con autorizacion explicita y revisar derivados.
- Entrenamiento: verificar datasets versionados; construir dataset no entrena modelos.
- Modelos ML: comparar/promover solo si ML esta activo y con confirmacion humana.

## QA de rutas de audio

Si un audio existe pero esta fuera de las carpetas permitidas, la UI debe mostrar
ruta, allowed roots actuales, sugerencia `.env`, boton para copiar ruta, boton
para copiar linea `.env` y accion `Diagnosticar ruta`.

Variable recomendada para este workspace local:

```env
ACUSTICAFAUNA_DATASET_DIR=F:/PROYECTO de cosa de sonido/dataset_curado
ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS=F:/PROYECTO de cosa de sonido/dataset_curado;F:/PROYECTO de cosa de sonido/dataset_ranas-20260512T141405Z-3-004;F:/PROYECTO de cosa de sonido/PROYECTOGIT/Proyecto_Ranas_Aves
```

`ACUSTICAFAUNA_ALLOWED_AUDIO_ROOTS` acepta `;` y `,` como separadores. El
backend normaliza rutas Windows y no sirve archivos fuera de esas raices.

## Validacion

```bash
python -m pytest acusticafauna-General/acusticafauna-Back/backend/tests -q
cd acusticafauna-General/acusticafauna-frontend
node src/pages/audioLabFolderBatchCalibration.test.js
npm.cmd run build
```
