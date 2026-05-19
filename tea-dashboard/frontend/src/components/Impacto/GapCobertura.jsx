import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from "recharts";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum } from "../../utils/formatters.js";

export function GapCobertura({ data, municipioNome, periodo }) {
  const { tea_total_estimado, pacientes_unicos, com_regular, com_intensivo,
    gap_absoluto, gap_pct, atend_adicionais_necessarios, anos } = data;

  const niveisData = [
    { nome: "Estimativa TEA total", valor: tea_total_estimado, cor: "#475569", tipo: "estimativa" },
    { nome: "Com registro SIA-SUS", valor: pacientes_unicos, cor: "#2dd4bf", tipo: "real" },
    { nome: "Atend. regular (≥24/ano)", valor: com_regular, cor: "#818cf8", tipo: "real" },
    { nome: "Atend. intensivo (≥60/ano)", valor: com_intensivo, cor: "#f472b6", tipo: "real" },
  ];

  const anoInicio = anos?.[0];
  const anoFim = anos?.[anos?.length - 1];
  const periodoStr = anoInicio === anoFim ? `${anoInicio}` : `${anoInicio}–${anoFim}`;

  return (
    <div className="card space-y-5">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="section-title">Gap de Cobertura — Demanda Reprimida</h3>
        <div className="flex gap-2 flex-wrap">
          <DataBadge tipo="estimativa" fonte="Censo 2022" />
          <DataBadge tipo="real" fonte="SIA-SUS" />
        </div>
      </div>

      {/* KPIs de gap */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-red-950/30 border border-red-800/40 rounded-xl p-4">
          <p className="text-red-400/70 text-xs mb-1">Gap absoluto</p>
          <p className="font-data text-3xl font-bold text-red-400">{fmtNum(gap_absoluto)}</p>
          <p className="text-slate-500 text-[10px] mt-1">pessoas sem atendimento registrado</p>
        </div>
        <div className="bg-amber-950/30 border border-amber-800/40 rounded-xl p-4">
          <p className="text-amber-400/70 text-xs mb-1">Não atendidos</p>
          <p className="font-data text-3xl font-bold text-amber-400">{gap_pct}%</p>
          <p className="text-slate-500 text-[10px] mt-1">da estimativa de prevalência</p>
        </div>
        <div className="bg-purple-950/30 border border-purple-800/40 rounded-xl p-4">
          <p className="text-purple-400/70 text-xs mb-1">Atendimentos necessários/ano</p>
          <p className="font-data text-3xl font-bold text-purple-400">{fmtNum(atend_adicionais_necessarios)}</p>
          <p className="text-slate-500 text-[10px] mt-1">para zerar o gap (frequência atual)</p>
        </div>
      </div>

      {/* Gráfico de funil */}
      <ResponsiveContainer width="100%" height={200}>
        <BarChart
          layout="vertical"
          data={niveisData}
          margin={{ top: 4, right: 16, left: 8, bottom: 4 }}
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
            dataKey="nome"
            width={160}
            tick={{ fill: "#94a3b8", fontSize: 10 }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            formatter={(v) => [fmtNum(v), "Pessoas"]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            itemStyle={{ color: "#e2e8f0", fontSize: 12 }}
          />
          <Bar dataKey="valor" radius={[0, 4, 4, 0]} barSize={22}>
            {niveisData.map((d, i) => <Cell key={i} fill={d.cor} fillOpacity={0.85} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      {/* Texto interpretativo */}
      <div className="bg-navy-800/60 border border-slate-700/50 rounded-xl p-4 text-slate-300 text-sm leading-relaxed">
        <p>
          O município de <strong className="text-slate-100">{municipioNome}</strong> tem estimativa
          de <strong className="text-purple-400">{fmtNum(tea_total_estimado)}</strong> pessoas com TEA.
          No período de <strong>{periodoStr}</strong>, foram registrados{" "}
          <strong className="text-teal-400">{fmtNum(data.total_atendimentos)}</strong> atendimentos
          para <strong className="text-teal-400">{fmtNum(pacientes_unicos)}</strong> pacientes
          {data.tem_cns ? " únicos" : " estimados"} no SIA-SUS.
        </p>
        <p className="mt-2">
          Isso representa uma cobertura estimada de{" "}
          <strong className="text-amber-400">{100 - gap_pct}%</strong> da população com TEA, com um
          gap de aproximadamente <strong className="text-red-400">{fmtNum(gap_absoluto)}</strong> pessoas
          sem atendimento registrado.
        </p>
        <p className="mt-2">
          Para atender esse gap com a frequência mínima recomendada pelo Ministério da Saúde
          (2×/semana por especialidade), seriam necessários aproximadamente{" "}
          <strong className="text-purple-400">{fmtNum(atend_adicionais_necessarios)}</strong> atendimentos
          adicionais por ano.
        </p>
      </div>
    </div>
  );
}
