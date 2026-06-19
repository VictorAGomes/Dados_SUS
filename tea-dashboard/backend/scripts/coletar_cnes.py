"""
Coleta estabelecimentos CNES via PySUS.

Tipos relevantes para TEA:
  70 = CAPS
  71 = CAPSi  (mais relevante)
  72 = CAPS AD
  36 = Clínica/Centro de Especialidade
  15 = CER
  01 = APAE

ATENÇÃO: CNES usa código de município com 6 dígitos.
         IBGE usa 7 dígitos (com dígito verificador).
         Sempre truncar para 6 dígitos antes de comparar.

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

DB_URL = os.getenv("DATABASE_URL")
if not DB_URL:
    raise SystemExit("DATABASE_URL não definida. Exporte a variável antes de rodar (sem credencial padrão por segurança).")
CACHE_DIR = Path("data/cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

TIPOS_TEA = {
    "70": "CAPS",
    "71": "CAPSi",
    "72": "CAPS AD",
    "36": "Clínica/Especialidade",
    "15": "CER",
    "01": "APAE",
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


def coletar_cnes(uf: str):
    log.info(f"Iniciando coleta CNES · UF={uf}")
    try:
        from pysus.online_data.CNES import CNES
    except ImportError:
        log.error("PySUS não instalado.")
        sys.exit(1)

    log.info("Conectando ao FTP do DATASUS (carregando grupo ST)...")
    # CNES usa subdirectórios por grupo — load("ST") carrega apenas o grupo ST
    cnes_db = CNES().load("ST")

    # Ano mais recente disponível (2024 ou 2023 como fallback)
    files = cnes_db.get_files(group="ST", uf=uf, year=2024)
    if not files:
        log.warning("Sem arquivos para 2024, tentando 2023...")
        files = cnes_db.get_files(group="ST", uf=uf, year=2023)
    if not files:
        log.warning(f"Nenhum arquivo CNES/ST encontrado para UF={uf}")
        return

    log.info(f"Baixando {len(files)} arquivo(s) CNES/ST...")
    ps = cnes_db.download(files, local_dir=str(CACHE_DIR))
    df = _parquet_sets_to_df(ps)

    if df.empty:
        log.warning("Nenhum dado retornado")
        return

    # Normaliza TP_UNID com zero à esquerda (ex: "1" → "01")
    df["TP_UNID"] = df["TP_UNID"].astype(str).str.zfill(2)
    # Normaliza CODUFMUN para 6 dígitos
    df["CODUFMUN"] = df["CODUFMUN"].astype(str).str.strip()

    conn = psycopg2.connect(DB_URL)
    cur = conn.cursor()

    municipios = df["CODUFMUN"].unique()
    log.info(f"Municípios encontrados: {len(municipios)}")

    for cod_mun in municipios:
        cod = str(cod_mun).zfill(6)
        df_mun = df[df["CODUFMUN"] == cod_mun]
        df_rel = df_mun[df_mun["TP_UNID"].isin(TIPOS_TEA.keys())]

        contagens = {}
        for tipo, desc in TIPOS_TEA.items():
            n = int((df_mun["TP_UNID"] == tipo).sum())
            if n > 0:
                contagens[desc] = n

        estabelecimentos = []
        for _, row in df_rel.iterrows():
            estabelecimentos.append({
                "nome": str(row.get("NOMEFANT", row.get("RAZAOSOC", ""))).strip() or None,
                "tipo_codigo": str(row.get("TP_UNID", "")).zfill(2),
                "tipo_descricao": TIPOS_TEA.get(str(row.get("TP_UNID", "")).zfill(2), "Outro"),
                "logradouro": str(row.get("LOGRADOURO", "")).strip() or None,
                "bairro": str(row.get("BAIRRO", "")).strip() or None,
                "cep": str(row.get("COD_CEP", "")).strip() or None,
                "cnes": str(row.get("CNES", "")).strip() or None,
            })

        data = {
            "estabelecimentos": estabelecimentos,
            "contagens": contagens,
            "total": len(estabelecimentos),
            "sem_dados": len(estabelecimentos) == 0,
        }

        # cache_key usa 6 dígitos (sem dígito verificador do IBGE)
        cache_key = f"cnes:{cod}"
        cur.execute("""
            INSERT INTO datasus_cache (cache_key, data, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '30 days')
            ON CONFLICT (cache_key) DO UPDATE
            SET data = EXCLUDED.data, expires_at = EXCLUDED.expires_at, created_at = NOW()
        """, (cache_key, json.dumps(data)))

    conn.commit()
    cur.close()
    conn.close()
    log.info(f"CNES processado · {len(municipios)} municípios · UF={uf}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--uf", required=True)
    args = parser.parse_args()
    coletar_cnes(args.uf.upper())
