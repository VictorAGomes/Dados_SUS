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

DB_URL = os.getenv("DATABASE_URL", "postgresql://tea:tea_secret@localhost:5432/tea_dashboard")
CACHE_DIR = Path("data/cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def coletar_sih(uf: str, ano: int):
    log.info(f"Iniciando coleta SIH-SUS · UF={uf} · Ano={ano}")
    try:
        from pysus.online_data import SIH
    except ImportError:
        log.error("PySUS não instalado. Execute: pip install PySUS")
        sys.exit(1)

    cache_path = CACHE_DIR / f"sih_{uf}_{ano}.parquet"
    if cache_path.exists():
        log.info(f"Carregando cache local: {cache_path}")
        df = pd.read_parquet(cache_path)
    else:
        log.info("Baixando arquivos .dbc do DATASUS...")
        df = SIH.load(states=[uf], years=[ano])
        if df is None or df.empty:
            log.warning("Nenhum dado retornado")
            return
        df.to_parquet(cache_path)

    df_tea = df[df["DIAG_PRINC"].astype(str).str.startswith("F84")]
    log.info(f"Internações TEA: {len(df_tea)}")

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
