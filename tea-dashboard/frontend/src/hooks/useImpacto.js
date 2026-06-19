import { useState, useEffect, useRef } from "react";
import { api } from "../services/api.js";

export function useImpacto({ municipio, periodo, ativo }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const abortRef = useRef(null);

  useEffect(() => {
    if (!ativo || !municipio?.codigoIbge || !municipio?.uf || !periodo) return;

    abortRef.current?.abort();
    abortRef.current = new AbortController();

    setLoading(true);
    setError(null);
    setData(null);

    api.impacto(municipio.codigoIbge, municipio.uf, periodo.anoInicio, periodo.anoFim, abortRef.current.signal)
      .then((d) => { setData(d); setLoading(false); })
      .catch((e) => {
        if (e.name !== "AbortError") {
          setError(e.message);
          setLoading(false);
        }
      });

    return () => abortRef.current?.abort();
  }, [ativo, municipio?.codigoIbge, municipio?.uf, periodo?.id]);

  return { data, loading, error };
}
