import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { CustomTooltip } from "../shared/CustomTooltip.jsx";

export function ChartFaixaEtaria({ porFaixa }) {
  if (!porFaixa?.length) return null;

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h3 className="section-title">Estimativa TEA por Faixa Etária</h3>
        <DataBadge tipo="estimativa" fonte="Censo 2022" />
      </div>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={porFaixa} margin={{ top: 4, right: 8, left: 8, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis
            dataKey="faixa"
            tick={{ fill: "#94a3b8", fontSize: 11, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
          />
          <YAxis
            tick={{ fill: "#94a3b8", fontSize: 11, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend
            wrapperStyle={{ fontSize: 12, color: "#94a3b8" }}
            formatter={(v) => (v === "teaMasculino" ? "Masculino" : "Feminino")}
          />
          <Bar dataKey="teaMasculino" name="teaMasculino" stackId="a" fill="#818cf8" radius={[0, 0, 0, 0]} />
          <Bar dataKey="teaFeminino"  name="teaFeminino"  stackId="a" fill="#2dd4bf" radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
