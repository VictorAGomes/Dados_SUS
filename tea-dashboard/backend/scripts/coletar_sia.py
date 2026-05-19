"""
Coleta e processa dados SIA-SUS (Produção Ambulatorial) via PySUS.

Uso:
    python scripts/coletar_sia.py --uf RN --ano 2023

Os dados são armazenados em PostgreSQL como cache com TTL de 30 dias.
Arquivos .dbc originais são salvos em data/cache/ para reutilização.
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


def coletar_sia(uf: str, ano: int):
    log.info(f"Iniciando coleta SIA-SUS · UF={uf} · Ano={ano}")
    try:
        from pysus.online_data import SIA
    except ImportError:
        log.error("PySUS não instalado. Execute: pip install PySUS")
        sys.exit(1)

    cache_path = CACHE_DIR / f"sia_{uf}_{ano}.parquet"
    if cache_path.exists():
        log.info(f"Carregando cache local: {cache_path}")
        df = pd.read_parquet(cache_path)
    else:
        log.info("Baixando arquivos .dbc do DATASUS...")
        df = SIA.load(group="PS", states=[uf], years=[ano])
        if df is None or df.empty:
            log.warning("Nenhum dado retornado pelo PySUS")
            return
        df.to_parquet(cache_path)
        log.info(f"Cache salvo: {cache_path}")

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
