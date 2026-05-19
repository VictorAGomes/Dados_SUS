import { Users, UserCheck, Activity, Eye, EyeOff } from "lucide-react";
import { DataBadge } from "../shared/DataBadge.jsx";
import { fmtNum, fmtPct } from "../../utils/formatters.js";

function KPICard({ icon: Icon, label, value, sub, badge, color = "teal" }) {
  const colors = {
    teal: "text-teal-400",
    purple: "text-purple-400",
    blue: "text-blue-400",
    amber: "text-amber-400",
    red: "text-red-400",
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

export function KPICards({ municipio, populacao, prev }) {
  if (!prev) return null;

  return (
    <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
      <KPICard
        icon={Users}
        label="População total"
        value={fmtNum(populacao?.populacao)}
        sub="Censo 2022"
        color="teal"
        badge={<DataBadge tipo="real" fonte="IBGE Censo 2022" />}
      />
      <KPICard
        icon={Activity}
        label="Estimativa TEA"
        value={fmtNum(prev.teaTotal)}
        sub={`${fmtPct(prev.taxaGeral)} da população`}
        color="purple"
        badge={<DataBadge tipo="estimativa" fonte="Taxas Censo 2022 × Pop." />}
      />
      <KPICard
        icon={UserCheck}
        label="Masculino / Feminino"
        value={`${fmtNum(prev.teaMasculino)} / ${fmtNum(prev.teaFeminino)}`}
        sub="Razão 1,4:1 (nacional)"
        color="blue"
        badge={<DataBadge tipo="estimativa" fonte="Razão nacional M:F" />}
      />
      <KPICard
        icon={Eye}
        label="Atendidos no SUS"
        value={fmtNum(prev.coberturaSus)}
        sub="≈38% dos casos estimados"
        color="amber"
        badge={<DataBadge tipo="estimativa" fonte="SIA-SUS 2021" />}
      />
      <KPICard
        icon={EyeOff}
        label="Sem diagnóstico"
        value={fmtNum(prev.semDiagnostico)}
        sub="Subdiagnóstico estimado"
        color="red"
        badge={<DataBadge tipo="estimativa" fonte="Estimativa metodológica" />}
      />
    </div>
  );
}
