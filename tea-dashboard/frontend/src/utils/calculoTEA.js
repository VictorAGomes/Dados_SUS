import { TEA_RATES, AGE_DIST, COBERTURA_SUS, RAZAO_MASCULINO } from "../constants/taxasPrevalencia.js";

export function calcularPrevalencia(populacao) {
  if (!populacao || populacao <= 0) return null;

  let teaTotal = 0;
  const porFaixa = AGE_DIST.map(({ faixa, pct }) => {
    const popFaixa = Math.round(populacao * pct / 100);
    const taxa = TEA_RATES[faixa];

    const popMasc = Math.floor(popFaixa / 2);
    const popFem = popFaixa - popMasc;

    const teaMasc = Math.round(popMasc * taxa.masculino / 100);
    const teaFem = Math.round(popFem * taxa.feminino / 100);
    const teaFaixa = teaMasc + teaFem;
    teaTotal += teaFaixa;

    return {
      faixa,
      populacaoEstimada: popFaixa,
      teaMasculino: teaMasc,
      teaFeminino: teaFem,
      teaTotal: teaFaixa,
      taxaMasculino: taxa.masculino,
      taxaFeminino: taxa.feminino,
      taxaTotal: taxa.total,
    };
  });

  const teaMasculino = Math.round(teaTotal * RAZAO_MASCULINO);
  const teaFeminino = teaTotal - teaMasculino;
  const coberturaSus = Math.round(teaTotal * COBERTURA_SUS);
  const semDiagnostico = Math.round(teaTotal * COBERTURA_SUS);

  const tendencia = Array.from({ length: 7 }, (_, i) => ({
    ano: 2019 + i,
    diagnosticos: Math.round(coberturaSus * (0.65 + 0.06 * i)),
  }));

  return {
    teaTotal,
    teaMasculino,
    teaFeminino,
    porFaixa,
    coberturaSus,
    semDiagnostico,
    taxaGeral: ((teaTotal / populacao) * 100).toFixed(3),
    tendencia,
  };
}
