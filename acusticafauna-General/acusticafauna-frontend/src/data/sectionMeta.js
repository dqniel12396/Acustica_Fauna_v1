export const SECTION_META = {
  "/": {
    type: "Flujo principal",
    description: "resumen",
    tone: "success",
  },
  "/eventos": {
    type: "Importacion externa",
    description: "detecciones importadas",
    tone: "info",
  },
  "/dataset-curado": {
    type: "Historico/importado",
    description: "segmentos importados",
    tone: "warning",
  },
  "/laboratorio-audio": {
    type: "Flujo principal",
    description: "procesar y curar audios locales",
    tone: "success",
  },
  "/auditoria-retroalimentacion": {
    type: "Avanzado",
    description: "revisar correcciones",
    tone: "info",
  },
  "/explorador-ml": {
    type: "Avanzado",
    description: "preparar manifests especializados",
    tone: "info",
  },
  "/modelos-ml": {
    type: "Registro de modelos",
    description: "administrar modelos",
    tone: "default",
  },
  "/taxonomia": {
    type: "Configuracion",
    description: "especies y etiquetas",
    tone: "default",
  },
  "/datasets-entrenamiento": {
    type: "Dataset entrenable",
    description: "versiones de dataset",
    tone: "success",
  },
  "/sesiones": {
    type: "Historico",
    description: "sesiones de analisis",
    tone: "warning",
  },
  "/mapa": {
    type: "Avanzado",
    description: "vista geografica",
    tone: "info",
  },
  "/estadisticas": {
    type: "Historico",
    description: "metricas generales",
    tone: "warning",
  },
  "/dispositivos": {
    type: "Configuracion",
    description: "dispositivos y grabadoras",
    tone: "default",
  },
  "/sincronizacion": {
    type: "Importacion externa",
    description: "importar resultados externos",
    tone: "info",
  },
  "/configuracion": {
    type: "Configuracion",
    description: "rutas y sistema",
    tone: "default",
  },
};

export const FLOW_MAP_SECTIONS = [
  ["Dashboard", "Resumen general."],
  ["Laboratorio de audio", "Flujo principal para procesar carpetas locales, calibrar, revisar candidatos y crear datasets."],
  ["Resultados y curacion", "Confirmar positivos, excluir falsos positivos, marcar contaminantes y crear dataset desde revisados."],
  ["Importar negativos existentes", "Reutilizar audios negativos o hard negatives para completar datasets."],
  ["Dataset Crudo", "Segmentos importados o historicos desde dataset_curado o manifests externos. No equivale automaticamente a dataset entrenable."],
  ["Importacion local", "Importar resultados externos como BirdNET, CSV, espectrogramas o sesiones."],
  ["Auditoria feedback", "Revisar correcciones, falsos positivos, falsos negativos y hard negatives."],
  ["Taxonomia", "Administrar especies, etiquetas, alias y entrenabilidad."],
  ["Entrenamiento", "Crear versiones auditables de datasets para entrenamiento futuro. No entrena modelos automaticamente."],
  ["Explorador ML", "Preparar manifests especializados o analisis avanzado desde manifests base."],
  ["Modelos ML", "Registro de modelos activos, experimentales, archivados y promocion/archivo."],
];

export const QA_FLOWS = [
  ["Flujo A: nuevos audios locales", "Configuracion -> Laboratorio de audio -> Calibracion -> Procesamiento masivo -> Resultados/curacion -> Dataset v0.1/v0.2 -> Entrenamiento -> Modelos ML"],
  ["Flujo B: datos externos/BirdNET", "Importacion local -> Eventos -> Dataset Crudo -> Auditoria feedback -> Entrenamiento"],
  ["Flujo C: modelos", "Entrenamiento/dataset -> Explorador ML -> Modelo experimental -> Modelos ML -> Promover/archivar"],
  ["Flujo D: taxonomia", "Taxonomia -> marcar entrenable -> usar en Entrenamiento/Explorador ML"],
];
