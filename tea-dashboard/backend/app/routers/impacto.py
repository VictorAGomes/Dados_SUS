from fastapi import APIRouter, HTTPException, Depends, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db

COD_IBGE = Path(..., pattern=r"^\d{7}$", description="Código IBGE de 7 dígitos")
from app.services.ibge_service import buscar_populacao, buscar_municipio_info
from app.services.prevalencia_service import calcular_prevalencia
from app.services import impacto_service

router = APIRouter()


@router.get("/{codigo_ibge}")
async def impacto_municipio(
    codigo_ibge: str = COD_IBGE,
    uf: str = Query(..., pattern=r"^[A-Za-z]{2}$", description="Sigla do estado (ex: RN)"),
    ano_inicio: int = Query(2021, ge=2008, le=2025, description="Ano inicial do período"),
    ano_fim: int = Query(2023, ge=2008, le=2025, description="Ano final do período"),
    db: AsyncSession = Depends(get_db),
):
    """
    Retorna dados de impacto no sistema de saúde para o município.
    Fonte: SIA-SUS (grupos PA e PS), filtro CID F84.
    Dados pesados — carregamento via PySUS pode levar alguns minutos na primeira consulta.
    """
    if ano_inicio > ano_fim:
        raise HTTPException(400, "ano_inicio não pode ser maior que ano_fim")

    pop_data = await buscar_populacao(codigo_ibge)
    if not pop_data:
        raise HTTPException(404, f"Município {codigo_ibge} não encontrado")

    info = await buscar_municipio_info(codigo_ibge)
    nome = info["nome"] if info else pop_data.get("nome", codigo_ibge)
    populacao = pop_data["populacao"]

    prev = calcular_prevalencia(populacao, nome, codigo_ibge)
    tea_total = prev["tea_total"]

    result = await impacto_service.get_impacto(
        db=db,
        codigo_ibge=codigo_ibge,
        uf=uf.upper(),
        tea_total=tea_total,
        ano_inicio=ano_inicio,
        ano_fim=ano_fim,
    )

    result["municipio"] = {"nome": nome, "codigo_ibge": codigo_ibge, "uf": uf.upper()}
    result["metodologia"] = (
        "Dados reais do SIA-SUS (grupos PA e PS), filtro CID F84. "
        "Estimativa de pacientes únicos via CNS onde disponível; "
        "onde ausente, estimado por total_atendimentos ÷ 72 (média nacional). "
        "Custo da inação baseado em NATJUS/CNJ e SIGTAP."
    )
    return result


@router.get("/{codigo_ibge}/comparativo-estadual")
async def comparativo_estadual(
    codigo_ibge: str = COD_IBGE,
    uf: str = Query(..., pattern=r"^[A-Za-z]{2}$"),
    ano: int = Query(2023, ge=2008, le=2025),
    populacao_municipio: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """
    Retorna atendimentos TEA de todos os municípios do estado para comparativo.
    Endpoint pesado — cache de 7 dias. Carregamento lazy no frontend.
    """
    dados = await impacto_service.get_comparativo_estadual(db=db, uf=uf.upper(), ano=ano)

    if not dados:
        return {
            "uf": uf.upper(),
            "ano": ano,
            "municipios": [],
            "sem_dados": True,
        }

    # Enriquecer com dados do município selecionado marcado
    municipios = []
    for m in dados:
        municipios.append({
            **m,
            "selecionado": m["codigo_6dig"] == str(codigo_ibge)[:6],
        })

    # Calcular média estadual
    valores = [m["total_atendimentos"] for m in municipios if m["total_atendimentos"] > 0]
    media_estadual = round(sum(valores) / len(valores)) if valores else 0

    return {
        "uf": uf.upper(),
        "ano": ano,
        "municipios": municipios,
        "media_estadual": media_estadual,
        "sem_dados": False,
    }
