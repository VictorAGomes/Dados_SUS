from fastapi import APIRouter, HTTPException, Path

from app.services.ibge_service import buscar_populacao, buscar_municipio_info
from app.services.prevalencia_service import calcular_prevalencia

router = APIRouter()


@router.get("/{codigo_ibge}")
async def prevalencia(codigo_ibge: str = Path(..., pattern=r"^\d{7}$")):
    pop_data = await buscar_populacao(codigo_ibge)
    if not pop_data:
        raise HTTPException(404, f"Município {codigo_ibge} não encontrado")

    info = await buscar_municipio_info(codigo_ibge)
    nome = info["nome"] if info else pop_data.get("nome", codigo_ibge)

    result = calcular_prevalencia(pop_data["populacao"], nome, codigo_ibge)
    result["fonte_populacao"] = "IBGE_CENSO_2022"
    result["metodologia"] = (
        "Estimativa calculada aplicando taxas do Censo Demográfico 2022 (IBGE) "
        "à distribuição etária da população municipal. "
        "NÃO representa contagem real de indivíduos diagnosticados. "
        "Dados reais de atendimentos SUS devem ser consultados no DATASUS/TABNET "
        "(SIA-SUS, filtro CID F84)."
    )
    return result
