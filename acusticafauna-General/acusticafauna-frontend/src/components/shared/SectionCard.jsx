import { useEffect, useState } from "react";
import useRenderDebug from "../../hooks/useRenderDebug";

export default function SectionCard({
  title,
  subtitle,
  children,
  rightContent,
  collapsible = false,
  defaultOpen = true,
  storageKey = "",
  summary = "",
  unmountWhenCollapsed = true,
  debugName = title,
}) {
  useRenderDebug(`SectionCard:${debugName}`);
  const [open, setOpen] = useState(() => {
    if (!collapsible || typeof window === "undefined" || !storageKey) return defaultOpen;
    const stored = window.localStorage.getItem(storageKey);
    return stored === null ? defaultOpen : stored === "true";
  });

  useEffect(() => {
    if (collapsible && typeof window !== "undefined" && window.__ACUSTICAFAUNA_DEBUG_RENDERS__ === true) {
      console.debug(`[section] ${debugName}`, open ? "open" : "closed");
    }
  }, [collapsible, debugName, open]);

  function toggleOpen() {
    setOpen((value) => {
      const next = !value;
      if (collapsible && storageKey && typeof window !== "undefined") {
        window.localStorage.setItem(storageKey, String(next));
      }
      return next;
    });
  }

  return (
    <section className="rounded-3xl bg-white p-6 text-slate-800 shadow-sm ring-1 ring-slate-200 transition-colors dark:bg-slate-900 dark:text-slate-100 dark:ring-slate-700">
      <div className={`${open ? "mb-4" : ""} flex flex-col gap-3 md:flex-row md:items-center md:justify-between`}>
        <div>
          <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-50">{title}</h3>
          {subtitle ? <p className="text-sm text-slate-500 dark:text-slate-400">{subtitle}</p> : null}
          {summary ? <p className="mt-1 text-xs font-semibold text-blue-700 dark:text-blue-300">{summary}</p> : null}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {rightContent}
          {collapsible ? (
            <button type="button" onClick={toggleOpen} className="rounded-lg border border-slate-300 px-3 py-1 text-xs font-semibold dark:border-slate-700">
              {open ? "Ocultar" : "Mostrar"}
            </button>
          ) : null}
        </div>
      </div>
      {open || !unmountWhenCollapsed ? children : null}
    </section>
  );
}
