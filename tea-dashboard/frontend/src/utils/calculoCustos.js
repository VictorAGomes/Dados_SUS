import { CUSTO_ANUAL, CUSTO_ESTRUTURAL, CUSTO_MEDICAMENTOS } from "../constants/custosReferencia.js";

export function calcularCustos(teaTotal, populacao, params) {
  const {
    coberturaSus = 0.38,
    nivelSuporte1 = 0.60,
    nivelSuporte2 = 0.30,
    nivelSuporte3 = 0.10,
    temCapsi = false,
    numCers = 0,
    temApae = false,
    referenciaCusto = "SIGTAP",
    taxaJudicializacao = 0.05,
  } = params;

  const teaSus = Math.round(teaTotal * coberturaSus);
  const n1 = Math.round(teaSus * nivelSuporte1);
  const n2 = Math.round(teaSus * nivelSuporte2);
  const n3 = teaSus - n1 - n2;

  function calcAmb(ref) {
    const t = CUSTO_ANUAL[ref];
    return n1 * t.suporte_1 + n2 * t.suporte_2 + n3 * t.suporte_3;
  }

  const ambulatorial = calcAmb(referenciaCusto);
  const internacoes = Math.round(n3 * 0.02 * 10 * 800);

  let estrutural = 0;
  if (temCapsi) estrutural += CUSTO_ESTRUTURAL.capsi;
  estrutural += numCers * CUSTO_ESTRUTURAL.cer;
  if (temApae) estrutural += CUSTO_ESTRUTURAL.apae;

  const medicamentos =
    n1 * CUSTO_MEDICAMENTOS.suporte_1 +
    n2 * CUSTO_MEDICAMENTOS.suporte_2 +
    n3 * CUSTO_MEDICAMENTOS.suporte_3;

  const casosJud = Math.round(teaSus * taxaJudicializacao);
  const judicializacao = casosJud * CUSTO_ANUAL.JUDICIALIZADO.suporte_2;

  const total = ambulatorial + internacoes + estrutural + medicamentos + judicializacao;

  const cenarios = ["SIGTAP", "MERCADO", "JUDICIALIZADO"].map((ref) => ({
    referencia: ref,
    label: CUSTO_ANUAL[ref].label,
    cor: CUSTO_ANUAL[ref].cor,
    ambulatorial: calcAmb(ref),
    internacoes,
    estrutural,
    medicamentos,
    judicializacao,
    total: calcAmb(ref) + internacoes + estrutural + medicamentos + judicializacao,
  }));

  return {
    teaSus,
    n1, n2, n3,
    breakdown: { ambulatorial, internacoes, estrutural, medicamentos, judicializacao, total },
    cenarios,
    perCapitaTea: teaSus > 0 ? total / teaSus : 0,
  };
}
