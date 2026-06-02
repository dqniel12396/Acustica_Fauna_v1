import { FLOW_MAP_SECTIONS, QA_FLOWS } from "../../data/sectionMeta";

export default function FlowMapModal({ open, onClose }) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
      <div className="max-h-[calc(100vh-2rem)] w-full max-w-5xl overflow-y-auto rounded-lg bg-white p-5 text-slate-900 shadow-xl dark:bg-slate-950 dark:text-slate-100">
        <div className="mb-5 flex items-start justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold">Mapa de flujo de AcusticaFauna</h2>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
              Guia rapida para separar flujo principal, datos historicos, importaciones externas y operaciones avanzadas.
            </p>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold dark:border-slate-700">
            Cerrar
          </button>
        </div>

        <div className="grid gap-3 md:grid-cols-2">
          {FLOW_MAP_SECTIONS.map(([title, description], index) => (
            <div key={title} className="rounded-lg border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-900">
              <div className="text-xs font-bold text-emerald-700 dark:text-emerald-300">{index + 1}</div>
              <h3 className="mt-1 font-bold">{title}</h3>
              <p className="mt-1 text-sm leading-6 text-slate-600 dark:text-slate-300">{description}</p>
            </div>
          ))}
        </div>

        <div className="mt-5 rounded-lg border border-blue-200 bg-blue-50 p-4 text-blue-950 dark:border-blue-900 dark:bg-blue-950 dark:text-blue-100">
          <h3 className="font-bold">Checklist QA de flujos</h3>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            {QA_FLOWS.map(([title, steps]) => (
              <div key={title} className="rounded-lg bg-white/70 p-3 dark:bg-slate-900">
                <p className="font-semibold">{title}</p>
                <p className="mt-1 text-sm">{steps}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
