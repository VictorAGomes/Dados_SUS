import { useState, useCallback, useRef } from "react";
import { searchMunicipios, fetchPopulacao } from "../services/ibge.js";

export function useMunicipio() {
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [municipio, setMunicipio] = useState(null);
  const [populacao, setPopulacao] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingPop, setLoadingPop] = useState(false);
  const [error, setError] = useState(null);
  const debounceRef = useRef(null);

  const handleQueryChange = useCallback((value) => {
    setQuery(value);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    if (value.length < 2) {
      setSuggestions([]);
      return;
    }
    debounceRef.current = setTimeout(async () => {
      setLoading(true);
      setError(null);
      try {
        const results = await searchMunicipios(value);
        setSuggestions(results);
      } catch (e) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    }, 350);
  }, []);

  const selectMunicipio = useCallback(async (mun) => {
    setMunicipio(mun);
    setSuggestions([]);
    setQuery(`${mun.nome} — ${mun.uf}`);
    setLoadingPop(true);
    setError(null);
    try {
      const pop = await fetchPopulacao(mun.codigoIbge);
      setPopulacao(pop);
    } catch (e) {
      setError("Não foi possível obter a população do município.");
    } finally {
      setLoadingPop(false);
    }
  }, []);

  const clear = useCallback(() => {
    setQuery("");
    setSuggestions([]);
    setMunicipio(null);
    setPopulacao(null);
    setError(null);
  }, []);

  const closeSuggestions = useCallback(() => setSuggestions([]), []);

  return {
    query,
    suggestions,
    municipio,
    populacao,
    loading,
    loadingPop,
    error,
    handleQueryChange,
    selectMunicipio,
    clear,
    closeSuggestions,
  };
}
