import { MapPin } from "lucide-react";

export function SuggestionList({ suggestions, onSelect, loading }) {
  if (!suggestions.length && !loading) return null;

  return (
    <div className="absolute top-full left-0 right-0 mt-1 z-50 bg-navy-800 border border-slate-600 rounded-xl shadow-2xl overflow-hidden max-h-80 overflow-y-auto">
      {loading && !suggestions.length && (
        <div className="px-4 py-3 text-slate-400 text-sm flex items-center gap-2">
          <div className="w-3 h-3 border border-teal-500 border-t-transparent rounded-full animate-spin flex-shrink-0" />
          Buscando municípios...
        </div>
      )}
      {suggestions.map((mun) => (
        <button
          key={mun.codigoIbge}
          onMouseDown={(e) => {
            // Use onMouseDown to fire before onBlur hides the list
            e.preventDefault();
            onSelect(mun);
          }}
          className="w-full flex items-center gap-3 px-4 py-2.5 hover:bg-navy-700
                     text-left transition-colors border-b border-slate-700/40 last:border-0"
        >
          <MapPin size={13} className="text-teal-400 flex-shrink-0" />
          <span className="text-slate-200 text-sm font-medium flex-1 min-w-0 break-words">{mun.nome}</span>
          <span className="text-slate-500 text-xs font-mono flex-shrink-0 ml-2">{mun.uf}</span>
        </button>
      ))}
    </div>
  );
}
