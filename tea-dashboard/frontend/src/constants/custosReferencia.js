export const CUSTO_ANUAL = {
  SIGTAP: {
    suporte_1: 2400,
    suporte_2: 6000,
    suporte_3: 12000,
    label: "Tabela SUS (SIGTAP)",
    descricao: "Valores oficiais de repasse federal — subestimam o custo real",
    cor: "#3b82f6",
  },
  MERCADO: {
    suporte_1: 22000,
    suporte_2: 60000,
    suporte_3: 130000,
    label: "Mercado",
    descricao: "Valores reais praticados — referência mais realista para gestão",
    cor: "#10b981",
  },
  JUDICIALIZADO: {
    suporte_1: 35000,
    suporte_2: 90000,
    suporte_3: 200000,
    label: "Judicializado",
    descricao: "Inclui custo de ABA intensiva via ação judicial",
    cor: "#f59e0b",
  },
};

export const CUSTO_ESTRUTURAL = {
  capsi: 1_200_000,
  cer: 2_400_000,
  apae: 800_000,
};

export const CUSTO_MEDICAMENTOS = {
  suporte_1: 1200,
  suporte_2: 3600,
  suporte_3: 8400,
};

export const NIVEIS_SUPORTE = {
  suporte_1: { label: "Nível 1 (Leve)", cor: "#22d3ee" },
  suporte_2: { label: "Nível 2 (Moderado)", cor: "#818cf8" },
  suporte_3: { label: "Nível 3 (Severo)", cor: "#f472b6" },
};
