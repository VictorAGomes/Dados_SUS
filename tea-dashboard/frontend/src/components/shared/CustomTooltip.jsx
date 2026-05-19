import { fmtNum, fmtBRL } from "../../utils/formatters.js";

export function CustomTooltip({ active, payload, label, formato = "num" }) {
  if (!active || !payload || !payload.length) return null;
  const fmt = formato === "brl" ? fmtBRL : fmtNum;

  return (
    <div className="bg-navy-800 border border-slate-600 rounded-lg p-3 shadow-xl text-sm">
      {label && <p className="text-slate-400 text-xs mb-2 font-mono">{label}</p>}
      {payload.map((entry, i) => (
        <div key={i} className="flex items-center gap-2">
          <span
            className="w-2 h-2 rounded-full flex-shrink-0"
            style={{ backgroundColor: entry.color }}
          />
          <span className="text-slate-300 text-xs">{entry.name}:</span>
          <span className="text-white font-mono font-medium text-xs">
            {fmt(entry.value)}
          </span>
        </div>
      ))}
    </div>
  );
}
