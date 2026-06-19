from fastapi import APIRouter, HTTPException, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models.custos import ParametrosCusto
from app.services.ibge_service import buscar_populacao, buscar_municipio_info
from app.services.prevalencia_service import calcular_prevalencia
from app.services.custos_service import calcular_custos
from app.services.siops_service import get_gastos_siops

router = APIRouter()


@router.post("/{codigo_ibge}/estimativa")
async def estimativa_custos(
    params: ParametrosCusto,
    codigo_ibge: str = Path(..., pattern=r"^\d{7}$"),
    db: AsyncSession = Depends(get_db),
):
    pop_data = await buscar_populacao(codigo_ibge)
    if not pop_data:
        raise HTTPException(404, f"Município {codigo_ibge} não encontrado")

    info = await buscar_municipio_info(codigo_ibge)
    nome = info["nome"] if info else pop_data.get("nome", codigo_ibge)
    populacao = pop_data["populacao"]

    prev = calcular_prevalencia(populacao, nome, codigo_ibge)
    tea_total = prev["tea_total"]

    siops_data = await get_gastos_siops(db, codigo_ibge, populacao)
    siops_sm = siops_data.get("saude_mental_total", 0.0) or 0.0

    result = calcular_custos(
        tea_total=tea_total,
        populacao=populacao,
        nome=nome,
        codigo_ibge=codigo_ibge,
        params=params.model_dump(),
        siops_saude_mental=siops_sm if siops_data.get("declarou") else None,
    )

    result["metodologia"] = (
        "Estimativa de custos construída a partir de tabelas de referência "
        "(SIGTAP, literatura clínica, NATJUS/TJRJ 2024-2025). "
        "O valor SIGTAP NÃO representa o custo real do município. "
        "Esta ferramenta NÃO substitui dados reais do DATASUS para fins regulatórios."
    )
    return result
