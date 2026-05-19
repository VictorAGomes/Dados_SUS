import { MapPin } from "lucide-react";

export function SuggestionList({ suggestions, onSelect, loading }) {
  if (!suggestions.length && !loading) return null;

  return (
    <div className="absolute top-full left-0 right-0 mt-1 z-50 bg-navy-800 border border-slate-600 rounded-xl shadow-2xl overflow-hidden">
      {loading && (
        <div className="px-4 py-3 text-slate-400 text-sm flex items-center gap-2">
          <div className="w-3 h-3 border border-teal-500 border-t-transparent rounded-full animate-spin" />
          Buscando...
        </div>
      )}
      {suggestions.map((mun) => (
        <button
          key={mun.codigoIbge}
          onClick={() => onSelect(mun)}
          className="w-full flex items-center gap-3 px-4 py-3 hover:bg-navy-700
                     text-left transition-colors border-b border-slate-700/50 last:border-0"
        >
          <MapPin size={14} className="text-teal-400 flex-shrink-0" />
          <span className="text-slate-200 text-sm font-medium flex-1">{mun.nome}</span>
          <span className="text-slate-500 text-xs font-mono">{mun.uf}</span>
          <span className="text-slate-600 text-[10px] font-mono">{mun.codigoIbge}</span>
        </button>
      ))}
    </div>
  );
}
