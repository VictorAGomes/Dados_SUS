import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum } from "../../utils/formatters.js";

export function ChartTendencia({ tendencia }) {
  if (!tendencia?.length) return null;

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-1">
        <h3 className="section-title">Tendência de Diagnósticos (2019–2025)</h3>
        <DataBadge tipo="estimativa" fonte="Projeção +6%/ano" />
      </div>
      <p className="text-slate-500 text-xs mb-4">
        Crescimento estimado por maior acesso ao diagnóstico, não por aumento de prevalência real.
      </p>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={tendencia} margin={{ top: 4, right: 8, left: 8, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis
            dataKey="ano"
            tick={{ fill: "#94a3b8", fontSize: 11, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
          />
          <YAxis
            tick={{ fill: "#94a3b8", fontSize: 11, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
            tickFormatter={fmtNum}
          />
          <Tooltip
            formatter={(v) => [fmtNum(v), "Diagnósticos est."]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            itemStyle={{ color: "#e2e8f0" }}
          />
          <ReferenceLine x={2025} stroke="#334155" strokeDasharray="4 4" label={{ value: "hoje", fill: "#64748b", fontSize: 10 }} />
          <Line
            type="monotone"
            dataKey="diagnosticos"
            stroke="#2dd4bf"
            strokeWidth={2}
            dot={{ fill: "#2dd4bf", r: 4 }}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
