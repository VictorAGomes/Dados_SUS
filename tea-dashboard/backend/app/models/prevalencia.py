from pydantic import BaseModel
from typing import List


class FaixaEtariaTEA(BaseModel):
    faixa: str
    populacao_estimada: int
    tea_masculino: int
    tea_feminino: int
    tea_total: int
    taxa_masculino: float
    taxa_feminino: float
    taxa_total: float


class PrevalenciaResponse(BaseModel):
    codigo_ibge: str
    nome: str
    populacao: int
    tea_total: int
    tea_masculino: int
    tea_feminino: int
    por_faixa: List[FaixaEtariaTEA]
    cobertura_sus_estimada: int
    sem_diagnostico_estimado: int
    taxa_prevalencia_geral: float
    tendencia_diagnosticos: List[dict]
    metodologia: str = (
        "Estimativa calculada aplicando taxas do Censo Demográfico 2022 (IBGE) "
        "à distribuição etária da população municipal. "
        "NÃO representa contagem real de indivíduos diagnosticados."
    )
