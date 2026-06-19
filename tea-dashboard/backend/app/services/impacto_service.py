"""
Serviço de impacto no sistema de saúde.

Dados reais do SIA-SUS via PySUS — grupos PA (BPA) e PS (RAAS Psicossocial),
filtro CID F84 (Transtorno do Espectro Autista).
"""
import asyncio
import logging
import re
import types
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.cache import pg_cache_get, pg_cache_set
from app.services.prevalencia_service import COBERTURA_SUS

PYSUS_CACHE = Path("/app/data/cache")
PYSUS_CACHE.mkdir(parents=True, exist_ok=True)


def _patch_sia_format(sia_db):
    """Fix pysus 0.13.0 format() crash on files with non-contiguous digits."""
    from pysus.ftp.databases.sia import zfill_year

    def safe_format(self, file):
        if file.extension.upper() in [".DBC", ".DBF"]:
            m = re.match(r"^([A-Z]+)(\d{4})$", file.name.upper())
            if not m:
                return ("__skip__", "", "", "")
            chars, digits = m.group(1), m.group(2)
            group, uf = chars[:-2].upper(), chars[-2:].upper()
            year, month = digits[:2], digits[2:]
            return group, uf, zfill_year(year), month
        return ()

    sia_db.format = types.MethodType(safe_format, sia_db)
    return sia_db


_PS_RENAME = {
    "CIDPRI": "PA_CIDPRI",
    "MUNPAC": "PA_MUNPCN",
    "CNS_PAC": "PA_CNS_PAC",
}


def _parquet_sets_to_df(parquet_sets) -> pd.DataFrame:
    if not isinstance(parquet_sets, list):
        parquet_sets = [parquet_sets]
    dfs = []
    for ps in parquet_sets:
        if ps is None:
            continue
        p = Path(str(ps))
        if p.is_file():
            dfs.append(pd.read_parquet(str(p)))
        elif p.is_dir():
            pfiles = list(p.glob("*.parquet"))
            if pfiles:
                dfs.append(pd.concat([pd.read_parquet(str(f)) for f in pfiles], ignore_index=True))
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()


def _download_files_safe(sia_db, files, local_dir: str) -> list:
    """Download files one-by-one, skipping corrupted/missing files on DATASUS FTP."""
    parquet_sets = []
    for f in files:
        try:
            result = sia_db.download([f], local_dir=local_dir)
            items = result if isinstance(result, list) else [result]
            parquet_sets.extend(items)
        except Exception as e:
            logger.warning(f"Arquivo {f.name} ignorado: {e}")
    return parquet_sets


def _normalize_sia_df(df: pd.DataFrame, group: str) -> pd.DataFrame:
    """Normalize PS group column names to match PA schema."""
    df = df.copy()
    if group == "PS":
        df.rename(columns={k: v for k, v in _PS_RENAME.items() if k in df.columns}, inplace=True)
        if "PA_VALAPR" not in df.columns:
            df["PA_VALAPR"] = 0.0
        if "PA_CMP" not in df.columns:
            src = next((c for c in ["DT_PROCESS", "DT_ATEND"] if c in df.columns), None)
            if src:
                df["PA_CMP"] = df[src].astype(str).str.replace("-", "").str[:6]
    for col in ["PA_QTDAPR", "PA_VALAPR"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.strip(), errors="coerce").fillna(0)
    return df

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
        from pysus.online_data.SIA import SIA

        sia_db = _patch_sia_format(SIA().load())
        frames = []
        for group in ["PS", "PA"]:
            try:
                files = sia_db.get_files(group=group, uf=uf, year=anos)
                if not files:
                    continue
                ps = _download_files_safe(sia_db, files, str(PYSUS_CACHE))
                df = _normalize_sia_df(_parquet_sets_to_df(ps), group)
                if df.empty:
                    continue
                df = df[df["PA_CIDPRI"].astype(str).str.strip().str.upper().str.startswith("F84", na=False)]
                df_mun = df[df["PA_MUNPCN"].astype(str).str.strip() == codigo_6dig]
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
                    df_all.loc[cns_validos.index]
                    .groupby(cns_validos)["PA_QTDAPR"]
                    .sum()
                    .fillna(0)
                    .astype(float)
                )
                pacientes_reais = int(atend_por_cns.index.nunique())
                # atend_por_cns é a soma do PERÍODO; os limiares são ANUAIS → normaliza por ano
                atend_anual_cns = atend_por_cns / max(1, len(anos))
                com_regular = int((atend_anual_cns >= MIN_ATEND_REGULAR).sum())
                com_intensivo = int((atend_anual_cns >= MIN_ATEND_INTENSIVO).sum())

        if not tem_cns or pacientes_reais == 0:
            # total_atend é a soma do PERÍODO; a média é ANUAL → multiplica pelos anos
            pacientes_reais = max(1, round(total_atend / (MEDIA_ATEND_PACIENTE_ANO * max(1, len(anos)))))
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
        from pysus.online_data.SIA import SIA

        sia_db = _patch_sia_format(SIA().load())
        frames = []
        for group in ["PS", "PA"]:
            try:
                files = sia_db.get_files(group=group, uf=uf, year=ano)
                if not files:
                    continue
                ps = _download_files_safe(sia_db, files, str(PYSUS_CACHE))
                df = _normalize_sia_df(_parquet_sets_to_df(ps), group)
                if df.empty:
                    continue
                df_tea = df[df["PA_CIDPRI"].astype(str).str.strip().str.upper().str.startswith("F84", na=False)]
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
    # `tea_total` é a prevalência da população INTEIRA; `pacientes` são apenas os
    # atendidos no SUS. A base comparável é a população-alvo do SUS (≈38%), não o total.
    populacao_alvo_sus = round(tea_total * COBERTURA_SUS)
    gap_absoluto = max(0, populacao_alvo_sus - pacientes)
    gap_pct = round((gap_absoluto / max(1, populacao_alvo_sus)) * 100, 1)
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
        "populacao_alvo_sus": populacao_alvo_sus,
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

    # Não cachear falha transitória de download (exceção) como resultado válido por 30 dias
    if atend.get("motivo") != "erro":
        # Shield protects the cache write even if the client disconnects mid-request
        try:
            await asyncio.shield(pg_cache_set(db, cache_key, result, ttl_days=30))
        except asyncio.CancelledError:
            pass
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
