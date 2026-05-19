from pydantic import BaseModel
from typing import Optional


class MunicipioBasico(BaseModel):
    id: int
    nome: str
    uf: str
    codigo_ibge: str


class MunicipioPopulacao(BaseModel):
    codigo_ibge: str
    nome: str
    uf: str
    populacao: int
    fonte: str = "IBGE_CENSO_2022"
    ano: int = 2022


class AtendimentosDATASUS(BaseModel):
    codigo_ibge: str
    ano: int
    total_atendimentos: int
    valor_pago_sigtap: float
    tem_dados_reais: bool
    procedimentos: list
    fonte: str = "SIA-SUS"
    cache_atualizado_em: Optional[str] = None


class InternacoesSIH(BaseModel):
    codigo_ibge: str
    ano: int
    total_internacoes: int
    valor_total: float
    dias_internacao: int
    tem_dados_reais: bool
    fonte: str = "SIH-SUS"


class EstruturaCNES(BaseModel):
    codigo_ibge: str
    capsi: int = 0
    caps: int = 0
    cers: int = 0
    clinicas_especializadas: int = 0
    tem_dados_reais: bool
    fonte: str = "CNES"


class GastosSIOPS(BaseModel):
    codigo_ibge: str
    ano: int
    saude_mental_total: float
    per_capita: float
    variacao_anual: Optional[float]
    declarou: bool
    fonte: str = "SIOPS"
