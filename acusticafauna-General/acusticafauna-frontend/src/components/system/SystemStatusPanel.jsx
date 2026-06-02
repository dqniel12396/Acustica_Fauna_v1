import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Badge from "../shared/Badge";
import { API_BASE, fetchFullHealth } from "../../services/api";
import { BACKEND_START_COMMAND, nextSystemStatusDelayMs, normalizeSystemStatus } from "./systemStatus";

function statusTone(value) {
  if (value === "up" || value === "connected") return "success";
  if (value === "down" || value === "disconnected") return "danger";
  return "warning";
}

function formatTime(value) {
  if (!value) return "sin verificar";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleTimeString();
}

function pathLabel(item) {
  if (typeof item === "string") return item;
  return item?.path || "";
}

export default function SystemStatusPanel() {
  const backendUrl = API_BASE;
  const frontendUrl = typeof window !== "undefined" ? window.location.href : "";
  const [status, setStatus] = useState(() =>
    normalizeSystemStatus({ data: null, frontendUrl, backendUrl })
  );
  const [expanded, setExpanded] = useState(false);
  const [checking, setChecking] = useState(false);
  const timerRef = useRef(null);
  const failureCountRef = useRef(0);

  const backendConnected = status.backend_status === "up";
  const backendDown = status.backend_status === "down";
  const mlConnected = status.ml_status === "up";
  const headline = useMemo(() => {
    if (backendDown) {
      return "El backend no esta respondiendo.";
    }
    if (backendConnected && !mlConnected) {
      return "El backend esta activo, pero el servicio ML no responde.";
    }
    return backendConnected ? "Servicios conectados." : "Verificando servicios.";
  }, [backendConnected, backendDown, mlConnected]);

  const runCheck = useCallback(async ({ manual = false } = {}) => {
    if (timerRef.current) {
      window.clearTimeout(timerRef.current);
      timerRef.current = null;
    }

    const controller = new AbortController();
    try {
      setChecking(true);
      const data = await fetchFullHealth({ signal: controller.signal });
      failureCountRef.current = 0;
      setStatus(normalizeSystemStatus({ data, frontendUrl, backendUrl }));
    } catch (error) {
      failureCountRef.current += 1;
      setStatus(normalizeSystemStatus({ error, frontendUrl, backendUrl }));
    } finally {
      setChecking(false);
      const delay = nextSystemStatusDelayMs({
        backendConnected: failureCountRef.current === 0,
        failureCount: failureCountRef.current,
      });
      timerRef.current = window.setTimeout(() => runCheck(), manual ? Math.min(delay, 30000) : delay);
    }

    return () => controller.abort();
  }, [backendUrl, frontendUrl]);

  useEffect(() => {
    runCheck();
    return () => {
      if (timerRef.current) window.clearTimeout(timerRef.current);
    };
  }, [runCheck]);

  return (
    <section className="border-b border-slate-200 bg-white px-6 py-3 text-sm text-slate-700 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200">
      <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-bold">Estado del sistema</span>
          <Badge tone="success">Frontend activo</Badge>
          <Badge tone={statusTone(status.backend_status)}>Backend {backendConnected ? "conectado" : backendDown ? "desconectado" : "verificando"}</Badge>
          <Badge tone={statusTone(status.ml_status)}>ML API {mlConnected ? "conectado" : status.ml_status === "down" ? "desconectado" : "verificando"}</Badge>
          <span className="text-xs text-slate-500 dark:text-slate-400">Ultima verificacion: {formatTime(status.checked_at)}</span>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => runCheck({ manual: true })} disabled={checking} className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:hover:bg-slate-900">
            {checking ? "Verificando..." : "Reintentar conexion"}
          </button>
          <button type="button" onClick={() => setExpanded((value) => !value)} className="rounded-lg border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-800 hover:bg-blue-100 dark:border-blue-900 dark:bg-blue-950 dark:text-blue-200">
            Ver diagnostico
          </button>
        </div>
      </div>

      {backendDown ? (
        <div className="mt-3 rounded-lg border border-red-200 bg-red-50 p-3 text-red-900 dark:border-red-900 dark:bg-red-950 dark:text-red-100">
          <p className="font-semibold">El backend no esta respondiendo. Inicialo con:</p>
          <pre className="mt-2 overflow-auto rounded bg-red-950 p-2 text-xs text-red-50">{BACKEND_START_COMMAND}</pre>
        </div>
      ) : backendConnected && !mlConnected ? (
        <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 font-semibold text-amber-950 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-100">
          El backend esta activo, pero el servicio ML no responde. Revisa ML_API_BASE_URL.
        </div>
      ) : null}

      {expanded ? (
        <div className="mt-3 grid gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-900 md:grid-cols-2 xl:grid-cols-4">
          <div><strong>URL frontend actual</strong><p className="break-all font-mono">{status.frontend_url || "-"}</p></div>
          <div><strong>URL backend usada</strong><p className="break-all font-mono">{status.backend_url}</p></div>
          <div><strong>ML_API_BASE_URL backend</strong><p className="break-all font-mono">{status.ml_api_base_url || "-"}</p></div>
          <div><strong>Ultimo error de conexion</strong><p className="break-all">{status.last_error || headline}</p></div>
          <div className="md:col-span-2">
            <strong>Rutas permitidas de audio</strong>
            <ul className="mt-1 space-y-1">
              {(status.allowed_audio_roots || []).length ? status.allowed_audio_roots.map((item) => (
                <li key={pathLabel(item)} className="break-all font-mono">{pathLabel(item)} {item?.exists === false ? "(no existe)" : ""}</li>
              )) : <li>-</li>}
            </ul>
          </div>
          <div className="md:col-span-2">
            <strong>Storage</strong>
            <ul className="mt-1 grid gap-1 md:grid-cols-2">
              {Object.entries(status.storage_status || {}).map(([key, item]) => (
                <li key={key}><span className="font-semibold">{key}:</span> {item?.exists ? "ok" : "no encontrado"}</li>
              ))}
            </ul>
          </div>
        </div>
      ) : null}
    </section>
  );
}
