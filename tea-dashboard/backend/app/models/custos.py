from pydantic import BaseModel, Field
from typing import Optional, Literal


class ParametrosCusto(BaseModel):
    cobertura_sus: float = Field(0.38, ge=0, le=1)
    nivel_suporte_1: float = Field(0.60, ge=0, le=1)
    nivel_suporte_2: float = Field(0.30, ge=0, le=1)
    nivel_suporte_3: float = Field(0.10, ge=0, le=1)
    tem_capsi: bool = False
    num_cers: int = Field(0, ge=0)
    tem_apae: bool = False
    referencia_custo: Literal["SIGTAP", "MERCADO", "JUDICIALIZADO"] = "SIGTAP"
    taxa_judicializacao: float = Field(0.05, ge=0, le=1)


class BreakdownCusto(BaseModel):
    ambulatorial: float
    internacoes: float
    estrutural: float
    medicamentos: float
    judicializacao: float
    total: float


class CenarioCusto(BaseModel):
    referencia: str
    total: float
    per_capita_tea: float
    breakdown: BreakdownCusto


class EstimativaCustosResponse(BaseModel):
    codigo_ibge: str
    nome: str
    populacao: int
    tea_total: int
    tea_sus: int
    parametros: ParametrosCusto
    estimativa_atual: CenarioCusto
    cenarios: dict
    siops_saude_mental: Optional[float]
    siops_declarou: bool
    alertas: list
    metodologia: str = (
        "Estimativa de custos construída a partir de tabelas de referência "
        "(SIGTAP, literatura clínica, NATJUS/TJRJ 2024-2025). "
        "O valor SIGTAP NÃO representa o custo real do município — apenas o repasse federal. "
        "Esta ferramenta NÃO substitui dados reais do DATASUS para fins regulatórios."
    )
