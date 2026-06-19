"""Estimativa de custos municipais com TEA."""

CUSTO_ANUAL = {
    "SIGTAP": {
        "suporte_1": 2400,
        "suporte_2": 6000,
        "suporte_3": 12000,
    },
    "MERCADO": {
        "suporte_1": 22000,
        "suporte_2": 60000,
        "suporte_3": 130000,
    },
    "JUDICIALIZADO": {
        "suporte_1": 35000,
        "suporte_2": 90000,
        "suporte_3": 200000,
    },
}

# Custo anual estimado de estrutura por equipamento
CUSTO_ESTRUTURAL = {
    "capsi": 1_200_000,     # custeio anual CAPS/CAPSi conveniado
    "cer": 2_400_000,       # CER conveniado
    "apae": 800_000,        # APAE conveniada
}

# Custo de medicamentos por nível de suporte (anual por paciente)
CUSTO_MEDICAMENTOS = {
    "suporte_1": 1200,
    "suporte_2": 3600,
    "suporte_3": 8400,
}


def calcular_custos(
    tea_total: int,
    populacao: int,
    nome: str,
    codigo_ibge: str,
    params: dict,
    siops_saude_mental: float,
) -> dict:
    cobertura = params.get("cobertura_sus", 0.38)
    p1 = params.get("nivel_suporte_1", 0.60)
    p2 = params.get("nivel_suporte_2", 0.30)
    p3 = params.get("nivel_suporte_3", 0.10)
    tem_capsi = params.get("tem_capsi", False)
    num_cers = params.get("num_cers", 0)
    tem_apae = params.get("tem_apae", False)
    ref = params.get("referencia_custo", "SIGTAP")
    taxa_jud = params.get("taxa_judicializacao", 0.05)

    tea_sus = round(tea_total * cobertura)
    n1 = round(tea_sus * p1)
    n2 = round(tea_sus * p2)
    n3 = max(0, tea_sus - n1 - n2)  # nunca negativo se p1+p2 > 1

    tabela = CUSTO_ANUAL[ref]

    # Ambulatorial
    ambulatorial = (
        n1 * tabela["suporte_1"]
        + n2 * tabela["suporte_2"]
        + n3 * tabela["suporte_3"]
    )

    # Internações (estimativa: 2% dos nível 3 internam por ano, 10 dias, R$800/dia)
    internacoes = round(n3 * 0.02 * 10 * 800)

    # Estrutural
    estrutural = 0
    if tem_capsi:
        estrutural += CUSTO_ESTRUTURAL["capsi"]
    estrutural += num_cers * CUSTO_ESTRUTURAL["cer"]
    if tem_apae:
        estrutural += CUSTO_ESTRUTURAL["apae"]

    # Medicamentos
    medicamentos = (
        n1 * CUSTO_MEDICAMENTOS["suporte_1"]
        + n2 * CUSTO_MEDICAMENTOS["suporte_2"]
        + n3 * CUSTO_MEDICAMENTOS["suporte_3"]
    )

    # Judicialização: os casos judicializados são um SUBCONJUNTO de tea_sus que já
    # foi contado em `ambulatorial` à tarifa de referência. O custo da via judicial
    # é o DELTA entre a tarifa judicial e a tarifa de referência (evita dupla contagem).
    casos_jud = round(tea_sus * taxa_jud)
    delta_jud_unit = max(0, CUSTO_ANUAL["JUDICIALIZADO"]["suporte_2"] - tabela["suporte_2"])
    judicializacao = casos_jud * delta_jud_unit

    total = ambulatorial + internacoes + estrutural + medicamentos + judicializacao

    estimativa_atual = {
        "referencia": ref,
        "total": total,
        "per_capita_tea": total / tea_sus if tea_sus > 0 else 0,
        "breakdown": {
            "ambulatorial": ambulatorial,
            "internacoes": internacoes,
            "estrutural": estrutural,
            "medicamentos": medicamentos,
            "judicializacao": judicializacao,
            "total": total,
        },
    }

    # Três cenários lado a lado
    cenarios = {}
    for cenario_ref in ["SIGTAP", "MERCADO", "JUDICIALIZADO"]:
        t = CUSTO_ANUAL[cenario_ref]
        amb = n1 * t["suporte_1"] + n2 * t["suporte_2"] + n3 * t["suporte_3"]
        # delta judicial sobre a tarifa do próprio cenário (0 quando o cenário já é o judicial)
        delta_c = max(0, CUSTO_ANUAL["JUDICIALIZADO"]["suporte_2"] - t["suporte_2"])
        jud_c = casos_jud * delta_c
        tot = amb + internacoes + estrutural + medicamentos + jud_c
        cenarios[cenario_ref] = {
            "total": tot,
            "per_capita_tea": tot / tea_sus if tea_sus > 0 else 0,
            "ambulatorial": amb,
        }

    alertas = _gerar_alertas(siops_saude_mental, total, populacao, params)

    return {
        "codigo_ibge": codigo_ibge,
        "nome": nome,
        "populacao": populacao,
        "tea_total": tea_total,
        "tea_sus": tea_sus,
        "parametros": params,
        "estimativa_atual": estimativa_atual,
        "cenarios": cenarios,
        "siops_saude_mental": siops_saude_mental,
        "siops_declarou": siops_saude_mental is not None and siops_saude_mental > 0,
        "alertas": alertas,
    }


def _gerar_alertas(siops: float, estimativa: float, populacao: int, params: dict) -> list:
    alertas = []

    if params.get("referencia_custo") == "SIGTAP":
        alertas.append({
            "tipo": "aviso",
            "mensagem": (
                "Valores SIGTAP representam apenas o repasse federal — "
                "não refletem o custo real do município. "
                "Use a referência 'Mercado' para estimativas mais realistas."
            ),
        })

    if siops and siops > 0 and estimativa > siops * 3:
        alertas.append({
            "tipo": "discrepancia",
            "mensagem": (
                f"Estimativa TEA (R$ {estimativa:,.0f}) é mais de 3× o gasto declarado "
                f"em Saúde Mental no SIOPS (R$ {siops:,.0f}). "
                "Isso pode indicar subfinanciamento ou subdiagnóstico."
            ),
        })

    if params.get("taxa_judicializacao", 0) > 0.15:
        alertas.append({
            "tipo": "atencao",
            "mensagem": "Taxa de judicialização acima de 15% é incomum. Verifique os dados locais.",
        })

    return alertas
