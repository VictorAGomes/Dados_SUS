"""
Coleta e processa dados SIH-SUS (Internações) via PySUS.

Uso:
    python scripts/coletar_sih.py --uf RN --ano 2023
"""
import argparse
import json
import logging
import os
import sys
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


def coletar_sih(uf: str, ano: int):
    log.info(f"Iniciando coleta SIH-SUS · UF={uf} · Ano={ano}")
    try:
        from pysus.online_data.SIH import SIH
    except ImportError:
        log.error("PySUS não instalado. Execute: pip install PySUS")
        sys.exit(1)

    log.info("Conectando ao FTP do DATASUS...")
    sih_db = SIH().load()

    # RD = AIH Reduzida (tabela principal com DIAG_PRINC)
    files = sih_db.get_files(group="RD", uf=uf, year=ano)
    if not files:
        log.warning(f"Nenhum arquivo SIH/RD encontrado para UF={uf} Ano={ano}")
        return

    log.info(f"Baixando {len(files)} arquivo(s) SIH/RD...")
    ps = sih_db.download(files, local_dir=str(CACHE_DIR))
    df = _parquet_sets_to_df(ps)

    if df.empty:
        log.warning("Nenhum dado retornado")
        return

    df_tea = df[df["DIAG_PRINC"].astype(str).str.startswith("F84")]
    log.info(f"Internações TEA: {len(df_tea)}")

    # SIH numeric columns arrive as strings with leading/trailing spaces
    df_tea = df_tea.copy()
    for col in ["VAL_TOT", "DIAS_PERM"]:
        if col in df_tea.columns:
            df_tea[col] = pd.to_numeric(df_tea[col].astype(str).str.strip(), errors="coerce").fillna(0)

    agrupado = (
        df_tea.groupby("MUNIC_RES")
        .agg(
            total_internacoes=("DIAG_PRINC", "count"),
            valor_total=("VAL_TOT", "sum"),
            dias_internacao=("DIAS_PERM", "sum"),
        )
        .reset_index()
    )

    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    for _, row in agrupado.iterrows():
        cod = str(row["MUNIC_RES"])
        cache_key = f"sih:{cod}:{ano}"
        data = {
            "total_internacoes": int(row["total_internacoes"]),
            "valor_total": float(row["valor_total"]),
            "dias_internacao": int(row["dias_internacao"]),
        }
        cur.execute("""
            INSERT INTO datasus_cache (cache_key, data, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '30 days')
            ON CONFLICT (cache_key) DO UPDATE
            SET data = EXCLUDED.data, expires_at = EXCLUDED.expires_at, created_at = NOW()
        """, (cache_key, json.dumps(data)))

    conn.commit()
    cur.close()
    conn.close()
    log.info(f"Municípios processados: {len(agrupado)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--uf", required=True)
    parser.add_argument("--ano", type=int, default=2023)
    args = parser.parse_args()
    coletar_sih(args.uf.upper(), args.ano)
