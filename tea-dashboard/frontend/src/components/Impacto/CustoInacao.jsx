import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { AlertTriangle } from "lucide-react";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum } from "../../utils/formatters.js";

const fmtBRL = (v) =>
  new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(v);

export function CustoInacao({ custoInacao }) {
  const { acoes_estimadas, custo_regular_ano, custo_judicial_ano, diferenca } = custoInacao;

  const chartData = [
    { nome: "Atender regularmente", valor: custo_regular_ano, cor: "#2dd4bf" },
    { nome: "Via judicialização", valor: custo_judicial_ano, cor: "#ef4444" },
  ];

  return (
    <div className="card space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="section-title">Custo da Inação — Estimativa de Judicialização</h3>
        <DataBadge tipo="estimativa" fonte="NATJUS/CNJ + SIA-SUS" />
      </div>
      <p className="text-slate-500 text-xs">
        Municípios sem estrutura adequada para TEA enfrentam crescente judicialização.
        Esta seção estima o custo adicional comparado ao atendimento regular.
        Baseado em <strong>{acoes_estimadas}</strong> ações judiciais estimadas
        (8% dos casos não atendidos).
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-teal-950/30 border border-teal-800/40 rounded-xl p-4">
          <p className="text-teal-400/70 text-xs mb-1">Custo de atender regularmente</p>
          <p className="font-data text-xl font-bold text-teal-400">{fmtBRL(custo_regular_ano)}</p>
          <p className="text-slate-500 text-[10px] mt-1">por ano (sessões via SUS)</p>
        </div>
        <div className="bg-red-950/30 border border-red-800/40 rounded-xl p-4">
          <p className="text-red-400/70 text-xs mb-1">Custo estimado via judicial</p>
          <p className="font-data text-xl font-bold text-red-400">{fmtBRL(custo_judicial_ano)}</p>
          <p className="text-slate-500 text-[10px] mt-1">multiplicador 4× (NATJUS/CNJ)</p>
        </div>
        <div className="bg-amber-950/30 border border-amber-800/40 rounded-xl p-4">
          <p className="text-amber-400/70 text-xs mb-1">Custo adicional da inação</p>
          <p className="font-data text-xl font-bold text-amber-400">{fmtBRL(diferenca)}</p>
          <p className="text-slate-500 text-[10px] mt-1">judicializar custa {fmtBRL(diferenca)} a mais/ano</p>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={180}>
        <BarChart data={chartData} margin={{ top: 4, right: 16, left: 8, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey="nome" tick={{ fill: "#94a3b8", fontSize: 11 }} axisLine={{ stroke: "#334155" }} tickLine={false} />
          <YAxis tickFormatter={(v) => `R$${fmtNum(v)}`} tick={{ fill: "#94a3b8", fontSize: 10, fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "#334155" }} tickLine={false} width={72} />
          <Tooltip
            formatter={(v) => [fmtBRL(v), "Custo anual estimado"]}
            contentStyle={{ background: "#0d1526", border: "1px solid #334155", borderRadius: 8 }}
            itemStyle={{ color: "#e2e8f0" }}
          />
          <Bar dataKey="valor" radius={[4, 4, 0, 0]} barSize={60}>
            {chartData.map((d, i) => <Cell key={i} fill={d.cor} fillOpacity={0.8} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      <div className="flex items-start gap-2 p-3 bg-amber-950/20 border border-amber-800/30 rounded-xl text-amber-300/70 text-xs">
        <AlertTriangle size={12} className="flex-shrink-0 mt-0.5" />
        <span>
          Esta estimativa usa taxas médias nacionais de judicialização. O número real de ações no
          seu município pode ser obtido no portal do CNJ (cnj.jus.br).
        </span>
      </div>
    </div>
  );
}
