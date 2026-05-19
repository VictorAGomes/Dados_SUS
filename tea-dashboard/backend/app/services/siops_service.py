"""
Serviço SIOPS — gastos declarados pelos municípios em Saúde Mental (subfunção 302).

O SIOPS é declaratório. Valores zero indicam não-declaração. Valores muito altos
ou muito baixos podem ser erros de digitação — implementamos alertas para outliers.
"""
import httpx
import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.cache import pg_cache_get, pg_cache_set

logger = logging.getLogger(__name__)

# Média nacional de gasto per capita em saúde mental (referência aproximada)
MEDIA_NACIONAL_PER_CAPITA_SM = 45.0
DESVIO_PADRAO_NACIONAL = 35.0


async def get_gastos_siops(
    db: AsyncSession, codigo_ibge: str, populacao: int, ano: int = 2022
) -> dict:
    cache_key = f"siops:{codigo_ibge}:{ano}"
    cached = await pg_cache_get(db, cache_key)
    if cached:
        return cached

    # SIOPS não tem API pública estável; tentamos via Base dos Dados / download direto
    # Fallback: retornar dados não disponíveis com alerta claro
    result = await _tentar_buscar_siops(codigo_ibge, populacao, ano)
    await pg_cache_set(db, cache_key, result, ttl_days=30)
    return result


async def _tentar_buscar_siops(codigo_ibge: str, populacao: int, ano: int) -> dict:
    """
    Tenta buscar SIOPS via Base dos Dados (BigQuery público).
    Como o acesso requer autenticação, retorna um resultado indicando
    que os dados devem ser carregados manualmente via script.
    """
    alertas = []

    # Aqui seria a integração real com SIOPS
    # Por ora retorna estrutura com indicação de ausência de dado
    saude_mental_total = None
    declarou = False

    if saude_mental_total is None:
        alertas.append({
            "tipo": "dado_ausente",
            "mensagem": (
                "Dados do SIOPS não disponíveis via API automática. "
                "Execute o script scripts/coletar_siops.py para importar o CSV do DATASUS."
            ),
        })
        return {
            "saude_mental_total": 0.0,
            "per_capita": 0.0,
            "variacao_anual": None,
            "declarou": False,
            "alertas": alertas,
        }

    per_capita = saude_mental_total / populacao if populacao > 0 else 0.0
    desvios = (per_capita - MEDIA_NACIONAL_PER_CAPITA_SM) / DESVIO_PADRAO_NACIONAL

    if not declarou:
        alertas.append({
            "tipo": "nao_declarado",
            "mensagem": "Município não declarou gastos em Saúde Mental no SIOPS para este período.",
        })
    elif saude_mental_total == 0:
        alertas.append({"tipo": "zero", "mensagem": "Gasto declarado zero — verifique declaração no SIOPS."})
    elif abs(desvios) > 3:
        alertas.append({
            "tipo": "outlier",
            "mensagem": f"Valor per capita (R$ {per_capita:.2f}) é estatisticamente atípico "
                        f"({abs(desvios):.1f} desvios-padrão da média nacional).",
        })

    return {
        "saude_mental_total": saude_mental_total,
        "per_capita": per_capita,
        "variacao_anual": None,
        "declarou": declarou,
        "alertas": alertas,
    }
