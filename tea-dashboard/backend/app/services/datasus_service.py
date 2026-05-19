"""
Serviço de coleta de dados do DATASUS via PySUS.

PySUS baixa arquivos .dbc pesados (~centenas de MB). Os dados são processados
e armazenados em cache PostgreSQL com TTL de 30 dias para evitar downloads repetidos.
"""
import asyncio
import logging
from typing import Optional
from functools import partial

from sqlalchemy.ext.asyncio import AsyncSession
from app.database.cache import pg_cache_get, pg_cache_set

logger = logging.getLogger(__name__)


def _load_sia_sync(uf: str, year: int, municipio: str) -> dict:
    """Carrega dados SIA-SUS filtrados por município (executado em thread separada)."""
    try:
        from pysus.online_data import SIA
        import pandas as pd

        df = SIA.load(group="PS", states=[uf], years=[year])
        if df is None or df.empty:
            return {"total_atendimentos": 0, "valor_pago_sigtap": 0.0, "procedimentos": []}

        # Filtrar TEA (CID F84)
        df_tea = df[df["PA_CIDPRI"].astype(str).str.startswith("F84")]
        # Filtrar município (PA_MUNPCN = código IBGE sem dígito verificador)
        cod_6 = municipio[:6]
        df_mun = df_tea[df_tea["PA_MUNPCN"].astype(str).str.startswith(cod_6)]

        if df_mun.empty:
            return {"total_atendimentos": 0, "valor_pago_sigtap": 0.0, "procedimentos": []}

        total_atend = int(df_mun["PA_QTDAPR"].fillna(0).astype(float).sum())
        valor_total = float(df_mun["PA_VALAPR"].fillna(0).astype(float).sum())

        procs = (
            df_mun.groupby("PA_PROC_ID")
            .agg(qtd=("PA_QTDAPR", "sum"), valor=("PA_VALAPR", "sum"))
            .reset_index()
            .rename(columns={"PA_PROC_ID": "procedimento"})
            .head(20)
            .to_dict("records")
        )

        return {
            "total_atendimentos": total_atend,
            "valor_pago_sigtap": valor_total,
            "procedimentos": procs,
        }
    except Exception as e:
        logger.warning(f"Erro ao carregar SIA-SUS: {e}")
        return {"total_atendimentos": 0, "valor_pago_sigtap": 0.0, "procedimentos": [], "erro": str(e)}


def _load_sih_sync(uf: str, year: int, municipio: str) -> dict:
    try:
        from pysus.online_data import SIH

        df = SIH.load(states=[uf], years=[year])
        if df is None or df.empty:
            return {"total_internacoes": 0, "valor_total": 0.0, "dias_internacao": 0}

        df_tea = df[df["DIAG_PRINC"].astype(str).str.startswith("F84")]
        cod_6 = municipio[:6]
        df_mun = df_tea[df_tea["MUNIC_RES"].astype(str).str.startswith(cod_6)]

        return {
            "total_internacoes": len(df_mun),
            "valor_total": float(df_mun["VAL_TOT"].fillna(0).astype(float).sum()),
            "dias_internacao": int(df_mun["DIAS_PERM"].fillna(0).astype(float).sum()),
        }
    except Exception as e:
        logger.warning(f"Erro ao carregar SIH-SUS: {e}")
        return {"total_internacoes": 0, "valor_total": 0.0, "dias_internacao": 0, "erro": str(e)}


def _load_cnes_sync(uf: str, municipio: str) -> dict:
    try:
        from pysus.online_data import CNES

        df = CNES.load(group="ST", states=[uf], years=[2024])
        if df is None or df.empty:
            return {"capsi": 0, "caps": 0, "cers": 0, "clinicas_especializadas": 0}

        cod_6 = municipio[:6]
        df_mun = df[df["CODUFMUN"].astype(str).str.startswith(cod_6)]

        caps_tipos = df_mun[df_mun["TP_UNID"].astype(str) == "70"]
        cers_tipos = df_mun[df_mun["TP_UNID"].astype(str) == "36"]

        capsi = len(caps_tipos[caps_tipos["NOMEFANT"].str.contains("CAPSI|CAPSi", na=False, case=False)])

        return {
            "capsi": capsi,
            "caps": len(caps_tipos),
            "cers": len(cers_tipos),
            "clinicas_especializadas": len(cers_tipos),
        }
    except Exception as e:
        logger.warning(f"Erro ao carregar CNES: {e}")
        return {"capsi": 0, "caps": 0, "cers": 0, "clinicas_especializadas": 0, "erro": str(e)}


async def get_atendimentos_sia(
    db: AsyncSession, codigo_ibge: str, uf: str, ano: int
) -> dict:
    cache_key = f"sia:{codigo_ibge}:{ano}"
    cached = await pg_cache_get(db, cache_key)
    if cached:
        return {**cached, "tem_dados_reais": cached.get("total_atendimentos", 0) > 0, "cache_hit": True}

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, partial(_load_sia_sync, uf, ano, codigo_ibge))
    await pg_cache_set(db, cache_key, result, ttl_days=30)
    return {**result, "tem_dados_reais": result.get("total_atendimentos", 0) > 0, "cache_hit": False}


async def get_internacoes_sih(
    db: AsyncSession, codigo_ibge: str, uf: str, ano: int
) -> dict:
    cache_key = f"sih:{codigo_ibge}:{ano}"
    cached = await pg_cache_get(db, cache_key)
    if cached:
        return {**cached, "tem_dados_reais": cached.get("total_internacoes", 0) > 0}

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, partial(_load_sih_sync, uf, ano, codigo_ibge))
    await pg_cache_set(db, cache_key, result, ttl_days=30)
    return {**result, "tem_dados_reais": result.get("total_internacoes", 0) > 0}


async def get_estrutura_cnes(db: AsyncSession, codigo_ibge: str, uf: str) -> dict:
    cache_key = f"cnes:{codigo_ibge}"
    cached = await pg_cache_get(db, cache_key)
    if cached:
        return {**cached, "tem_dados_reais": True}

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, partial(_load_cnes_sync, uf, codigo_ibge))
    await pg_cache_set(db, cache_key, result, ttl_days=30)
    return {**result, "tem_dados_reais": True}
