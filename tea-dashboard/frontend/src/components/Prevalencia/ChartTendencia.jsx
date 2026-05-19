import {
  ComposedChart, Line, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum } from "../../utils/formatters.js";

export function ChartTendencia({ tendencia }) {
  if (!tendencia?.length) return null;

  // Banda de confiança ±15%: renderizamos min + (max-min) empilhados
  const data = tendencia.map((d) => ({
    ano: d.ano,
    diagnosticos: d.diagnosticos,
    bandaMin: Math.round(d.diagnosticos * 0.85),
    bandaWidth: Math.round(d.diagnosticos * 0.30), // 30% = 115% - 85%
  }));

  return (
    <div className="card lg:col-span-2">
      <div className="flex items-center justify-between mb-1">
        <h3 className="section-title">Tendência de Diagnósticos (2019–2025)</h3>
        <DataBadge tipo="projecao" fonte="+6%/ano · IC ±15%" />
      </div>
      <p className="text-slate-500 text-xs mb-4">
        Projeção de crescimento por maior acesso ao diagnóstico — não por aumento de prevalência real.
        A faixa sombreada representa o intervalo de confiança estimado.
      </p>
      <ResponsiveContainer width="100%" height={220}>
        <ComposedChart data={data} margin={{ top: 4, right: 8, left: 8, bottom: 4 }}>
          <defs>
            <linearGradient id="gradIc" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#2dd4bf" stopOpacity={0.18} />
              <stop offset="95%" stopColor="#2dd4bf" stopOpacity={0.04} />
            </linearGradient>
          </defs>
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
            content={({ active, payload, label }) => {
              if (!active || !payload?.length) return null;
              const central = payload.find((p) => p.dataKey === "diagnosticos");
              if (!central) return null;
              return (
                <div style={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8, padding: "8px 12px" }}>
                  <p style={{ color: "#94a3b8", fontSize: 11, marginBottom: 4, fontFamily: "JetBrains Mono" }}>{label}</p>
                  <p style={{ color: "#e2e8f0", fontSize: 12 }}>
                    Diagnósticos (projeção):{" "}
                    <strong style={{ color: "#2dd4bf" }}>{fmtNum(central.value)}</strong>
                  </p>
                  <p style={{ color: "#64748b", fontSize: 10 }}>
                    IC 85%–115%: {fmtNum(Math.round(central.value * 0.85))} – {fmtNum(Math.round(central.value * 1.15))}
                  </p>
                </div>
              );
            }}
          />
          <ReferenceLine
            x={2025}
            stroke="#334155"
            strokeDasharray="4 4"
            label={{ value: "hoje", fill: "#64748b", fontSize: 10 }}
          />
          {/* Parte invisível da banda (espaçador abaixo) */}
          <Area
            type="monotone"
            dataKey="bandaMin"
            stackId="ic"
            stroke="none"
            fill="transparent"
            legendType="none"
            tooltipType="none"
            isAnimationActive={false}
          />
          {/* Parte visível da banda (largura do IC) */}
          <Area
            type="monotone"
            dataKey="bandaWidth"
            stackId="ic"
            stroke="none"
            fill="url(#gradIc)"
            legendType="none"
            tooltipType="none"
            isAnimationActive={false}
          />
          {/* Linha central de projeção */}
          <Line
            type="monotone"
            dataKey="diagnosticos"
            name="Diagnósticos (projeção)"
            stroke="#2dd4bf"
            strokeWidth={2}
            dot={{ fill: "#2dd4bf", r: 4 }}
            activeDot={{ r: 6 }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
