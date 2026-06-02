export default function RecommendedNextStep({ title = "Siguiente paso recomendado", children, tone = "emerald" }) {
  const styles = {
    emerald: "border-emerald-200 bg-emerald-50 text-emerald-950 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-100",
    amber: "border-amber-200 bg-amber-50 text-amber-950 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-100",
    blue: "border-blue-200 bg-blue-50 text-blue-950 dark:border-blue-900 dark:bg-blue-950 dark:text-blue-100",
    slate: "border-slate-200 bg-white text-slate-800 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-100",
  };

  return (
    <div className={`rounded-lg border p-4 text-sm shadow-sm ${styles[tone] || styles.emerald}`}>
      <p className="text-xs font-bold uppercase text-current opacity-70">{title}</p>
      <div className="mt-1 font-semibold">{children}</div>
    </div>
  );
}
