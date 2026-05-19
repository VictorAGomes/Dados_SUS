import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum, fmtPct } from "../../utils/formatters.js";

const COLORS = ["#818cf8", "#2dd4bf"];

export function ChartSexo({ teaMasculino, teaFeminino }) {
  if (!teaMasculino && !teaFeminino) return null;

  const total = teaMasculino + teaFeminino;
  const data = [
    { name: "Masculino", value: teaMasculino },
    { name: "Feminino", value: teaFeminino },
  ];

  const renderLabel = ({ cx, cy, midAngle, innerRadius, outerRadius, index }) => {
    const RADIAN = Math.PI / 180;
    const r = innerRadius + (outerRadius - innerRadius) * 0.5;
    const x = cx + r * Math.cos(-midAngle * RADIAN);
    const y = cy + r * Math.sin(-midAngle * RADIAN);
    return (
      <text x={x} y={y} fill="white" textAnchor="middle" dominantBaseline="central"
            fontSize={11} fontFamily="JetBrains Mono" fontWeight="bold">
        {fmtPct((data[index].value / total) * 100, 0)}
      </text>
    );
  };

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h3 className="section-title">Distribuição por Sexo</h3>
        <DataBadge tipo="estimativa" fonte="Razão 1,4:1 nacional" />
      </div>
      <ResponsiveContainer width="100%" height={220}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={55}
            outerRadius={85}
            dataKey="value"
            labelLine={false}
            label={renderLabel}
          >
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i]} />
            ))}
          </Pie>
          <Tooltip
            formatter={(v, name) => [`${fmtNum(v)} (${fmtPct((v / total) * 100)})`, name]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            labelStyle={{ color: "#94a3b8" }}
            itemStyle={{ color: "#e2e8f0" }}
          />
          <Legend
            wrapperStyle={{ fontSize: 12, color: "#94a3b8" }}
            formatter={(name, entry) => `${name}: ${fmtNum(entry.payload.value)}`}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
