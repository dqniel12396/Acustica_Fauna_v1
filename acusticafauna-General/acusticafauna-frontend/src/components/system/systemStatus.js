export const BACKEND_START_COMMAND = "python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload";

export function nextSystemStatusDelayMs({ backendConnected, failureCount = 0 }) {
  if (backendConnected) return 60000;
  const steps = [10000, 30000, 60000, 120000];
  return steps[Math.min(Math.max(failureCount, 0), steps.length - 1)];
}

export function normalizeSystemStatus({ data, error, frontendUrl, backendUrl }) {
  if (error) {
    return {
      frontend_active: true,
      frontend_url: frontendUrl,
      backend_status: "down",
      backend_url: backendUrl,
      ml_status: "unknown",
      ml_api_base_url: "",
      allowed_audio_roots: [],
      storage_status: {},
      last_error: error.message || String(error),
      checked_at: new Date().toISOString(),
    };
  }

  if (!data) {
    return {
      frontend_active: true,
      frontend_url: frontendUrl,
      backend_status: "unknown",
      backend_url: backendUrl,
      ml_status: "unknown",
      ml_api_base_url: "",
      allowed_audio_roots: [],
      storage_status: {},
      last_error: "",
      checked_at: "",
    };
  }

  return {
    frontend_active: true,
    frontend_url: frontendUrl,
    backend_status: data?.backend_status || "up",
    backend_url: backendUrl,
    ml_status: data?.ml_status || "unknown",
    ml_api_base_url: data?.ml_api_base_url || "",
    allowed_audio_roots: data?.allowed_audio_roots || [],
    storage_status: data?.storage_status || {},
    version: data?.version || {},
    last_error: data?.ml_detail?.status === "down" ? data.ml_detail.error || "" : "",
    checked_at: data?.version?.checked_at || new Date().toISOString(),
  };
}
