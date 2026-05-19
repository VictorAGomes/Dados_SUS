import { Activity, Users, TrendingUp, BarChart2 } from "lucide-react";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum } from "../../utils/formatters.js";

function KPI({ icon: Icon, label, value, sub, badge, color = "teal" }) {
  const colors = {
    teal: "text-teal-400", purple: "text-purple-400",
    blue: "text-blue-400", amber: "text-amber-400",
  };
  return (
    <div className="card flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <div className={`p-1.5 rounded-lg bg-navy-700 flex-shrink-0 ${colors[color]}`}>
          <Icon size={15} />
        </div>
        <span className="text-slate-400 text-xs leading-tight">{label}</span>
      </div>
      <p className={`font-data text-2xl font-bold leading-none ${colors[color]}`}>{value}</p>
      <div className="flex items-center gap-2 flex-wrap">
        {badge}
        {sub && <p className="text-slate-500 text-[10px]">{sub}</p>}
      </div>
    </div>
  );
}

export function KPIsAtendimento({ data }) {
  const badgeReal = <DataBadge tipo="real" fonte="SIA-SUS" />;
  const badgeCalc = <DataBadge tipo="calculado" fonte="SIA-SUS" />;
  const badgeEst = <DataBadge tipo="estimativa" fonte="SIA-SUS" />;

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      <KPI
        icon={Activity}
        label="Atendimentos no período"
        value={fmtNum(data.total_atendimentos)}
        sub={`${data.anos?.length} ano(s) · SIA-SUS F84`}
        badge={badgeReal}
        color="teal"
      />
      <KPI
        icon={TrendingUp}
        label="Média mensal"
        value={fmtNum(data.media_mensal, 1)}
        sub="atendimentos/mês"
        badge={badgeReal}
        color="blue"
      />
      <KPI
        icon={Users}
        label="Pacientes únicos estimados"
        value={fmtNum(data.pacientes_unicos)}
        sub={data.tem_cns ? "via CNS (dado real)" : "estimado por média nacional"}
        badge={data.tem_cns ? badgeReal : badgeEst}
        color="purple"
      />
      <KPI
        icon={BarChart2}
        label="Atend. por paciente/ano"
        value={fmtNum(data.media_por_paciente, 1)}
        sub="média nacional: 72"
        badge={badgeCalc}
        color="amber"
      />
    </div>
  );
}
