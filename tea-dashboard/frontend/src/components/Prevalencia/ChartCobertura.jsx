import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Cell, ResponsiveContainer,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum } from "../../utils/formatters.js";

export function ChartCobertura({ teaTotal, coberturaSus, semDiagnostico }) {
  if (!teaTotal) return null;

  const data = [
    {
      label: "Com diagnóstico (estimado)",
      value: coberturaSus,
      color: "#2dd4bf",
    },
    {
      label: "Sem diagnóstico (estimado)",
      value: semDiagnostico,
      color: "#f59e0b",
    },
    {
      label: "Atendidos no SUS",
      value: coberturaSus,
      color: "#818cf8",
    },
  ];

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h3 className="section-title">Cobertura Diagnóstica Estimada</h3>
        <DataBadge tipo="estimativa" fonte="SIA-SUS 2021" />
      </div>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 4, right: 40, left: 8, bottom: 4 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
          <XAxis
            type="number"
            tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
            tickFormatter={fmtNum}
          />
          <YAxis
            type="category"
            dataKey="label"
            tick={{ fill: "#94a3b8", fontSize: 10 }}
            axisLine={false}
            tickLine={false}
            width={160}
          />
          <Tooltip
            formatter={(v) => [fmtNum(v), "Pessoas"]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            itemStyle={{ color: "#e2e8f0" }}
          />
          <Bar dataKey="value" radius={[0, 4, 4, 0]} label={{ position: "right", fill: "#64748b", fontSize: 10, fontFamily: "JetBrains Mono", formatter: fmtNum }}>
            {data.map((entry, i) => (
              <Cell key={i} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
