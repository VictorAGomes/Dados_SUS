import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Cell, ResponsiveContainer,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtBRL, fmtBRLCompact } from "../../utils/formatters.js";
import { CUSTO_ANUAL } from "../../constants/custosReferencia.js";

export function ChartCenarios({ cenarios }) {
  if (!cenarios?.length) return null;

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-1">
        <h3 className="section-title">Comparativo de Cenários</h3>
        <DataBadge tipo="estimativa" fonte="3 referências de custo" />
      </div>
      <p className="text-slate-500 text-xs mb-4">
        Mesmo município e parâmetros de suporte — varia apenas a tabela de custo de referência.
      </p>
      <ResponsiveContainer width="100%" height={240}>
        <BarChart data={cenarios} margin={{ top: 4, right: 8, left: 8, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis
            dataKey="label"
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
          />
          <YAxis
            tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
            tickFormatter={fmtBRLCompact}
          />
          <Tooltip
            formatter={(v) => [fmtBRL(v), "Total estimado"]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            itemStyle={{ color: "#e2e8f0" }}
          />
          <Bar dataKey="total" radius={[6, 6, 0, 0]} label={{ position: "top", fill: "#64748b", fontSize: 10, fontFamily: "JetBrains Mono", formatter: fmtBRLCompact }}>
            {cenarios.map((entry) => (
              <Cell key={entry.referencia} fill={CUSTO_ANUAL[entry.referencia]?.cor || "#64748b"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
