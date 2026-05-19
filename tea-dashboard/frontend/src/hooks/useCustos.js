import { useState, useMemo } from "react";
import { calcularCustos } from "../utils/calculoCustos.js";

const DEFAULT_PARAMS = {
  coberturaSus: 0.38,
  nivelSuporte1: 0.60,
  nivelSuporte2: 0.30,
  nivelSuporte3: 0.10,
  temCapsi: false,
  numCers: 0,
  temApae: false,
  referenciaCusto: "SIGTAP",
  taxaJudicializacao: 0.05,
};

export function useCustos(teaTotal, populacao) {
  const [params, setParams] = useState(DEFAULT_PARAMS);

  const updateParam = (key, value) => {
    setParams((prev) => ({ ...prev, [key]: value }));
  };

  const resultado = useMemo(() => {
    if (!teaTotal || !populacao) return null;
    return calcularCustos(teaTotal, populacao, params);
  }, [teaTotal, populacao, params]);

  return { params, updateParam, resultado };
}
