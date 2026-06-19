"""
Importa dados SIOPS (Subfunção 302 — Saúde Mental) de CSV do DATASUS.

O CSV deve ser baixado manualmente em:
    http://siops.datasus.gov.br → Relatórios → Subfunção 302

Uso:
    python scripts/coletar_siops.py --csv caminho/para/siops_302_2022.csv --ano 2022
"""
import argparse
import json
import logging
import os
import sys

import pandas as pd
import psycopg2

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

DB_URL = os.getenv("DATABASE_URL")
if not DB_URL:
    raise SystemExit("DATABASE_URL não definida. Exporte a variável antes de rodar (sem credencial padrão por segurança).")


def importar_siops(csv_path: str, ano: int):
    log.info(f"Importando SIOPS: {csv_path} · Ano={ano}")

    try:
        df = pd.read_csv(csv_path, sep=";", encoding="latin-1", decimal=",")
    except Exception as e:
        log.error(f"Erro ao ler CSV: {e}")
        sys.exit(1)

    log.info(f"Colunas: {list(df.columns)}")
    log.info(f"Registros: {len(df)}")

    # Normalizar colunas — o SIOPS usa nomes variáveis entre versões
    col_map = {}
    for col in df.columns:
        col_lower = col.lower().replace(" ", "_")
        if "ibge" in col_lower or "municipio" in col_lower:
            col_map["codigo_ibge"] = col
        elif "saude_mental" in col_lower or "302" in col_lower or "despesa" in col_lower:
            col_map["valor"] = col

    if "codigo_ibge" not in col_map or "valor" not in col_map:
        log.error(f"Colunas esperadas não encontradas. Colunas disponíveis: {list(df.columns)}")
        sys.exit(1)

    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()
    inseridos = 0

    for _, row in df.iterrows():
        try:
            cod = str(int(row[col_map["codigo_ibge"]])).zfill(7)
            valor = float(str(row[col_map["valor"]]).replace(",", ".").replace(".", "")) if str(row[col_map["valor"]]) != "nan" else 0.0
            cache_key = f"siops:{cod}:{ano}"
            data = {
                "saude_mental_total": valor,
                "declarou": valor > 0,
                "alertas": [],
            }
            cur.execute("""
                INSERT INTO datasus_cache (cache_key, data, expires_at)
                VALUES (%s, %s, NOW() + INTERVAL '30 days')
                ON CONFLICT (cache_key) DO UPDATE
                SET data = EXCLUDED.data, expires_at = EXCLUDED.expires_at, created_at = NOW()
            """, (cache_key, json.dumps(data)))
            inseridos += 1
        except Exception as e:
            log.debug(f"Linha ignorada: {e}")

    conn.commit()
    cur.close()
    conn.close()
    log.info(f"Municípios importados: {inseridos}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Importar CSV SIOPS")
    parser.add_argument("--csv", required=True, help="Caminho para o CSV do SIOPS")
    parser.add_argument("--ano", type=int, default=2022)
    args = parser.parse_args()
    importar_siops(args.csv, args.ano)
