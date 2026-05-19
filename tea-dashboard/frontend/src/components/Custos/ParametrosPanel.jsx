import { Settings2, Info } from "lucide-react";
import { CUSTO_ANUAL } from "../../constants/custosReferencia.js";
import { fmtPct } from "../../utils/formatters.js";

function Slider({ label, value, min, max, step = 0.01, onChange, fmt }) {
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex justify-between items-center">
        <label className="text-slate-400 text-xs">{label}</label>
        <span className="font-data text-sm text-teal-400">{fmt ? fmt(value) : value}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full h-1.5 rounded-full appearance-none cursor-pointer
                   bg-slate-700 accent-teal-400"
      />
      <div className="flex justify-between text-[10px] text-slate-600 font-mono">
        <span>{fmt ? fmt(min) : min}</span>
        <span>{fmt ? fmt(max) : max}</span>
      </div>
    </div>
  );
}

function Toggle({ label, value, onChange }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-slate-400 text-xs">{label}</span>
      <button
        onClick={() => onChange(!value)}
        className={`relative w-10 h-5 rounded-full transition-colors ${
          value ? "bg-teal-500" : "bg-slate-700"
        }`}
      >
        <span
          className={`absolute top-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform ${
            value ? "translate-x-5" : "translate-x-0.5"
          }`}
        />
      </button>
    </div>
  );
}

export function ParametrosPanel({ params, updateParam }) {
  const totalNiveis = params.nivelSuporte1 + params.nivelSuporte2 + params.nivelSuporte3;
  const nivelWarning = Math.abs(totalNiveis - 1) > 0.01;

  return (
    <div className="card space-y-5">
      <div className="flex items-center gap-2 mb-1">
        <Settings2 size={16} className="text-teal-400" />
        <h3 className="section-title">Parâmetros do Cenário</h3>
      </div>

      {/* Cobertura SUS */}
      <div className="space-y-3">
        <p className="text-xs text-slate-500 uppercase tracking-wider">Cobertura e Suporte</p>
        <Slider
          label="Cobertura SUS"
          value={params.coberturaSus}
          min={0.1}
          max={0.8}
          onChange={(v) => updateParam("coberturaSus", v)}
          fmt={(v) => fmtPct(v * 100)}
        />
        <Slider
          label="Suporte Nível 1 (Leve)"
          value={params.nivelSuporte1}
          min={0}
          max={1}
          onChange={(v) => updateParam("nivelSuporte1", v)}
          fmt={(v) => fmtPct(v * 100)}
        />
        <Slider
          label="Suporte Nível 2 (Moderado)"
          value={params.nivelSuporte2}
          min={0}
          max={1}
          onChange={(v) => updateParam("nivelSuporte2", v)}
          fmt={(v) => fmtPct(v * 100)}
        />
        <Slider
          label="Suporte Nível 3 (Severo)"
          value={params.nivelSuporte3}
          min={0}
          max={1}
          onChange={(v) => updateParam("nivelSuporte3", v)}
          fmt={(v) => fmtPct(v * 100)}
        />
        {nivelWarning && (
          <p className="text-amber-400 text-xs flex items-center gap-1">
            <Info size={11} />
            Soma dos níveis ≠ 100% ({fmtPct(totalNiveis * 100)})
          </p>
        )}
      </div>

      {/* Infraestrutura */}
      <div className="space-y-3">
        <p className="text-xs text-slate-500 uppercase tracking-wider">Infraestrutura</p>
        <Toggle
          label="Possui CAPSi"
          value={params.temCapsi}
          onChange={(v) => updateParam("temCapsi", v)}
        />
        <Toggle
          label="Possui APAE conveniada"
          value={params.temApae}
          onChange={(v) => updateParam("temApae", v)}
        />
        <div className="flex items-center justify-between">
          <span className="text-slate-400 text-xs">Nº de CERs conveniados</span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => updateParam("numCers", Math.max(0, params.numCers - 1))}
              className="w-6 h-6 rounded bg-navy-700 text-slate-300 hover:bg-navy-600 text-sm"
            >
              −
            </button>
            <span className="font-data text-teal-400 w-4 text-center">{params.numCers}</span>
            <button
              onClick={() => updateParam("numCers", params.numCers + 1)}
              className="w-6 h-6 rounded bg-navy-700 text-slate-300 hover:bg-navy-600 text-sm"
            >
              +
            </button>
          </div>
        </div>
      </div>

      {/* Referência de custo */}
      <div className="space-y-2">
        <p className="text-xs text-slate-500 uppercase tracking-wider">Referência de Custo</p>
        <div className="space-y-2">
          {Object.entries(CUSTO_ANUAL).map(([key, cfg]) => (
            <button
              key={key}
              onClick={() => updateParam("referenciaCusto", key)}
              className={`w-full text-left px-3 py-2.5 rounded-lg border text-xs transition-colors ${
                params.referenciaCusto === key
                  ? "border-teal-500 bg-teal-950/40 text-teal-300"
                  : "border-slate-700 bg-navy-700 text-slate-400 hover:border-slate-600"
              }`}
            >
              <div className="flex items-center gap-2 mb-0.5">
                <span className="w-2 h-2 rounded-full" style={{ background: cfg.cor }} />
                <span className="font-medium">{cfg.label}</span>
              </div>
              <p className="text-[10px] opacity-70 ml-4">{cfg.descricao}</p>
            </button>
          ))}
        </div>
      </div>

      {/* Judicialização */}
      <Slider
        label="Taxa de Judicialização"
        value={params.taxaJudicializacao}
        min={0}
        max={0.3}
        onChange={(v) => updateParam("taxaJudicializacao", v)}
        fmt={(v) => fmtPct(v * 100)}
      />
    </div>
  );
}
