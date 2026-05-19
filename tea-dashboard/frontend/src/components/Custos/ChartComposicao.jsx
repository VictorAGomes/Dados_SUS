import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtBRLCompact, fmtBRL } from "../../utils/formatters.js";

const STACKS = [
  { key: "ambulatorial", label: "Ambulatorial", color: "#818cf8" },
  { key: "internacoes",  label: "Internações",  color: "#f472b6" },
  { key: "estrutural",   label: "Estrutural",   color: "#34d399" },
  { key: "medicamentos", label: "Medicamentos", color: "#fb923c" },
  { key: "judicializacao", label: "Judicialização", color: "#facc15" },
];

export function ChartComposicao({ breakdown }) {
  if (!breakdown) return null;

  const data = [{ name: "Composição", ...breakdown }];

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h3 className="section-title">Composição do Gasto Estimado</h3>
        <DataBadge tipo="estimativa" fonte="Tabelas de referência" />
      </div>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} margin={{ top: 4, right: 8, left: 8, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey="name" tick={{ fill: "#94a3b8", fontSize: 11 }} axisLine={{ stroke: "#334155" }} tickLine={false} />
          <YAxis tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "#334155" }} tickLine={false} tickFormatter={fmtBRLCompact} />
          <Tooltip
            formatter={(v, name) => [fmtBRL(v), STACKS.find(s => s.key === name)?.label || name]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            itemStyle={{ color: "#e2e8f0" }}
          />
          <Legend formatter={(name) => STACKS.find(s => s.key === name)?.label || name} wrapperStyle={{ fontSize: 11, color: "#94a3b8" }} />
          {STACKS.map(({ key, color }) => (
            <Bar key={key} dataKey={key} stackId="a" fill={color} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
