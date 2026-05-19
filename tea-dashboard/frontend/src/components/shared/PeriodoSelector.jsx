import { Calendar } from "lucide-react";

const ANO_ATUAL = new Date().getFullYear();
// DATASUS tem defasagem de ~1-2 anos; usar 2023 como máximo seguro
const ANO_MAX_DATASUS = 2023;

export const PERIODOS = [
  { id: "1ano",   label: "Último ano",    anoInicio: ANO_MAX_DATASUS,     anoFim: ANO_MAX_DATASUS },
  { id: "3anos",  label: "Últimos 3 anos", anoInicio: ANO_MAX_DATASUS - 2, anoFim: ANO_MAX_DATASUS },
  { id: "5anos",  label: "Últimos 5 anos", anoInicio: ANO_MAX_DATASUS - 4, anoFim: ANO_MAX_DATASUS },
];

export function PeriodoSelector({ periodoId, onChange }) {
  return (
    <div className="flex items-center gap-2">
      <Calendar size={13} className="text-slate-500 flex-shrink-0" />
      <span className="text-slate-500 text-xs">Período:</span>
      <div className="flex gap-1">
        {PERIODOS.map((p) => (
          <button
            key={p.id}
            onClick={() => onChange(p)}
            className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
              periodoId === p.id
                ? "bg-teal-500/20 text-teal-400 border border-teal-500/40"
                : "text-slate-400 hover:text-slate-200 border border-transparent hover:border-slate-700"
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>
      <span className="text-slate-600 text-[10px] font-mono">
        (dados até {ANO_MAX_DATASUS})
      </span>
    </div>
  );
}
