const BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Erro ${res.status}`);
  }
  return res.json();
}

export const api = {
  prevalencia: (codigoIbge) => request(`/prevalencia/${codigoIbge}`),

  atendimentos: (codigoIbge, uf, ano = 2023) =>
    request(`/municipios/${codigoIbge}/atendimentos?uf=${uf}&ano=${ano}`),

  internacoes: (codigoIbge, uf, ano = 2023) =>
    request(`/municipios/${codigoIbge}/internacoes?uf=${uf}&ano=${ano}`),

  estrutura: (codigoIbge, uf) =>
    request(`/municipios/${codigoIbge}/estrutura?uf=${uf}`),

  siops: (codigoIbge, populacao, ano = 2022) =>
    request(`/municipios/${codigoIbge}/siops?populacao=${populacao}&ano=${ano}`),

  estimativaCustos: (codigoIbge, params) =>
    request(`/custos/${codigoIbge}/estimativa`, {
      method: "POST",
      body: JSON.stringify(params),
    }),

  impacto: (codigoIbge, uf, anoInicio, anoFim, signal) =>
    request(`/impacto/${codigoIbge}?uf=${uf}&ano_inicio=${anoInicio}&ano_fim=${anoFim}`, { signal }),

  comparativoEstadual: (codigoIbge, uf, ano, populacao, signal) =>
    request(`/impacto/${codigoIbge}/comparativo-estadual?uf=${uf}&ano=${ano}&populacao_municipio=${populacao}`, { signal }),
};
