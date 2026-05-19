import { useMemo } from "react";
import { calcularPrevalencia } from "../utils/calculoTEA.js";

export function usePrevalencia(populacao) {
  return useMemo(() => {
    if (!populacao) return null;
    return calcularPrevalencia(populacao);
  }, [populacao]);
}
