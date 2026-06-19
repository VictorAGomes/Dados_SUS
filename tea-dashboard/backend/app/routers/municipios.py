from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db

# Validações reutilizáveis
COD_IBGE = Path(..., pattern=r"^\d{7}$", description="Código IBGE de 7 dígitos")
UF_QUERY = Query(..., pattern=r"^[A-Za-z]{2}$", description="Sigla da UF (2 letras)")
from app.services.ibge_service import buscar_municipios, buscar_populacao, buscar_municipio_info
from app.services.datasus_service import get_atendimentos_sia, get_internacoes_sih, get_estrutura_cnes
from app.services.siops_service import get_gastos_siops

router = APIRouter()


@router.get("/buscar")
async def buscar(nome: str = Query(..., min_length=2)):
    municipios = await buscar_municipios(nome)
    if not municipios:
        return []
    return municipios


@router.get("/{codigo_ibge}/populacao")
async def populacao(codigo_ibge: str = COD_IBGE):
    result = await buscar_populacao(codigo_ibge)
    if not result:
        raise HTTPException(404, f"Município {codigo_ibge} não encontrado no Censo 2022")
    return result


@router.get("/{codigo_ibge}/atendimentos")
async def atendimentos(
    codigo_ibge: str = COD_IBGE,
    ano: int = Query(2023, ge=2018, le=2024),
    uf: str = UF_QUERY,
    db: AsyncSession = Depends(get_db),
):
    data = await get_atendimentos_sia(db, codigo_ibge, uf, ano, ano)
    return {
        "codigo_ibge": codigo_ibge,
        "ano": ano,
        "fonte": "SIA-SUS",
        **data,
    }


@router.get("/{codigo_ibge}/internacoes")
async def internacoes(
    codigo_ibge: str = COD_IBGE,
    ano: int = Query(2023, ge=2018, le=2024),
    uf: str = UF_QUERY,
    db: AsyncSession = Depends(get_db),
):
    data = await get_internacoes_sih(db, codigo_ibge, uf, ano, ano)
    return {
        "codigo_ibge": codigo_ibge,
        "ano": ano,
        "fonte": "SIH-SUS",
        **data,
    }


@router.get("/{codigo_ibge}/estrutura")
async def estrutura(
    codigo_ibge: str = COD_IBGE,
    uf: str = UF_QUERY,
    db: AsyncSession = Depends(get_db),
):
    data = await get_estrutura_cnes(db, codigo_ibge, uf)
    return {
        "codigo_ibge": codigo_ibge,
        "fonte": "CNES",
        **data,
    }


@router.get("/{codigo_ibge}/siops")
async def siops(
    codigo_ibge: str = COD_IBGE,
    ano: int = Query(2022, ge=2018, le=2024),
    populacao: int = Query(..., gt=0),
    db: AsyncSession = Depends(get_db),
):
    data = await get_gastos_siops(db, codigo_ibge, populacao, ano)
    return {
        "codigo_ibge": codigo_ibge,
        "ano": ano,
        "fonte": "SIOPS",
        **data,
    }
