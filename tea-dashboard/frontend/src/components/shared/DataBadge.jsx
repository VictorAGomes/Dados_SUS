export function DataBadge({ tipo, fonte }) {
  const configs = {
    real: {
      cls: "badge-real",
      dot: "bg-emerald-400",
      label: "Dado real",
    },
    estimativa: {
      cls: "badge-estimativa",
      dot: "bg-amber-400",
      label: "Estimativa",
    },
    calculado: {
      cls: "badge-calculado",
      dot: "bg-blue-400",
      label: "Calculado",
    },
  };

  const cfg = configs[tipo] || configs.estimativa;

  return (
    <span className={cfg.cls} title={fonte}>
      <span className={`w-1.5 h-1.5 rounded-full ${cfg.dot}`} />
      {cfg.label}
      {fonte && <span className="text-[10px] opacity-70 ml-0.5">· {fonte}</span>}
    </span>
  );
}
