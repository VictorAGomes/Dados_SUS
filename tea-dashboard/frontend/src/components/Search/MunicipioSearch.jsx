import { useRef, useEffect } from "react";
import { Search, X } from "lucide-react";
import { SuggestionList } from "./SuggestionList.jsx";

export function MunicipioSearch({ query, suggestions, loading, onChange, onSelect, onClear }) {
  const containerRef = useRef(null);

  useEffect(() => {
    function handleClick(e) {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        // close suggestions without clearing — handled by parent
      }
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  return (
    <div ref={containerRef} className="relative w-full max-w-xl">
      <div className="relative">
        <Search size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
        <input
          type="text"
          value={query}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Digite o nome do município..."
          className="input-field pl-10 pr-10"
          autoComplete="off"
        />
        {query && (
          <button
            onClick={onClear}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200 transition-colors"
          >
            <X size={16} />
          </button>
        )}
      </div>
      <SuggestionList suggestions={suggestions} onSelect={onSelect} loading={loading} />
    </div>
  );
}
