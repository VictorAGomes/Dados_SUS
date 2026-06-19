import { useState, useEffect } from "react";
import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from "recharts";
import { ChevronDown, Loader2 } from "lucide-react";
import { DataBadge } from "../shared/DataBadge.jsx";
import { api } from "../../services/api.js";
import { fmtNum } from "../../utils/formatters.js";

const PERIODOS = [2023, 2022, 2021];

export function ComparativoRegional({ municipio, populacao }) {
  const [aberto, setAberto] = useState(false);
  const [ano, setAno] = useState(2023);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!aberto || !municipio?.uf) return;
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    api.comparativoEstadual(municipio.codigoIbge, municipio.uf, ano, populacao ?? 0, controller.signal)
      .then((d) => { setData(d); setLoading(false); })
      .catch((e) => {
        if (e.name !== "AbortError") { setError(e.message); setLoading(false); }
      });
    return () => controller.abort();
  }, [aberto, municipio?.uf, municipio?.codigoIbge, ano]);

  const municipioSelecionado = data?.municipios?.find((m) => m.selecionado);
  const outrosMunicipios = data?.municipios?.filter((m) => !m.selecionado && m.total_atendimentos > 0) ?? [];

  return (
    <div className="card">
      <button
        className="w-full flex items-center justify-between"
        onClick={() => setAberto((v) => !v)}
      >
        <div className="flex items-center gap-3">
          <h3 className="section-title">Comparativo Regional — Estado {municipio?.uf}</h3>
          <DataBadge tipo="real" fonte="SIA-SUS" />
        </div>
        <ChevronDown size={16} className={`text-slate-400 transition-transform ${aberto ? "rotate-180" : ""}`} />
      </button>
      <p className="text-slate-500 text-xs mt-1">
        Posicionamento do município em relação ao estado (atendimentos por residência × população).
        Carregamento lazy — dados pesados.
      </p>

      {aberto && (
        <div className="mt-4 space-y-4">
          {/* Seletor de ano */}
          <div className="flex items-center gap-2">
            <span className="text-slate-500 text-xs">Ano:</span>
            {PERIODOS.map((a) => (
              <button
                key={a}
                onClick={() => setAno(a)}
                className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors border ${
                  ano === a
                    ? "bg-teal-500/20 text-teal-400 border-teal-500/40"
                    : "text-slate-400 border-transparent hover:border-slate-700 hover:text-slate-200"
                }`}
              >
                {a}
              </button>
            ))}
          </div>

          {loading && (
            <div className="flex items-center gap-3 py-8 justify-center text-slate-400 text-sm">
              <Loader2 size={16} className="animate-spin" />
              Carregando dados estaduais... (pode levar alguns minutos)
            </div>
          )}

          {error && (
            <div className="p-3 rounded-xl bg-red-950/40 border border-red-800/50 text-red-300 text-xs">
              Erro ao carregar: {error}
            </div>
          )}

          {data?.sem_dados && (
            <div className="p-4 text-center text-slate-500 text-sm">
              Sem registros SIA-SUS F84 encontrados para {municipio?.uf} em {ano}.
            </div>
          )}

          {!loading && !error && data && !data.sem_dados && (
            <>
              <p className="text-slate-500 text-xs">
                {outrosMunicipios.length + (municipioSelecionado ? 1 : 0)} municípios com registro ·
                Média estadual: <strong className="text-slate-400">{fmtNum(data.media_estadual)}</strong> atendimentos ·{" "}
                {municipioSelecionado && (
                  <span>
                    {municipio?.nome}:{" "}
                    <strong className={municipioSelecionado.total_atendimentos >= data.media_estadual ? "text-teal-400" : "text-amber-400"}>
                      {fmtNum(municipioSelecionado.total_atendimentos)}
                    </strong>
                    {" "}({municipioSelecionado.total_atendimentos >= data.media_estadual ? "acima" : "abaixo"} da média)
                  </span>
                )}
              </p>

              <ResponsiveContainer width="100%" height={300}>
                <ScatterChart margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis
                    dataKey="rank"
                    name="Ranking"
                    tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }}
                    axisLine={{ stroke: "#334155" }}
                    tickLine={false}
                    label={{ value: "Municípios (ord. por atendimentos)", fill: "#64748b", fontSize: 10, position: "insideBottom", offset: -4 }}
                  />
                  <YAxis
                    dataKey="total_atendimentos"
                    name="Atendimentos"
                    tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }}
                    axisLine={{ stroke: "#334155" }}
                    tickLine={false}
                    tickFormatter={fmtNum}
                    width={48}
                  />
                  <Tooltip
                    cursor={{ strokeDasharray: "3 3" }}
                    content={({ active, payload }) => {
                      if (!active || !payload?.length) return null;
                      const d = payload[0]?.payload;
                      return (
                        <div style={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8, padding: "8px 12px" }}>
                          <p style={{ color: d.selecionado ? "#2dd4bf" : "#94a3b8", fontSize: 11, fontFamily: "JetBrains Mono", marginBottom: 4 }}>
                            {d.codigo_6dig}
                            {d.selecionado ? " ← selecionado" : ""}
                          </p>
                          <p style={{ color: "#e2e8f0", fontSize: 12 }}>
                            {fmtNum(d.total_atendimentos)} atendimentos
                          </p>
                        </div>
                      );
                    }}
                  />
                  <ReferenceLine
                    y={data.media_estadual}
                    stroke="#475569"
                    strokeDasharray="4 4"
                    label={{ value: "média estadual", fill: "#64748b", fontSize: 9, position: "insideTopRight" }}
                  />
                  {/* Outros municípios */}
                  <Scatter
                    name="Municípios do estado"
                    data={outrosMunicipios.map((m, i) => ({ ...m, rank: i + 1 }))}
                    fill="#334155"
                    fillOpacity={0.7}
                  />
                  {/* Município selecionado destacado */}
                  {municipioSelecionado && (
                    <Scatter
                      name={municipio?.nome}
                      data={[{ ...municipioSelecionado, rank: outrosMunicipios.length + 1 }]}
                      fill="#2dd4bf"
                      r={7}
                    />
                  )}
                </ScatterChart>
              </ResponsiveContainer>
            </>
          )}
        </div>
      )}
    </div>
  );
}
