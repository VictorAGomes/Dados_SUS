"""Cálculo de prevalência TEA baseado em taxas do Censo 2022 (IBGE)."""

TEA_RATES = {
    "0-4":   {"masculino": 2.9, "feminino": 1.2, "total": 2.1},
    "5-9":   {"masculino": 3.8, "feminino": 1.3, "total": 2.6},
    "10-14": {"masculino": 2.7, "feminino": 1.1, "total": 1.9},
    "15-19": {"masculino": 1.8, "feminino": 0.8, "total": 1.3},
    "20-29": {"masculino": 1.1, "feminino": 0.9, "total": 1.0},
    "30-39": {"masculino": 1.0, "feminino": 0.8, "total": 0.9},
    "40-49": {"masculino": 0.9, "feminino": 0.9, "total": 0.9},
    "50-59": {"masculino": 0.8, "feminino": 0.9, "total": 0.85},
    "60+":   {"masculino": 0.8, "feminino": 0.8, "total": 0.8},
}

AGE_DIST = [
    {"faixa": "0-4",   "pct": 6.8},
    {"faixa": "5-9",   "pct": 7.1},
    {"faixa": "10-14", "pct": 7.8},
    {"faixa": "15-19", "pct": 8.0},
    {"faixa": "20-29", "pct": 15.2},
    {"faixa": "30-39", "pct": 14.8},
    {"faixa": "40-49", "pct": 13.1},
    {"faixa": "50-59", "pct": 11.2},
    {"faixa": "60+",   "pct": 16.0},
]

# 38% dos casos recebem atendimento no SUS (SIA-SUS 2021)
COBERTURA_SUS = 0.38
# Razão M:F = 1.4:1 (nacional)
RAZAO_MASCULINO = 1.4 / 2.4
RAZAO_FEMININO = 1.0 / 2.4


def calcular_prevalencia(populacao: int, nome: str, codigo_ibge: str) -> dict:
    por_faixa = []
    tea_total = 0

    for item in AGE_DIST:
        faixa = item["faixa"]
        pop_faixa = round(populacao * item["pct"] / 100)
        taxa = TEA_RATES[faixa]

        # Distribuição 50/50 por sexo (aproximação sem dado municipal)
        pop_masc = pop_faixa // 2
        pop_fem = pop_faixa - pop_masc

        tea_masc = round(pop_masc * taxa["masculino"] / 100)
        tea_fem = round(pop_fem * taxa["feminino"] / 100)
        tea_faixa = tea_masc + tea_fem

        por_faixa.append({
            "faixa": faixa,
            "populacao_estimada": pop_faixa,
            "tea_masculino": tea_masc,
            "tea_feminino": tea_fem,
            "tea_total": tea_faixa,
            "taxa_masculino": taxa["masculino"],
            "taxa_feminino": taxa["feminino"],
            "taxa_total": taxa["total"],
        })
        tea_total += tea_faixa

    tea_masculino = round(tea_total * RAZAO_MASCULINO)
    tea_feminino = tea_total - tea_masculino
    cobertura_sus = round(tea_total * COBERTURA_SUS)
    # Complemento da cobertura SUS: estimados que NÃO são atendidos no SUS
    sem_diagnostico = tea_total - cobertura_sus

    taxa_geral = (tea_total / populacao * 100) if populacao > 0 else 0.0

    # Tendência estimada de diagnósticos 2019-2025
    # Crescimento ~8% ao ano (aumento de conscientização e acesso a diagnóstico)
    tendencia = []
    for i, ano in enumerate(range(2019, 2026)):
        fator = 0.65 + 0.06 * i  # cresce de 65% do atual até ~100%
        tendencia.append({"ano": ano, "diagnosticos": round(cobertura_sus * fator)})

    return {
        "codigo_ibge": codigo_ibge,
        "nome": nome,
        "populacao": populacao,
        "tea_total": tea_total,
        "tea_masculino": tea_masculino,
        "tea_feminino": tea_feminino,
        "por_faixa": por_faixa,
        "cobertura_sus_estimada": cobertura_sus,
        "sem_diagnostico_estimado": sem_diagnostico,
        "taxa_prevalencia_geral": round(taxa_geral, 3),
        "tendencia_diagnosticos": tendencia,
    }
