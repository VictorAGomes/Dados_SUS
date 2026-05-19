import { useState } from "react";
import { Brain, BarChart3, AlertTriangle, ExternalLink, Info, TrendingUp } from "lucide-react";

import { useMunicipio } from "./hooks/useMunicipio.js";
import { usePrevalencia } from "./hooks/usePrevalencia.js";
import { useCustos } from "./hooks/useCustos.js";
import { useImpacto } from "./hooks/useImpacto.js";

import { MunicipioSearch } from "./components/Search/MunicipioSearch.jsx";
import { KPICards } from "./components/Prevalencia/KPICards.jsx";
import { ChartFaixaEtaria } from "./components/Prevalencia/ChartFaixaEtaria.jsx";
import { ChartSexo } from "./components/Prevalencia/ChartSexo.jsx";
import { ChartCobertura } from "./components/Prevalencia/ChartCobertura.jsx";
import { ChartTendencia } from "./components/Prevalencia/ChartTendencia.jsx";
import { ChartTaxaFaixa } from "./components/Prevalencia/ChartTaxaFaixa.jsx";
import { ParametrosPanel } from "./components/Custos/ParametrosPanel.jsx";
import { ChartComposicao } from "./components/Custos/ChartComposicao.jsx";
import { ChartCenarios } from "./components/Custos/ChartCenarios.jsx";
import { ChartComparativo } from "./components/Custos/ChartComparativo.jsx";
import { TabelaDetalhada } from "./components/Custos/TabelaDetalhada.jsx";
import { LoadingState } from "./components/shared/LoadingState.jsx";
import { PeriodoSelector, PERIODOS } from "./components/shared/PeriodoSelector.jsx";
import { ImpactoTab } from "./components/Impacto/ImpactoTab.jsx";

const TABS = [
  { id: "prevalencia", label: "Prevalência", icon: Brain },
  { id: "custos", label: "Custos", icon: BarChart3 },
  { id: "impacto", label: "Impacto", icon: TrendingUp },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("prevalencia");
  const [periodo, setPeriodo] = useState(PERIODOS[1]); // padrão: Últimos 3 anos

  const {
    query, suggestions, municipio, populacao,
    loading, loadingPop, error,
    handleQueryChange, selectMunicipio, clear, closeSuggestions,
  } = useMunicipio();

  const prev = usePrevalencia(populacao?.populacao);
  const { params, updateParam, resultado: custos } = useCustos(
    prev?.teaTotal,
    populacao?.populacao,
  );
  const { data: impacto, loading: loadingImpacto, error: errorImpacto } = useImpacto({
    municipio,
    periodo,
    ativo: activeTab === "impacto",
  });

  const hasData = municipio && populacao && prev;

  return (
    <div className="min-h-screen bg-navy-900">
      {/* Faixa de aviso metodológico global */}
      <div className="bg-amber-950/60 border-b border-amber-800/40 px-4 py-2 text-center">
        <p className="text-amber-300/80 text-[11px] flex items-center justify-center gap-1.5 flex-wrap">
          <Info size={11} className="flex-shrink-0" />
          <strong>Ferramenta de dimensionamento:</strong> exibe{" "}
          <strong>estimativas estatísticas</strong> baseadas no Censo 2022 — não contagens reais de diagnósticos.
          Para dados reais, consulte o{" "}
          <a
            href="https://datasus.saude.gov.br/acesso-a-informacao/producao-ambulatorial-sia-sus/"
            target="_blank"
            rel="noopener noreferrer"
            className="underline hover:text-amber-200"
          >
            DATASUS/TABNET
          </a>
          {" "}(SIA-SUS, CID F84).
        </p>
      </div>

      {/* Header */}
      <header className="border-b border-slate-800 bg-navy-800/80 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-1.5 rounded-lg bg-teal-500/20">
              <Brain size={20} className="text-teal-400" />
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-100 leading-tight">TEA Dashboard</h1>
              <p className="text-[10px] text-slate-500 leading-tight">Estimativas por município · SUS</p>
            </div>
          </div>
          <div className="flex-1 max-w-lg">
            <MunicipioSearch
              query={query}
              suggestions={suggestions}
              loading={loading}
              onChange={handleQueryChange}
              onSelect={selectMunicipio}
              onClear={clear}
              onCloseSuggestions={closeSuggestions}
            />
          </div>
          <a
            href="https://datasus.saude.gov.br/acesso-a-informacao/producao-ambulatorial-sia-sus/"
            target="_blank"
            rel="noopener noreferrer"
            className="hidden md:flex items-center gap-1.5 text-xs text-slate-500 hover:text-slate-300 transition-colors"
          >
            <ExternalLink size={12} />
            DATASUS
          </a>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {/* Loading */}
        {loadingPop && <LoadingState message="Buscando dados populacionais no IBGE Censo 2022..." />}

        {/* Error */}
        {error && (
          <div className="flex items-center gap-3 p-4 rounded-xl bg-red-950/40 border border-red-800/50 text-red-300 text-sm">
            <AlertTriangle size={16} />
            {error}
          </div>
        )}

        {/* Empty state */}
        {!municipio && !loadingPop && (
          <div className="flex flex-col items-center justify-center py-24 gap-6 text-center">
            <div className="p-6 rounded-2xl bg-navy-800 border border-slate-700">
              <Brain size={48} className="text-teal-400 mx-auto mb-4" />
              <h2 className="text-xl font-semibold text-slate-200 mb-2">
                Selecione um município
              </h2>
              <p className="text-slate-400 text-sm max-w-sm">
                Digite o nome de qualquer município brasileiro para visualizar estimativas de
                prevalência TEA e gastos municipais com autismo.
              </p>
            </div>
          </div>
        )}

        {/* Dashboard */}
        {hasData && (
          <>
            {/* Município header + controles */}
            <div className="flex flex-col gap-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h2 className="text-2xl font-bold text-slate-100">
                    {municipio.nome}
                    <span className="text-slate-500 text-lg font-normal ml-2">— {municipio.uf}</span>
                  </h2>
                  <p className="text-slate-500 text-sm font-mono">IBGE {municipio.codigoIbge}</p>
                </div>
                {/* Tabs */}
                <div className="flex gap-1 bg-navy-800 p-1 rounded-xl border border-slate-700">
                  {TABS.map(({ id, label, icon: Icon }) => (
                    <button
                      key={id}
                      onClick={() => setActiveTab(id)}
                      className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                        activeTab === id
                          ? "bg-teal-500 text-white"
                          : "text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      <Icon size={14} />
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Seletor de período */}
              <PeriodoSelector periodoId={periodo.id} onChange={setPeriodo} />
            </div>

            {/* Aviso tab-específico */}
            <div className="disclaimer-box flex items-start gap-2">
              <AlertTriangle size={13} className="flex-shrink-0 mt-0.5" />
              <span>
                <strong>Atenção:</strong> Estimativas calculadas aplicando taxas do{" "}
                <strong>Censo Demográfico 2022</strong> (IBGE) à população municipal.
                Não representam contagem real.{" "}
                {activeTab === "custos" && (
                  <>
                    O valor SIGTAP <strong>não representa o custo real</strong> — apenas o repasse federal.
                  </>
                )}
              </span>
            </div>

            {/* Tab: Prevalência */}
            {activeTab === "prevalencia" && (
              <div className="space-y-5">
                <KPICards municipio={municipio} populacao={populacao} prev={prev} />
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  <ChartFaixaEtaria porFaixa={prev.porFaixa} />
                  <ChartSexo teaMasculino={prev.teaMasculino} teaFeminino={prev.teaFeminino} />
                  <ChartTaxaFaixa porFaixa={prev.porFaixa} />
                  <ChartCobertura
                    teaTotal={prev.teaTotal}
                    coberturaSus={prev.coberturaSus}
                    semDiagnostico={prev.semDiagnostico}
                  />
                  <ChartTendencia tendencia={prev.tendencia} />
                </div>
              </div>
            )}

            {/* Tab: Impacto no Sistema */}
            {activeTab === "impacto" && (
              <ImpactoTab
                data={impacto}
                loading={loadingImpacto}
                error={errorImpacto}
                municipio={municipio}
                populacao={populacao}
                periodo={periodo}
              />
            )}

            {/* Tab: Custos */}
            {activeTab === "custos" && (
              <div className="grid grid-cols-1 lg:grid-cols-4 gap-5">
                {/* Painel de parâmetros — sidebar */}
                <div className="lg:col-span-1">
                  <ParametrosPanel params={params} updateParam={updateParam} />
                </div>

                {/* Gráficos */}
                <div className="lg:col-span-3 space-y-5">
                  {custos ? (
                    <>
                      {/* KPI de custo */}
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                        <div className="card">
                          <p className="text-slate-500 text-xs mb-1">Total estimado</p>
                          <p className="font-data text-2xl font-bold text-teal-400">
                            {new Intl.NumberFormat("pt-BR", {
                              style: "currency",
                              currency: "BRL",
                              maximumFractionDigits: 0,
                            }).format(custos.breakdown.total)}
                          </p>
                          <p className="text-slate-500 text-xs mt-1">
                            {params.referenciaCusto} · {custos.teaSus} atendidos SUS
                          </p>
                        </div>
                        <div className="card">
                          <p className="text-slate-500 text-xs mb-1">Custo per capita (TEA SUS)</p>
                          <p className="font-data text-2xl font-bold text-purple-400">
                            {new Intl.NumberFormat("pt-BR", {
                              style: "currency",
                              currency: "BRL",
                              maximumFractionDigits: 0,
                            }).format(custos.perCapitaTea)}
                          </p>
                          <p className="text-slate-500 text-xs mt-1">por paciente/ano</p>
                        </div>
                        <div className="card">
                          <p className="text-slate-500 text-xs mb-1">Distribuição por nível</p>
                          <div className="flex gap-2 flex-wrap mt-1">
                            <span className="font-data text-sm text-cyan-400">{custos.n1} N1</span>
                            <span className="text-slate-600">·</span>
                            <span className="font-data text-sm text-violet-400">{custos.n2} N2</span>
                            <span className="text-slate-600">·</span>
                            <span className="font-data text-sm text-pink-400">{custos.n3} N3</span>
                          </div>
                          <p className="text-slate-500 text-xs mt-1">de {custos.teaSus} no SUS</p>
                        </div>
                      </div>

                      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                        <ChartComposicao breakdown={custos.breakdown} />
                        <ChartCenarios cenarios={custos.cenarios} />
                      </div>

                      <ChartComparativo
                        breakdown={custos.breakdown}
                        populacao={populacao.populacao}
                        siopsTotal={0}
                      />

                      <TabelaDetalhada
                        breakdown={custos.breakdown}
                        teaSus={custos.teaSus}
                        populacao={populacao.populacao}
                      />
                    </>
                  ) : (
                    <LoadingState message="Calculando estimativa de custos..." />
                  )}
                </div>
              </div>
            )}
          </>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800 mt-12 py-6">
        <div className="max-w-7xl mx-auto px-4 text-center space-y-1">
          <p className="text-slate-600 text-xs">
            TEA Dashboard · Estimativas baseadas no Censo Demográfico 2022 (IBGE) e tabelas de referência clínica.
          </p>
          <p className="text-slate-700 text-xs">
            Esta plataforma NÃO é ferramenta de diagnóstico clínico e NÃO substitui dados reais do DATASUS para fins regulatórios.
          </p>
        </div>
      </footer>
    </div>
  );
}
