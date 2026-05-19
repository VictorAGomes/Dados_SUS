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
    projecao: {
      cls: "inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-mono font-medium bg-orange-500/10 text-orange-400 border border-orange-500/20",
      dot: "bg-orange-400",
      label: "Projeção",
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
