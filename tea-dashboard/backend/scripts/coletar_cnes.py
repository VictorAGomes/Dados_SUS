"""
Coleta estabelecimentos CNES via PySUS.

Foca em CAPS (tipo 70) e CER/Clínicas de Especialidade (tipo 36).

Uso:
    python scripts/coletar_cnes.py --uf RN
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


def coletar_cnes(uf: str):
    log.info(f"Iniciando coleta CNES · UF={uf}")
    try:
        from pysus.online_data import CNES
    except ImportError:
        log.error("PySUS não instalado.")
        sys.exit(1)

    cache_path = CACHE_DIR / f"cnes_{uf}_2024.parquet"
    if cache_path.exists():
        df = pd.read_parquet(cache_path)
    else:
        df = CNES.load(group="ST", states=[uf], years=[2024])
        if df is None or df.empty:
            log.warning("Nenhum dado retornado")
            return
        df.to_parquet(cache_path)

    # Tipo 70 = CAPS/CAPSi, Tipo 36 = Clínica/Centro Especialidade
    df_caps = df[df["TP_UNID"].astype(str) == "70"]
    df_cer = df[df["TP_UNID"].astype(str) == "36"]

    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()

    for cod_mun in df["CODUFMUN"].unique():
        cod = str(int(cod_mun)).zfill(6)
        mun_caps = df_caps[df_caps["CODUFMUN"] == cod_mun]
        mun_cer = df_cer[df_cer["CODUFMUN"] == cod_mun]

        capsi = len(mun_caps[mun_caps["NOMEFANT"].str.contains("CAPSI|CAPSi|capsi", na=False)])

        data = {
            "capsi": capsi,
            "caps": len(mun_caps),
            "cers": len(mun_cer),
            "clinicas_especializadas": len(mun_cer),
        }
        cache_key = f"cnes:{cod}*"  # prefixo de 6 dígitos
        cur.execute("""
            INSERT INTO datasus_cache (cache_key, data, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '30 days')
            ON CONFLICT (cache_key) DO UPDATE
            SET data = EXCLUDED.data, expires_at = EXCLUDED.expires_at, created_at = NOW()
        """, (cache_key, json.dumps(data)))

    conn.commit()
    cur.close()
    conn.close()
    log.info("CNES processado.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--uf", required=True)
    args = parser.parse_args()
    coletar_cnes(args.uf.upper())
