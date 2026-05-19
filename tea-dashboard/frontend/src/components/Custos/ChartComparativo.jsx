import { Info, AlertTriangle } from "lucide-react";
import { fmtBRL, fmtBRLCompact } from "../../utils/formatters.js";

const MEDIA_NACIONAL_SM = 45; // R$/habitante/ano — saúde mental (referência)

export function ChartComparativo({ breakdown, populacao, siopsTotal }) {
  if (!breakdown) return null;

  const totalEstimado = breakdown.total;
  const perCapitaEstimado = populacao > 0 ? totalEstimado / populacao : 0;
  const perCapitaMediaNacional = MEDIA_NACIONAL_SM;

  const maxVal = Math.max(perCapitaEstimado, perCapitaMediaNacional, siopsTotal ? siopsTotal / populacao : 0) * 1.2;

  const barWidth = (v) => `${Math.min(100, (v / maxVal) * 100)}%`;

  return (
    <div className="card space-y-5">
      <div className="flex items-center gap-2">
        <h3 className="section-title">Gasto Per Capita — Comparativo</h3>
      </div>

      {/* Estimativa TEA */}
      <div>
        <div className="flex justify-between text-xs mb-1.5">
          <span className="text-slate-400">Estimativa TEA (este cenário)</span>
          <span className="font-data text-teal-400">{fmtBRL(perCapitaEstimado)}/hab.</span>
        </div>
        <div className="h-3 bg-navy-700 rounded-full overflow-hidden">
          <div className="h-full bg-teal-500 rounded-full" style={{ width: barWidth(perCapitaEstimado) }} />
        </div>
      </div>

      {/* Média nacional saúde mental */}
      <div>
        <div className="flex justify-between text-xs mb-1.5">
          <span className="text-slate-400">Média nacional (Saúde Mental)</span>
          <span className="font-data text-blue-400">{fmtBRL(perCapitaMediaNacional)}/hab.</span>
        </div>
        <div className="h-3 bg-navy-700 rounded-full overflow-hidden">
          <div className="h-full bg-blue-500 rounded-full" style={{ width: barWidth(perCapitaMediaNacional) }} />
        </div>
      </div>

      {/* SIOPS declarado */}
      {siopsTotal > 0 ? (
        <div>
          <div className="flex justify-between text-xs mb-1.5">
            <span className="text-slate-400">SIOPS declarado (Saúde Mental)</span>
            <span className="font-data text-purple-400">{fmtBRL(siopsTotal / populacao)}/hab.</span>
          </div>
          <div className="h-3 bg-navy-700 rounded-full overflow-hidden">
            <div className="h-full bg-purple-500 rounded-full" style={{ width: barWidth(siopsTotal / populacao) }} />
          </div>
        </div>
      ) : (
        <div className="flex items-start gap-2 text-xs text-slate-500">
          <Info size={12} className="mt-0.5 flex-shrink-0" />
          <span>
            Dado SIOPS não disponível. Execute{" "}
            <code className="font-mono text-slate-400">scripts/coletar_siops.py</code> para importar.
          </span>
        </div>
      )}

      {siopsTotal > 0 && totalEstimado > siopsTotal * 3 && (
        <div className="flex items-start gap-2 p-3 rounded-lg bg-amber-950/40 border border-amber-800/50 text-xs text-amber-300">
          <AlertTriangle size={13} className="mt-0.5 flex-shrink-0" />
          <span>
            Estimativa TEA ({fmtBRLCompact(totalEstimado)}) é mais de 3× o gasto declarado em
            Saúde Mental no SIOPS ({fmtBRLCompact(siopsTotal)}). Isso pode indicar
            subfinanciamento ou subdiagnóstico severo.
          </span>
        </div>
      )}
    </div>
  );
}
