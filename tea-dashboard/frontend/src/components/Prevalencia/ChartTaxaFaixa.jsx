import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtPct } from "../../utils/formatters.js";

export function ChartTaxaFaixa({ porFaixa }) {
  if (!porFaixa?.length) return null;

  const data = porFaixa.map((f) => ({
    faixa: f.faixa,
    Masculino: f.taxaMasculino,
    Feminino: f.taxaFeminino,
    Total: f.taxaTotal,
  }));

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-1">
        <h3 className="section-title">Taxa de Prevalência por Faixa Etária</h3>
        <DataBadge tipo="estimativa" fonte="Censo 2022" />
      </div>
      <p className="text-slate-500 text-xs mb-4">Percentual da população de cada faixa estimado com TEA</p>
      <ResponsiveContainer width="100%" height={230}>
        <AreaChart data={data} margin={{ top: 4, right: 8, left: 0, bottom: 4 }}>
          <defs>
            <linearGradient id="gradM" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#818cf8" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#818cf8" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="gradF" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#2dd4bf" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#2dd4bf" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis
            dataKey="faixa"
            tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
          />
          <YAxis
            tickFormatter={(v) => `${v}%`}
            tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
            width={36}
          />
          <Tooltip
            formatter={(v, name) => [fmtPct(v), name]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            itemStyle={{ color: "#e2e8f0" }}
          />
          <Legend wrapperStyle={{ fontSize: 11, color: "#94a3b8" }} />
          <Area type="monotone" dataKey="Masculino" stroke="#818cf8" fill="url(#gradM)" strokeWidth={2} dot={false} />
          <Area type="monotone" dataKey="Feminino"  stroke="#2dd4bf" fill="url(#gradF)" strokeWidth={2} dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
