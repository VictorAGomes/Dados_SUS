import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtBRL, fmtNum } from "../../utils/formatters.js";

const LINHAS = [
  { key: "ambulatorial",   label: "Atendimentos Ambulatoriais",  fonte: "SIGTAP / Mercado / Judicializado", tipo: "estimativa" },
  { key: "internacoes",    label: "Internações Hospitalares",    fonte: "SIH-SUS estimado",                 tipo: "estimativa" },
  { key: "estrutural",     label: "Estrutura (CAPS/CER/APAE)",   fonte: "Custo médio anual por equipamento", tipo: "estimativa" },
  { key: "medicamentos",   label: "Medicamentos",                fonte: "Literatura clínica",               tipo: "estimativa" },
  { key: "judicializacao", label: "Judicialização",              fonte: "NATJUS/TJRJ 2024-2025",           tipo: "estimativa" },
];

export function TabelaDetalhada({ breakdown, teaSus, populacao }) {
  if (!breakdown) return null;

  return (
    <div className="card overflow-x-auto">
      <h3 className="section-title mb-4">Detalhamento por Componente</h3>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-slate-500 text-xs border-b border-slate-700">
            <th className="text-left pb-3 pr-4">Componente</th>
            <th className="text-right pb-3 pr-4 font-data">Valor total</th>
            <th className="text-right pb-3 pr-4 font-data">Per capita (TEA SUS)</th>
            <th className="text-right pb-3 font-data">% do total</th>
            <th className="text-right pb-3 pl-4">Fonte</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800">
          {LINHAS.map(({ key, label, fonte, tipo }) => {
            const valor = breakdown[key] || 0;
            const pct = breakdown.total > 0 ? (valor / breakdown.total) * 100 : 0;
            return (
              <tr key={key} className="hover:bg-navy-700/40 transition-colors">
                <td className="py-3 pr-4 text-slate-300">{label}</td>
                <td className="py-3 pr-4 text-right font-data text-slate-200">
                  {fmtBRL(valor)}
                </td>
                <td className="py-3 pr-4 text-right font-data text-slate-400 text-xs">
                  {teaSus > 0 ? fmtBRL(valor / teaSus) : "—"}
                </td>
                <td className="py-3 pr-4 text-right font-data text-slate-400 text-xs">
                  {pct.toFixed(1)}%
                </td>
                <td className="py-3 pl-4 text-right">
                  <DataBadge tipo={tipo} fonte={fonte} />
                </td>
              </tr>
            );
          })}
          <tr className="border-t-2 border-slate-600 bg-navy-700/30">
            <td className="py-3 pr-4 font-semibold text-slate-200">TOTAL ESTIMADO</td>
            <td className="py-3 pr-4 text-right font-data font-bold text-teal-400 text-base">
              {fmtBRL(breakdown.total)}
            </td>
            <td className="py-3 pr-4 text-right font-data text-teal-400 text-xs">
              {teaSus > 0 ? fmtBRL(breakdown.total / teaSus) : "—"}
            </td>
            <td className="py-3 pr-4 text-right font-data text-slate-400 text-xs">100%</td>
            <td />
          </tr>
        </tbody>
      </table>
    </div>
  );
}
