import {
  ComposedChart, Bar, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum } from "../../utils/formatters.js";

function linearTrend(data) {
  if (data.length < 2) return data.map((d) => ({ ...d, tendencia: d.atendimentos }));
  const n = data.length;
  const sumX = (n * (n - 1)) / 2;
  const sumX2 = (n * (n - 1) * (2 * n - 1)) / 6;
  const sumY = data.reduce((s, d) => s + d.atendimentos, 0);
  const sumXY = data.reduce((s, d, i) => s + i * d.atendimentos, 0);
  const slope = (n * sumXY - sumX * sumY) / (n * sumX2 - sumX * sumX);
  const intercept = (sumY - slope * sumX) / n;
  return data.map((d, i) => ({ ...d, tendencia: Math.max(0, Math.round(intercept + slope * i)) }));
}

function crescimentoAnual(data) {
  if (data.length < 12) return null;
  const grupos = {};
  data.forEach((d) => {
    const ano = d.periodo?.slice(0, 4);
    if (ano) grupos[ano] = (grupos[ano] || 0) + d.atendimentos;
  });
  const anos = Object.keys(grupos).sort();
  if (anos.length < 2) return null;
  const primeiro = grupos[anos[0]] || 1;
  const ultimo = grupos[anos[anos.length - 1]];
  const n = anos.length - 1;
  return Math.round(((Math.pow(ultimo / primeiro, 1 / n) - 1) * 100) * 10) / 10;
}

export function ChartAtendimentoMensal({ serie }) {
  if (!serie?.length) return null;

  const data = linearTrend(
    serie.map((d) => ({
      ...d,
      label: d.periodo?.slice(0, 7).replace("-", "/") ?? d.periodo,
    }))
  );

  const taxa = crescimentoAnual(serie);

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-1 flex-wrap gap-2">
        <div>
          <h3 className="section-title">Atendimentos Mensais SIA-SUS (F84)</h3>
          {taxa !== null && (
            <p className="text-slate-400 text-xs mt-0.5">
              Crescimento médio:{" "}
              <span className={taxa >= 0 ? "text-teal-400 font-semibold" : "text-red-400 font-semibold"}>
                {taxa >= 0 ? "+" : ""}{taxa}% ao ano
              </span>
            </p>
          )}
        </div>
        <DataBadge tipo="real" fonte="SIA-SUS" />
      </div>
      <ResponsiveContainer width="100%" height={240}>
        <ComposedChart data={data} margin={{ top: 4, right: 8, left: 0, bottom: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis
            dataKey="label"
            tick={{ fill: "#94a3b8", fontSize: 9, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
            angle={-45}
            textAnchor="end"
            interval={Math.ceil(data.length / 12) - 1}
          />
          <YAxis
            tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }}
            axisLine={{ stroke: "#334155" }}
            tickLine={false}
            tickFormatter={fmtNum}
            width={44}
          />
          <Tooltip
            formatter={(v, name) => [
              fmtNum(v),
              name === "atendimentos" ? "Atendimentos" : "Tendência",
            ]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            itemStyle={{ color: "#e2e8f0", fontSize: 12 }}
            labelStyle={{ color: "#94a3b8", fontSize: 11, fontFamily: "JetBrains Mono" }}
          />
          <Legend
            wrapperStyle={{ fontSize: 11, color: "#94a3b8", paddingTop: 8 }}
            formatter={(v) => (v === "atendimentos" ? "Atendimentos reais" : "Tendência (regressão linear)")}
          />
          <Bar dataKey="atendimentos" fill="#2dd4bf" fillOpacity={0.75} radius={[2, 2, 0, 0]} />
          <Line
            type="monotone"
            dataKey="tendencia"
            stroke="#f59e0b"
            strokeWidth={2}
            dot={false}
            strokeDasharray="4 2"
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
