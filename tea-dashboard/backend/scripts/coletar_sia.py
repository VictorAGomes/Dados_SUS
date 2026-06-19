"""
Coleta e processa dados SIA-SUS (Produção Ambulatorial) via PySUS.

Uso:
    python scripts/coletar_sia.py --uf RN --ano 2023

Os dados são armazenados em PostgreSQL como cache com TTL de 30 dias.
Arquivos .dbc originais são convertidos para parquet em data/cache/.
"""
import argparse
import json
import logging
import os
import re
import sys
import types
from pathlib import Path

import pandas as pd
import psycopg2

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

DB_URL = os.getenv("DATABASE_URL")
if not DB_URL:
    raise SystemExit("DATABASE_URL não definida. Exporte a variável antes de rodar (sem credencial padrão por segurança).")
CACHE_DIR = Path("data/cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# PS (RAAS Psicossocial) has different column names from PA (BPA)
_PS_RENAME = {
    "CIDPRI": "PA_CIDPRI",
    "MUNPAC": "PA_MUNPCN",
    "CNS_PAC": "PA_CNS_PAC",
}


def _patch_sia_format(sia_db):
    """Fix pysus 0.13.0 format() crash on files with non-contiguous digits (e.g. BIMG2305_1)."""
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


def _normalize_sia_df(df: pd.DataFrame, group: str) -> pd.DataFrame:
    """Normalize PS group columns to match PA schema so both can be concatenated."""
    df = df.copy()
    if group == "PS":
        df.rename(columns={k: v for k, v in _PS_RENAME.items() if k in df.columns}, inplace=True)
        if "PA_VALAPR" not in df.columns:
            df["PA_VALAPR"] = 0.0
    # Convert string numeric columns (pysus returns them with leading/trailing spaces)
    for col in ["PA_QTDAPR", "PA_VALAPR"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.strip(), errors="coerce").fillna(0)
    return df


def coletar_sia(uf: str, ano: int):
    log.info(f"Iniciando coleta SIA-SUS · UF={uf} · Ano={ano}")
    try:
        from pysus.online_data.SIA import SIA
    except ImportError:
        log.error("PySUS não instalado. Execute: pip install PySUS")
        sys.exit(1)

    log.info("Conectando ao FTP do DATASUS...")
    sia_db = _patch_sia_format(SIA().load())

    frames = []
    for group in ["PS", "PA"]:
        files = sia_db.get_files(group=group, uf=uf, year=ano)
        if not files:
            log.warning(f"Nenhum arquivo {group} encontrado para UF={uf} Ano={ano}")
            continue
        log.info(f"Baixando {len(files)} arquivo(s) {group}...")
        ps = sia_db.download(files, local_dir=str(CACHE_DIR))
        df = _parquet_sets_to_df(ps)
        if not df.empty:
            frames.append(_normalize_sia_df(df, group))

    if not frames:
        log.warning("Nenhum dado retornado pelo PySUS")
        return

    df = pd.concat(frames, ignore_index=True)
    log.info(f"Total de registros baixados: {len(df)}")

    # Filtrar TEA (CID F84.x)
    df_tea = df[df["PA_CIDPRI"].astype(str).str.startswith("F84")]
    log.info(f"Registros TEA encontrados: {len(df_tea)}")

    # Agregar por município
    agrupado = (
        df_tea.groupby("PA_MUNPCN")
        .agg(
            total_atendimentos=("PA_QTDAPR", "sum"),
            valor_pago_sigtap=("PA_VALAPR", "sum"),
        )
        .reset_index()
    )

    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    inseridos = 0
    for _, row in agrupado.iterrows():
        cod = str(row["PA_MUNPCN"])
        cache_key = f"sia:{cod}:{ano}"
        data = {
            "total_atendimentos": int(row["total_atendimentos"]),
            "valor_pago_sigtap": float(row["valor_pago_sigtap"]),
            "procedimentos": [],
        }
        cur.execute("""
            INSERT INTO datasus_cache (cache_key, data, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '30 days')
            ON CONFLICT (cache_key) DO UPDATE
            SET data = EXCLUDED.data, expires_at = EXCLUDED.expires_at, created_at = NOW()
        """, (cache_key, json.dumps(data)))
        inseridos += 1

    conn.commit()
    cur.close()
    conn.close()
    log.info(f"Municípios processados e salvos no PostgreSQL: {inseridos}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Coletar SIA-SUS via PySUS")
    parser.add_argument("--uf", required=True, help="Sigla da UF (ex: RN)")
    parser.add_argument("--ano", type=int, default=2023, help="Ano")
    args = parser.parse_args()
    coletar_sia(args.uf.upper(), args.ano)
