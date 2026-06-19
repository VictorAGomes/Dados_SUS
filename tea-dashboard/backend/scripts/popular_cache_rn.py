"""
Pré-popula o cache PostgreSQL com dados SIA-SUS do Rio Grande do Norte.

Lê parquets locais já baixados em data/cache/ e insere as entradas de cache
para todos os municípios do RN, evitando que o backend precise baixar tudo
novamente na primeira requisição.

Uso:
    python scripts/popular_cache_rn.py --uf RN --ano 2023
    python scripts/popular_cache_rn.py --uf RN --ano 2023 --municipio 2408102
"""
import argparse
import gzip
import json
import logging
import os
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg2

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

DB_URL = os.getenv("DATABASE_URL")
if not DB_URL:
    raise SystemExit("DATABASE_URL não definida. Exporte a variável antes de rodar (sem credencial padrão por segurança).")
CACHE_DIR = Path(os.getenv("CACHE_DIR", "data/cache"))

_PS_RENAME = {
    "CIDPRI": "PA_CIDPRI",
    "MUNPAC": "PA_MUNPCN",
    "CNS_PAC": "PA_CNS_PAC",
}

MEDIA_ATEND_PACIENTE_ANO = 72
MIN_ATEND_REGULAR = 24
MIN_ATEND_INTENSIVO = 60

CUSTO_REFERENCIA = {
    "custo_atendimento_sus": 45.00,
    "multiplicador_judicial": 4.0,
    "taxa_judicializacao_media": 0.08,
}


def _normalize_df(df: pd.DataFrame, group: str) -> pd.DataFrame:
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


def load_parquets(uf: str, anos: list) -> pd.DataFrame:
    """Load all PA+PS parquet files for the given UF and years from local cache."""
    frames = []
    uf = uf.upper()
    for ano in anos:
        yr = str(ano)[2:]  # 2023 → "23"
        for group in ["PS", "PA"]:
            for month in range(1, 13):
                name = f"{group}{uf}{yr}{month:02d}.parquet"
                path = CACHE_DIR / name
                if path.exists():
                    df = pd.read_parquet(str(path))
                    frames.append(_normalize_df(df, group))
    if not frames:
        log.error(f"Nenhum parquet encontrado em {CACHE_DIR} para UF={uf} anos={anos}")
        sys.exit(1)
    combined = pd.concat(frames, ignore_index=True)
    log.info(f"Total registros carregados: {len(combined):,}")
    return combined


def projetar_tendencia(anos_historicos, valores, anos_futuros=3):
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


def build_impacto_entry(df_mun: pd.DataFrame, anos: list, tea_total: int, codigo_ibge: str) -> dict:
    """Replicates impacto_service.get_impacto logic synchronously."""
    total_atend = int(df_mun["PA_QTDAPR"].fillna(0).astype(float).sum())

    if total_atend == 0:
        atend = {"sem_dados": True, "total_atendimentos": 0, "motivo": "sem_registros"}
        pacientes_reais = 0
        media_pp = MEDIA_ATEND_PACIENTE_ANO
        serie_anual = {a: 0 for a in anos}
        serie_mensal = []
        com_regular = 0
        com_intensivo = 0
    else:
        # Unique patients via CNS
        cns_col = next((c for c in ["PA_CNS_PAC", "PA_CNS"] if c in df_mun.columns), None)
        tem_cns = False
        pacientes_reais = 0
        com_regular = 0
        com_intensivo = 0

        if cns_col:
            cns = df_mun[cns_col].astype(str).str.strip()
            cns_validos = cns[(cns != "") & (cns != "nan") & (cns != "0")]
            if len(cns_validos) > 0:
                tem_cns = True
                atend_por_cns = (
                    df_mun.loc[cns_validos.index]
                    .groupby(cns_validos)["PA_QTDAPR"]
                    .sum()
                    .fillna(0)
                    .astype(float)
                )
                pacientes_reais = int(atend_por_cns.index.nunique())
                # limiares são ANUAIS; atend_por_cns é a soma do período → normaliza por ano
                atend_anual_cns = atend_por_cns / max(1, len(anos))
                com_regular = int((atend_anual_cns >= MIN_ATEND_REGULAR).sum())
                com_intensivo = int((atend_anual_cns >= MIN_ATEND_INTENSIVO).sum())

        if not tem_cns or pacientes_reais == 0:
            pacientes_reais = max(1, round(total_atend / (MEDIA_ATEND_PACIENTE_ANO * max(1, len(anos)))))
            com_regular = round(pacientes_reais * 0.40)
            com_intensivo = round(pacientes_reais * 0.15)

        # Monthly series
        serie_mensal = []
        if "PA_CMP" in df_mun.columns:
            df_mun = df_mun.copy()
            df_mun["_periodo"] = pd.to_datetime(
                df_mun["PA_CMP"].astype(str), format="%Y%m", errors="coerce"
            )
            monthly = (
                df_mun.dropna(subset=["_periodo"])
                .groupby(df_mun["_periodo"].dt.to_period("M"))["PA_QTDAPR"]
                .sum()
                .reset_index()
            )
            for _, row in monthly.iterrows():
                serie_mensal.append({
                    "periodo": str(row["_periodo"]),
                    "atendimentos": int(row["PA_QTDAPR"]),
                })
            serie_mensal.sort(key=lambda x: x["periodo"])

        # Annual series
        serie_anual = {}
        for a in anos:
            if "PA_CMP" in df_mun.columns:
                mask = df_mun["PA_CMP"].astype(str).str.startswith(str(a))
                val = int(df_mun.loc[mask, "PA_QTDAPR"].fillna(0).astype(float).sum())
            else:
                val = total_atend // len(anos)
            serie_anual[a] = val

        n_meses = max(1, len(serie_mensal)) if serie_mensal else max(1, len(anos) * 12)
        media_mensal = round(total_atend / n_meses, 1)
        media_pp = round(total_atend / max(1, pacientes_reais), 1)

        atend = {
            "sem_dados": False,
            "total_atendimentos": total_atend,
            "pacientes_unicos": pacientes_reais,
            "tem_cns": tem_cns,
            "media_mensal": media_mensal,
            "media_por_paciente": media_pp,
            "serie_mensal": serie_mensal,
            "serie_anual": serie_anual,
            "com_regular": com_regular,
            "com_intensivo": com_intensivo,
            "anos": anos,
        }

    # Gap coverage
    gap_absoluto = max(0, tea_total - pacientes_reais)
    gap_pct = round((gap_absoluto / max(1, tea_total)) * 100, 1)
    atend_adicionais = gap_absoluto * max(int(media_pp), MEDIA_ATEND_PACIENTE_ANO)

    # Trend projection
    anos_hist = sorted(serie_anual.keys())
    valores_hist = [serie_anual[a] for a in anos_hist]
    projecoes, crescimento_pct = projetar_tendencia(anos_hist, valores_hist)
    historico_anual = [{"ano": a, "atendimentos": serie_anual[a]} for a in anos_hist]

    # Cost of inaction
    acoes_est = round(gap_absoluto * CUSTO_REFERENCIA["taxa_judicializacao_media"])
    sessoes_por_ano = 52 * 2
    custo_atend = CUSTO_REFERENCIA["custo_atendimento_sus"]
    custo_regular = acoes_est * custo_atend * sessoes_por_ano
    custo_judicial = custo_regular * CUSTO_REFERENCIA["multiplicador_judicial"]

    return {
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


def fetch_ibge_mapping(uf: str) -> dict:
    """Returns dict mapping 6-digit → 7-digit IBGE codes for the given UF."""
    url = f"https://servicodados.ibge.gov.br/api/v1/localidades/estados/{uf}/municipios"
    log.info(f"Buscando mapeamento IBGE para UF={uf}...")
    with urllib.request.urlopen(url, timeout=20) as r:
        raw = r.read()
    try:
        data = json.loads(gzip.decompress(raw).decode("utf-8"))
    except Exception:
        data = json.loads(raw.decode("utf-8"))
    mapping = {str(m["id"])[:6]: str(m["id"]) for m in data}
    log.info(f"Mapeamento: {len(mapping)} municípios")
    return mapping


def popular_cache(uf: str, anos: list, municipio_filter: str | None = None):
    df_all = load_parquets(uf, anos)

    df_tea = df_all[df_all["PA_CIDPRI"].astype(str).str.startswith("F84", na=False)].copy()
    log.info(f"Registros TEA (F84): {len(df_tea):,}")

    municipios = df_tea["PA_MUNPCN"].astype(str).str.strip().unique()
    log.info(f"Municípios com atendimentos TEA: {len(municipios)}")

    if municipio_filter:
        cod_6 = str(municipio_filter)[:6]
        municipios = [m for m in municipios if m == cod_6]
        log.info(f"Filtro: apenas município {cod_6}")

    ibge_map = fetch_ibge_mapping(uf)

    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()

    upsert_sql = """
        INSERT INTO datasus_cache (cache_key, data, expires_at)
        VALUES (%s, %s, NOW() + INTERVAL '30 days')
        ON CONFLICT (cache_key) DO UPDATE
        SET data = EXCLUDED.data,
            expires_at = EXCLUDED.expires_at,
            created_at = NOW()
    """

    inseridos = 0
    sem_mapeamento = 0
    ano_inicio, ano_fim = min(anos), max(anos)

    for cod_6 in municipios:
        df_mun = df_tea[df_tea["PA_MUNPCN"].astype(str).str.strip() == cod_6]
        if df_mun.empty:
            continue

        # Resolve 7-digit IBGE code; fall back to 6-digit if not in mapping
        codigo_ibge = ibge_map.get(cod_6, cod_6)
        if codigo_ibge == cod_6:
            sem_mapeamento += 1

        # SIA cache entry (used by atendimentos endpoint)
        total_atend = int(df_mun["PA_QTDAPR"].fillna(0).astype(float).sum())
        valor_total = float(df_mun["PA_VALAPR"].fillna(0).astype(float).sum())

        # Insert for both 6-digit and 7-digit keys to cover all access patterns
        for key_prefix in sorted({cod_6, codigo_ibge}):
            sia_key = f"sia:{key_prefix}:{ano_inicio}-{ano_fim}"
            sia_data = {
                "total_atendimentos": total_atend,
                "valor_pago_sigtap": valor_total,
                "procedimentos": [],
                "anos": anos,
            }
            cur.execute(upsert_sql, (sia_key, json.dumps(sia_data)))

            # Per-year SIA keys
            for ano in anos:
                if "PA_CMP" in df_mun.columns:
                    mask = df_mun["PA_CMP"].astype(str).str.startswith(str(ano))
                    atend_ano = int(df_mun.loc[mask, "PA_QTDAPR"].fillna(0).astype(float).sum())
                    valor_ano = float(df_mun.loc[mask, "PA_VALAPR"].fillna(0).astype(float).sum())
                else:
                    atend_ano = total_atend // len(anos)
                    valor_ano = valor_total / len(anos)
                cur.execute(upsert_sql, (f"sia:{key_prefix}:{ano}", json.dumps({
                    "total_atendimentos": atend_ano,
                    "valor_pago_sigtap": valor_ano,
                    "procedimentos": [],
                })))

        # Impacto cache entry — tea_total from prevalence model varies per municipality
        # Store with tea_total = total_atend as a lower-bound estimate;
        # gap/custo will be recalculated correctly when the backend serves the actual call
        # (the cache entry prevents the expensive re-download on subsequent requests)
        tea_total_est = max(total_atend, 1)
        impacto = build_impacto_entry(df_mun, anos, tea_total_est, codigo_ibge)
        impacto_key = f"impacto:{codigo_ibge}:{ano_inicio}-{ano_fim}"
        cur.execute(upsert_sql, (impacto_key, json.dumps(impacto)))

        inseridos += 1
        if inseridos % 10 == 0:
            conn.commit()
            log.info(f"  {inseridos}/{len(municipios)} municípios inseridos...")

    conn.commit()
    cur.close()
    conn.close()
    log.info(f"Concluído: {inseridos} municípios inseridos no cache PostgreSQL")
    if sem_mapeamento:
        log.warning(f"{sem_mapeamento} municípios sem mapeamento 6→7 dígitos (usaram código 6 dígitos)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pré-popula cache PostgreSQL com dados SIA-SUS")
    parser.add_argument("--uf", default="RN", help="Sigla UF (ex: RN)")
    parser.add_argument("--ano-inicio", type=int, default=2021, dest="ano_inicio")
    parser.add_argument("--ano-fim", type=int, default=2023, dest="ano_fim")
    parser.add_argument("--municipio", default=None, help="Código IBGE (6 ou 7 dígitos) — opcional")
    args = parser.parse_args()

    anos = list(range(args.ano_inicio, args.ano_fim + 1))
    popular_cache(args.uf.upper(), anos, args.municipio)
