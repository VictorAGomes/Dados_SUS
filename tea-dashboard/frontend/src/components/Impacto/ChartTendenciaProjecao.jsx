import {
  ComposedChart, Line, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum } from "../../utils/formatters.js";

export function ChartTendenciaProjecao({ historico, projecoes, crescimento }) {
  if (!historico?.length) return null;

  const anoCorte = historico[historico.length - 1]?.ano;

  // Juntar histórico + projeções em uma série única
  const data = [
    ...historico.map((d) => ({
      ano: d.ano,
      historico: d.atendimentos,
      projetado: null,
      bandaMin: null,
      bandaWidth: null,
    })),
    // Ponto de transição: incluir na projeção também o último ponto histórico
    ...(projecoes ?? []).map((p) => ({
      ano: p.ano,
      historico: null,
      projetado: p.valor_central,
      bandaMin: p.limite_inferior,
      bandaWidth: p.limite_superior - p.limite_inferior,
    })),
  ];

  const anoFuturo = projecoes?.[projecoes.length - 1];

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-1 flex-wrap gap-2">
        <div>
          <h3 className="section-title">Tendência e Projeção de Atendimentos</h3>
          {crescimento !== 0 && (
            <p className="text-slate-400 text-xs mt-0.5">
              Taxa histórica:{" "}
              <span className={crescimento >= 0 ? "text-teal-400 font-semibold" : "text-red-400 font-semibold"}>
                {crescimento >= 0 ? "+" : ""}{crescimento}% ao ano
              </span>
            </p>
          )}
        </div>
        <div className="flex gap-2 flex-wrap">
          <DataBadge tipo="real" fonte="SIA-SUS" />
          <DataBadge tipo="projecao" fonte="tendência histórica" />
        </div>
      </div>

      <ResponsiveContainer width="100%" height={240}>
        <ComposedChart data={data} margin={{ top: 4, right: 8, left: 8, bottom: 4 }}>
          <defs>
            <linearGradient id="gradProj" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.18} />
              <stop offset="95%" stopColor="#f59e0b" stopOpacity={0.03} />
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
              const hist = payload.find((p) => p.dataKey === "historico");
              const proj = payload.find((p) => p.dataKey === "projetado");
              const isProj = proj?.value != null;
              return (
                <div style={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8, padding: "8px 12px" }}>
                  <p style={{ color: "#94a3b8", fontSize: 11, marginBottom: 4, fontFamily: "JetBrains Mono" }}>{label}</p>
                  {hist?.value != null && (
                    <p style={{ color: "#e2e8f0", fontSize: 12 }}>
                      Real: <strong style={{ color: "#2dd4bf" }}>{fmtNum(hist.value)}</strong>
                    </p>
                  )}
                  {isProj && (
                    <>
                      <p style={{ color: "#e2e8f0", fontSize: 12 }}>
                        Projeção: <strong style={{ color: "#f59e0b" }}>{fmtNum(proj.value)}</strong>
                      </p>
                      {payload.find((p) => p.dataKey === "bandaMin") && (
                        <p style={{ color: "#64748b", fontSize: 10 }}>
                          IC ±15%: {fmtNum(payload.find(p => p.dataKey === "bandaMin")?.value ?? 0)} – {fmtNum((payload.find(p => p.dataKey === "bandaMin")?.value ?? 0) + (payload.find(p => p.dataKey === "bandaWidth")?.value ?? 0))}
                        </p>
                      )}
                    </>
                  )}
                </div>
              );
            }}
          />
          {/* Banda de confiança da projeção */}
          <Area type="monotone" dataKey="bandaMin" stackId="ic" stroke="none" fill="transparent" legendType="none" tooltipType="none" isAnimationActive={false} />
          <Area type="monotone" dataKey="bandaWidth" stackId="ic" stroke="none" fill="url(#gradProj)" legendType="none" tooltipType="none" isAnimationActive={false} />
          {/* Linha de corte histórico/projeção */}
          {anoCorte && (
            <ReferenceLine x={anoCorte} stroke="#475569" strokeDasharray="4 4" label={{ value: "histórico", fill: "#64748b", fontSize: 9, position: "insideTopLeft" }} />
          )}
          {/* Linha histórica real */}
          <Line type="monotone" dataKey="historico" name="Real (SIA-SUS)" stroke="#2dd4bf" strokeWidth={2} dot={{ fill: "#2dd4bf", r: 5 }} connectNulls={false} />
          {/* Linha de projeção */}
          <Line type="monotone" dataKey="projetado" name="Projeção" stroke="#f59e0b" strokeWidth={2} strokeDasharray="5 3" dot={{ fill: "#f59e0b", r: 4 }} connectNulls={false} />
        </ComposedChart>
      </ResponsiveContainer>

      {anoFuturo && (
        <p className="text-slate-500 text-xs mt-3 border-t border-slate-800 pt-3">
          Com base nos últimos {historico.length} anos, os atendimentos crescem a uma taxa de{" "}
          <strong className="text-slate-400">{crescimento >= 0 ? "+" : ""}{crescimento}% ao ano</strong>.
          Sem expansão da capacidade instalada, a demanda deve atingir{" "}
          <strong className="text-amber-400">{fmtNum(anoFuturo.valor_central)}</strong> atendimentos/ano em{" "}
          <strong>{anoFuturo.ano}</strong>.
        </p>
      )}
    </div>
  );
}
