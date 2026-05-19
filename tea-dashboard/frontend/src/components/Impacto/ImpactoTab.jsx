import { AlertTriangle, Database, Loader2, ServerOff } from "lucide-react";
import { KPIsAtendimento } from "./KPIsAtendimento.jsx";
import { ChartAtendimentoMensal } from "./ChartAtendimentoMensal.jsx";
import { GapCobertura } from "./GapCobertura.jsx";
import { ChartTendenciaProjecao } from "./ChartTendenciaProjecao.jsx";
import { CustoInacao } from "./CustoInacao.jsx";
import { ComparativoRegional } from "./ComparativoRegional.jsx";

export function ImpactoTab({ data, loading, error, municipio, populacao, periodo }) {
  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4 text-center">
        <Loader2 size={32} className="text-teal-400 animate-spin" />
        <div>
          <p className="text-slate-300 font-medium">Carregando dados do SIA-SUS...</p>
          <p className="text-slate-500 text-sm mt-1">
            O PySUS está baixando os arquivos do DATASUS.
            Na primeira consulta para {municipio?.uf}, pode levar alguns minutos.
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    const isBackendDown =
      error.includes("fetch") || error.includes("Failed") || error.includes("NetworkError") ||
      error.includes("500") || error.includes("502") || error.includes("503");
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4 text-center">
        <ServerOff size={32} className="text-red-400" />
        <div>
          <p className="text-slate-300 font-medium">
            {isBackendDown ? "Backend não disponível" : "Erro ao carregar dados"}
          </p>
          <p className="text-slate-500 text-sm mt-1 max-w-md">
            {isBackendDown
              ? "O módulo de Impacto no Sistema requer o backend FastAPI + PostgreSQL. Inicie os serviços com docker-compose up."
              : error}
          </p>
          {isBackendDown && (
            <code className="block mt-3 text-xs bg-navy-800 border border-slate-700 rounded-lg px-4 py-2 text-slate-400 font-mono">
              cd tea-dashboard && docker-compose up
            </code>
          )}
        </div>
      </div>
    );
  }

  if (!data) return null;

  if (data.sem_dados) {
    return (
      <div className="flex flex-col items-center justify-center py-16 gap-4 text-center max-w-lg mx-auto">
        <Database size={32} className="text-slate-600" />
        <div>
          <p className="text-slate-300 font-medium">Sem registros encontrados</p>
          <p className="text-slate-500 text-sm mt-2">
            Nenhum atendimento SIA-SUS com CID F84 foi encontrado para{" "}
            <strong>{municipio?.nome}</strong> no período selecionado.
          </p>
          <p className="text-slate-600 text-xs mt-3">
            Isso pode indicar ausência de atendimentos registrados ou falha de registro no sistema.
            Verifique diretamente no{" "}
            <a
              href="https://datasus.saude.gov.br"
              target="_blank"
              rel="noopener noreferrer"
              className="underline text-slate-500 hover:text-slate-300"
            >
              DATASUS/TABNET
            </a>{" "}
            (SIA-SUS, filtro CID F84, grupo PS ou BPA-I).
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Disclaimer */}
      <div className="flex items-start gap-2 p-3 bg-emerald-950/30 border border-emerald-800/40 rounded-xl text-emerald-300/70 text-xs">
        <AlertTriangle size={12} className="flex-shrink-0 mt-0.5 text-emerald-400" />
        <span>
          Os dados desta aba são <strong className="text-emerald-400">reais</strong>, provenientes
          do SIA-SUS (grupos PS e PA), filtro CID F84. Fonte: DATASUS via PySUS.{" "}
          {!data.tem_cns && (
            <span className="text-amber-300/70">
              CNS não disponível para este período — pacientes únicos foram estimados por divisão do total de atendimentos pela média nacional (72/paciente/ano).
            </span>
          )}
        </span>
      </div>

      {/* Seção 1 — Volume de atendimentos */}
      <KPIsAtendimento data={data} />
      <ChartAtendimentoMensal serie={data.serie_mensal} />

      {/* Seção 2 — Gap de cobertura */}
      <GapCobertura
        data={data}
        municipioNome={municipio?.nome}
        periodo={periodo}
      />

      {/* Seção 3 — Tendência e projeção */}
      <ChartTendenciaProjecao
        historico={data.historico_anual}
        projecoes={data.projecoes}
        crescimento={data.crescimento_anual_pct}
      />

      {/* Seção 4 — Custo da inação */}
      {data.custo_inacao?.acoes_estimadas > 0 && (
        <CustoInacao custoInacao={data.custo_inacao} />
      )}

      {/* Seção 5 — Comparativo regional (lazy) */}
      <ComparativoRegional municipio={municipio} populacao={populacao?.populacao} />
    </div>
  );
}
