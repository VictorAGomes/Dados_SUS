"""
Serviço de impacto no sistema de saúde.

Dados reais do SIA-SUS via PySUS — grupos PA (BPA) e PS (RAAS Psicossocial),
filtro CID F84 (Transtorno do Espectro Autista).
"""
import asyncio
import logging
from functools import partial
from typing import Optional

import numpy as np
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.cache import pg_cache_get, pg_cache_set

logger = logging.getLogger(__name__)

# Referências nacionais configuráveis
MEDIA_ATEND_PACIENTE_ANO = 72   # fonoaudiologia + TO + psicologia + consultas
MIN_ATEND_REGULAR = 24          # ≥24/ano = atendimento regular
MIN_ATEND_INTENSIVO = 60        # ≥60/ano = atendimento intensivo

CUSTO_REFERENCIA = {
    "custo_atendimento_sus": 45.00,   # R$ por sessão (SIGTAP médio ponderado)
    "multiplicador_judicial": 4.0,     # via judicial custa 3-5x mais (NATJUS/CNJ)
    "taxa_judicializacao_media": 0.08, # 8% dos não atendidos viram ação judicial
}


# ─── helpers síncronos (rodam em thread executor) ──────────────────────────

def _load_sia_impacto_sync(uf: str, codigo_6dig: str, anos: list) -> dict:
    """
    Carrega SIA-SUS grupos PA e PS para F84 no município.
    PA = BPA (boletim de produção ambulatorial)
    PS = RAAS Psicossocial (mais específico para saúde mental)
    """
    try:
        from pysus.online_data import SIA

        frames = []
        for group in ["PS", "PA"]:
            try:
                df = SIA.load(group=group, states=[uf], years=anos)
                if df is None or df.empty:
                    continue
                df = df[df["PA_CIDPRI"].astype(str).str.startswith("F84", na=False)]
                # PA_MUNRES = município de residência do paciente (6 dígitos)
                col_mun = "PA_MUNRES" if "PA_MUNRES" in df.columns else "PA_MUNPCN"
                df_mun = df[df[col_mun].astype(str).str.strip() == codigo_6dig]
                if not df_mun.empty:
                    frames.append(df_mun)
            except Exception as e:
                logger.warning(f"SIA grupo {group} erro: {e}")

        if not frames:
            return {"sem_dados": True, "total_atendimentos": 0, "motivo": "sem_registros"}

        df_all = pd.concat(frames, ignore_index=True)
        total_atend = int(df_all["PA_QTDAPR"].fillna(0).astype(float).sum())

        if total_atend == 0:
            return {"sem_dados": True, "total_atendimentos": 0, "motivo": "sem_registros"}

        # ── pacientes únicos via CNS ──────────────────────────────────────
        cns_col = next((c for c in ["PA_CNS_PAC", "PA_CNS"] if c in df_all.columns), None)
        tem_cns = False
        pacientes_reais = 0
        com_regular = 0
        com_intensivo = 0

        if cns_col:
            cns = df_all[cns_col].astype(str).str.strip()
            cns_validos = cns[(cns != "") & (cns != "nan") & (cns != "0")]
            if len(cns_validos) > 0:
                tem_cns = True
                atend_por_cns = (
                    df_all[cns_validos.index]
                    .groupby(cns_validos)["PA_QTDAPR"]
                    .sum()
                    .fillna(0)
                    .astype(float)
                )
                pacientes_reais = int(atend_por_cns.index.nunique())
                com_regular = int((atend_por_cns >= MIN_ATEND_REGULAR).sum())
                com_intensivo = int((atend_por_cns >= MIN_ATEND_INTENSIVO).sum())

        if not tem_cns or pacientes_reais == 0:
            pacientes_reais = max(1, round(total_atend / MEDIA_ATEND_PACIENTE_ANO))
            com_regular = round(pacientes_reais * 0.40)
            com_intensivo = round(pacientes_reais * 0.15)

        # ── série mensal ──────────────────────────────────────────────────
        serie_mensal = []
        if "PA_CMP" in df_all.columns:
            df_all["_periodo"] = pd.to_datetime(
                df_all["PA_CMP"].astype(str), format="%Y%m", errors="coerce"
            )
            monthly = (
                df_all.dropna(subset=["_periodo"])
                .groupby(df_all["_periodo"].dt.to_period("M"))["PA_QTDAPR"]
                .sum()
                .reset_index()
            )
            for _, row in monthly.iterrows():
                serie_mensal.append({
                    "periodo": str(row["_periodo"]),
                    "atendimentos": int(row["PA_QTDAPR"]),
                })
            serie_mensal.sort(key=lambda x: x["periodo"])

        # ── série anual ───────────────────────────────────────────────────
        serie_anual = {}
        for a in anos:
            if "PA_CMP" in df_all.columns:
                mask = df_all["PA_CMP"].astype(str).str.startswith(str(a))
                val = int(df_all.loc[mask, "PA_QTDAPR"].fillna(0).astype(float).sum())
            else:
                val = total_atend // len(anos)
            serie_anual[a] = val

        n_meses = max(1, len(serie_mensal)) if serie_mensal else max(1, len(anos) * 12)
        media_mensal = round(total_atend / n_meses, 1)
        media_por_paciente = round(total_atend / max(1, pacientes_reais), 1)

        return {
            "sem_dados": False,
            "total_atendimentos": total_atend,
            "pacientes_unicos": pacientes_reais,
            "tem_cns": tem_cns,
            "media_mensal": media_mensal,
            "media_por_paciente": media_por_paciente,
            "serie_mensal": serie_mensal,
            "serie_anual": serie_anual,
            "com_regular": com_regular,
            "com_intensivo": com_intensivo,
            "anos": anos,
        }

    except Exception as e:
        logger.error(f"Erro crítico ao buscar SIA impacto: {e}", exc_info=True)
        return {"sem_dados": True, "total_atendimentos": 0, "motivo": "erro", "erro": str(e)}


def _load_comparativo_estadual_sync(uf: str, ano: int) -> list:
    """Carrega atendimentos TEA de todos os municípios do estado (dado pesado)."""
    try:
        from pysus.online_data import SIA

        frames = []
        for group in ["PS", "PA"]:
            try:
                df = SIA.load(group=group, states=[uf], years=[ano])
                if df is None or df.empty:
                    continue
                df_tea = df[df["PA_CIDPRI"].astype(str).str.startswith("F84", na=False)]
                frames.append(df_tea)
            except Exception as e:
                logger.warning(f"Comparativo estadual grupo {group}: {e}")

        if not frames:
            return []

        df_all = pd.concat(frames, ignore_index=True)
        col_mun = "PA_MUNRES" if "PA_MUNRES" in df_all.columns else "PA_MUNPCN"

        por_mun = (
            df_all.groupby(col_mun)
            .agg(total_atendimentos=("PA_QTDAPR", "sum"), valor_pago=("PA_VALAPR", "sum"))
            .reset_index()
            .rename(columns={col_mun: "codigo_6dig"})
        )

        result = []
        for _, row in por_mun.iterrows():
            result.append({
                "codigo_6dig": str(row["codigo_6dig"]).zfill(6),
                "total_atendimentos": int(row["total_atendimentos"]),
                "valor_pago": float(row["valor_pago"]),
            })
        return result

    except Exception as e:
        logger.error(f"Erro comparativo estadual: {e}", exc_info=True)
        return []


# ─── projeção de tendência ─────────────────────────────────────────────────

def projetar_tendencia(anos_historicos: list, valores: list, anos_futuros: int = 3):
    if len(anos_historicos) < 2 or all(v == 0 for v in valores):
        return [], 0.0

    x = np.array(range(len(anos_historicos)), dtype=float)
    y = np.array(valores, dtype=float)
    coef = np.polyfit(x, y, 1)
    media_y = float(np.mean(y)) or 1.0
    crescimento_pct = round((float(coef[0]) / media_y) * 100, 1)

    projecoes = []
    for i in range(1, anos_futuros + 1):
        idx = len(anos_historicos) - 1 + i
        central = float(np.polyval(coef, idx))
        projecoes.append({
            "ano": anos_historicos[-1] + i,
            "valor_central": max(0, round(central)),
            "limite_inferior": max(0, round(central * 0.85)),
            "limite_superior": round(central * 1.15),
        })

    return projecoes, crescimento_pct


# ─── serviços async (chamados pelos routers) ───────────────────────────────

async def get_impacto(
    db: AsyncSession,
    codigo_ibge: str,
    uf: str,
    tea_total: int,
    ano_inicio: int = 2021,
    ano_fim: int = 2023,
) -> dict:
    anos = list(range(ano_inicio, ano_fim + 1))
    cache_key = f"impacto:{codigo_ibge}:{ano_inicio}-{ano_fim}"

    cached = await pg_cache_get(db, cache_key)
    if cached:
        return {**cached, "cache_hit": True}

    codigo_6dig = str(codigo_ibge)[:6]
    loop = asyncio.get_event_loop()
    atend = await loop.run_in_executor(
        None, partial(_load_sia_impacto_sync, uf, codigo_6dig, anos)
    )

    pacientes = atend.get("pacientes_unicos", 0)
    total_atend = atend.get("total_atendimentos", 0)

    # ── gap de cobertura ──────────────────────────────────────────────────
    gap_absoluto = max(0, tea_total - pacientes)
    gap_pct = round((gap_absoluto / max(1, tea_total)) * 100, 1)
    media_pp = atend.get("media_por_paciente", MEDIA_ATEND_PACIENTE_ANO)
    atend_adicionais = gap_absoluto * max(int(media_pp), MEDIA_ATEND_PACIENTE_ANO)

    # ── tendência e projeção ──────────────────────────────────────────────
    serie_anual = atend.get("serie_anual", {})
    anos_hist = sorted(serie_anual.keys())
    valores_hist = [serie_anual[a] for a in anos_hist]
    projecoes, crescimento_pct = projetar_tendencia(anos_hist, valores_hist)

    historico_anual = [{"ano": a, "atendimentos": serie_anual[a]} for a in anos_hist]

    # ── custo da inação ───────────────────────────────────────────────────
    acoes_est = round(gap_absoluto * CUSTO_REFERENCIA["taxa_judicializacao_media"])
    sessoes_por_ano = 52 * 2  # 2x/semana por especialidade
    custo_atend = CUSTO_REFERENCIA["custo_atendimento_sus"]
    custo_regular = acoes_est * custo_atend * sessoes_por_ano
    custo_judicial = custo_regular * CUSTO_REFERENCIA["multiplicador_judicial"]

    result = {
        **atend,
        "tea_total_estimado": tea_total,
        "gap_absoluto": gap_absoluto,
        "gap_pct": gap_pct,
        "atend_adicionais_necessarios": atend_adicionais,
        "historico_anual": historico_anual,
        "projecoes": projecoes,
        "crescimento_anual_pct": crescimento_pct,
        "custo_inacao": {
            "acoes_estimadas": acoes_est,
            "custo_regular_ano": round(custo_regular),
            "custo_judicial_ano": round(custo_judicial),
            "diferenca": round(custo_judicial - custo_regular),
            "parametros": CUSTO_REFERENCIA,
        },
        "cache_hit": False,
    }

    await pg_cache_set(db, cache_key, result, ttl_days=30)
    return result


async def get_comparativo_estadual(
    db: AsyncSession,
    uf: str,
    ano: int,
) -> list:
    cache_key = f"comparativo_estadual:{uf}:{ano}"
    cached = await pg_cache_get(db, cache_key)
    if cached:
        return cached

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None, partial(_load_comparativo_estadual_sync, uf, ano)
    )

    if result:
        await pg_cache_set(db, cache_key, result, ttl_days=7)

    return result
