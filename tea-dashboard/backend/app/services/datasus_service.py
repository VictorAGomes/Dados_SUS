"""
Serviço de coleta de dados do DATASUS via PySUS.

PySUS baixa arquivos .dbc pesados (~centenas de MB). Os dados são processados
e armazenados em cache PostgreSQL com TTL de 30 dias para evitar downloads repetidos.
"""
import asyncio
import logging
import re
import types
from functools import partial
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession
from app.database.cache import pg_cache_get, pg_cache_set

logger = logging.getLogger(__name__)

PYSUS_CACHE = Path("/app/data/cache")
PYSUS_CACHE.mkdir(parents=True, exist_ok=True)

# PS (RAAS Psicossocial) uses different column names from PA (BPA)
_PS_RENAME = {
    "CIDPRI": "PA_CIDPRI",
    "MUNPAC": "PA_MUNPCN",
    "CNS_PAC": "PA_CNS_PAC",
}


def _patch_sia_format(sia_db):
    """Fix pysus 0.13.0 bug: format() crashes on files with non-contiguous digits (e.g. BIMG2305_1)."""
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


def _parquet_sets_to_df(parquet_sets):
    """Read ParquetSet(s) into a DataFrame (handles single file or directory)."""
    import pandas as pd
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


def _download_files_safe(db, files, local_dir: str) -> list:
    """Download files one-by-one, skipping corrupted/missing files on DATASUS FTP."""
    parquet_sets = []
    for f in files:
        try:
            result = db.download([f], local_dir=local_dir)
            items = result if isinstance(result, list) else [result]
            parquet_sets.extend(items)
        except Exception as e:
            logger.warning(f"Arquivo {f.name} ignorado: {e}")
    return parquet_sets


def _normalize_sia_df(df, group: str):
    """Normalize PS group column names to match PA schema."""
    import pandas as pd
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


def _load_sia_sync(uf: str, year: int, municipio: str) -> dict:
    """Carrega dados SIA-SUS filtrados por município (executado em thread separada)."""
    try:
        from pysus.online_data.SIA import SIA
        import pandas as pd

        sia_db = _patch_sia_format(SIA().load())
        frames = []
        for group in ["PS", "PA"]:
            files = sia_db.get_files(group=group, uf=uf, year=year)
            if not files:
                continue
            ps = _download_files_safe(sia_db, files, str(PYSUS_CACHE))
            df = _parquet_sets_to_df(ps)
            if not df.empty:
                frames.append(_normalize_sia_df(df, group))

        if not frames:
            return {"total_atendimentos": 0, "valor_pago_sigtap": 0.0, "procedimentos": []}

        df = pd.concat(frames, ignore_index=True)

        # Filtrar TEA (CID F84)
        df_tea = df[df["PA_CIDPRI"].astype(str).str.strip().str.upper().str.startswith("F84", na=False)]
        # CNES/SIA usam código de 6 dígitos (IBGE usa 7 com dígito verificador)
        cod_6 = str(municipio)[:6]
        df_mun = df_tea[df_tea["PA_MUNPCN"].astype(str).str.strip() == cod_6]

        if df_mun.empty:
            return {"total_atendimentos": 0, "valor_pago_sigtap": 0.0, "procedimentos": []}

        total_atend = int(df_mun["PA_QTDAPR"].fillna(0).astype(float).sum())
        valor_total = float(df_mun["PA_VALAPR"].fillna(0).astype(float).sum())

        procs = (
            df_mun.groupby("PA_PROC_ID")
            .agg(qtd=("PA_QTDAPR", "sum"), valor=("PA_VALAPR", "sum"))
            .reset_index()
            .rename(columns={"PA_PROC_ID": "procedimento"})
            .head(20)
            .to_dict("records")
        )

        return {
            "total_atendimentos": total_atend,
            "valor_pago_sigtap": valor_total,
            "procedimentos": procs,
        }
    except Exception as e:
        logger.warning(f"Erro ao carregar SIA-SUS: {e}")
        return {"total_atendimentos": 0, "valor_pago_sigtap": 0.0, "procedimentos": [], "erro": str(e)}


def _load_sih_sync(uf: str, year: int, municipio: str) -> dict:
    try:
        from pysus.online_data.SIH import SIH
        import pandas as pd

        sih_db = SIH().load()
        files = sih_db.get_files(group="RD", uf=uf, year=year)
        if not files:
            return {"total_internacoes": 0, "valor_total": 0.0, "dias_internacao": 0}

        ps = _download_files_safe(sih_db, files, str(PYSUS_CACHE))
        df = _parquet_sets_to_df(ps)

        if df.empty:
            return {"total_internacoes": 0, "valor_total": 0.0, "dias_internacao": 0}

        # SIH numeric columns arrive as strings with leading spaces
        for col in ["VAL_TOT", "DIAS_PERM"]:
            if col in df.columns and df[col].dtype == object:
                df[col] = pd.to_numeric(df[col].astype(str).str.strip(), errors="coerce").fillna(0)

        df_tea = df[df["DIAG_PRINC"].astype(str).str.strip().str.upper().str.startswith("F84", na=False)]
        cod_6 = str(municipio)[:6]
        df_mun = df_tea[df_tea["MUNIC_RES"].astype(str).str.strip() == cod_6]

        return {
            "total_internacoes": len(df_mun),
            "valor_total": float(df_mun["VAL_TOT"].sum()),
            "dias_internacao": int(df_mun["DIAS_PERM"].sum()),
        }
    except Exception as e:
        logger.warning(f"Erro ao carregar SIH-SUS: {e}")
        return {"total_internacoes": 0, "valor_total": 0.0, "dias_internacao": 0, "erro": str(e)}


CNES_TIPOS = {
    "70": "CAPS",
    "71": "CAPSi",
    "72": "CAPS AD",
    "36": "Clínica/Especialidade",
    "15": "CER",
    "01": "APAE",
}


def _estabelecimento_dict(row) -> dict:
    return {
        "nome": str(row.get("NOMEFANT", row.get("RAZAOSOC", ""))).strip() or None,
        "tipo_codigo": str(row.get("TP_UNID", "")).zfill(2),
        "tipo_descricao": CNES_TIPOS.get(str(row.get("TP_UNID", "")).zfill(2), "Outro"),
        "logradouro": str(row.get("LOGRADOURO", "")).strip() or None,
        "bairro": str(row.get("BAIRRO", "")).strip() or None,
        "cep": str(row.get("COD_CEP", "")).strip() or None,
        "cnes": str(row.get("CNES", "")).strip() or None,
    }


def _load_cnes_sync(uf: str, municipio: str) -> dict:
    try:
        from pysus.online_data.CNES import CNES
        import pandas as pd

        # CNES uses subdirs per group — must pass group name to load()
        cnes_db = CNES().load("ST")
        files = cnes_db.get_files(group="ST", uf=uf, year=2024)
        if not files:
            files = cnes_db.get_files(group="ST", uf=uf, year=2023)
        if not files:
            return {"estabelecimentos": [], "contagens": {}, "sem_dados": True}

        ps = _download_files_safe(cnes_db, files, str(PYSUS_CACHE))
        df = _parquet_sets_to_df(ps)

        if df.empty:
            return {"estabelecimentos": [], "contagens": {}, "sem_dados": True}

        # CNES usa código de 6 dígitos (IBGE usa 7 com dígito verificador)
        cod_6 = str(municipio)[:6]
        df["CODUFMUN"] = df["CODUFMUN"].astype(str).str.strip()
        df_mun = df[df["CODUFMUN"] == cod_6]

        if df_mun.empty:
            return {"estabelecimentos": [], "contagens": {}, "sem_dados": True}

        df_mun = df_mun.copy()
        df_mun["TP_UNID"] = df_mun["TP_UNID"].astype(str).str.zfill(2)
        df_rel = df_mun[df_mun["TP_UNID"].isin(CNES_TIPOS.keys())]

        estabelecimentos = [_estabelecimento_dict(row) for _, row in df_rel.iterrows()]

        contagens = {}
        for tipo, desc in CNES_TIPOS.items():
            n = int((df_mun["TP_UNID"] == tipo).sum())
            if n > 0:
                contagens[desc] = n

        return {
            "estabelecimentos": estabelecimentos,
            "contagens": contagens,
            "total": len(estabelecimentos),
            "sem_dados": len(estabelecimentos) == 0,
        }
    except Exception as e:
        logger.warning(f"Erro ao carregar CNES: {e}")
        return {"estabelecimentos": [], "contagens": {}, "sem_dados": True, "erro": str(e)}


async def get_atendimentos_sia(
    db: AsyncSession, codigo_ibge: str, uf: str,
    ano_inicio: int = 2022, ano_fim: int = 2023,
) -> dict:
    anos = list(range(ano_inicio, ano_fim + 1))
    cache_key = f"sia:{uf}:{codigo_ibge}:{ano_inicio}-{ano_fim}"
    cached = await pg_cache_get(db, cache_key)
    if cached:
        return {**cached, "tem_dados_reais": cached.get("total_atendimentos", 0) > 0, "cache_hit": True}

    loop = asyncio.get_event_loop()
    resultados = await asyncio.gather(*[
        loop.run_in_executor(None, partial(_load_sia_sync, uf, ano, codigo_ibge))
        for ano in anos
    ])

    merged: dict = {"total_atendimentos": 0, "valor_pago_sigtap": 0.0, "procedimentos": []}
    houve_erro = False
    for r in resultados:
        if r.get("erro"):
            houve_erro = True
        merged["total_atendimentos"] += r.get("total_atendimentos", 0)
        merged["valor_pago_sigtap"] += r.get("valor_pago_sigtap", 0.0)
    merged["anos"] = anos

    # Não cachear falha transitória de download como "0 atendimentos" por 30 dias
    if not (houve_erro and merged["total_atendimentos"] == 0):
        await pg_cache_set(db, cache_key, merged, ttl_days=30)
    return {**merged, "tem_dados_reais": merged["total_atendimentos"] > 0, "cache_hit": False}


async def get_internacoes_sih(
    db: AsyncSession, codigo_ibge: str, uf: str,
    ano_inicio: int = 2022, ano_fim: int = 2023,
) -> dict:
    anos = list(range(ano_inicio, ano_fim + 1))
    cache_key = f"sih:{uf}:{codigo_ibge}:{ano_inicio}-{ano_fim}"
    cached = await pg_cache_get(db, cache_key)
    if cached:
        return {**cached, "tem_dados_reais": cached.get("total_internacoes", 0) > 0}

    loop = asyncio.get_event_loop()
    resultados = await asyncio.gather(*[
        loop.run_in_executor(None, partial(_load_sih_sync, uf, ano, codigo_ibge))
        for ano in anos
    ])

    merged: dict = {"total_internacoes": 0, "valor_total": 0.0, "dias_internacao": 0}
    houve_erro = False
    for r in resultados:
        if r.get("erro"):
            houve_erro = True
        merged["total_internacoes"] += r.get("total_internacoes", 0)
        merged["valor_total"] += r.get("valor_total", 0.0)
        merged["dias_internacao"] += r.get("dias_internacao", 0)
    merged["anos"] = anos

    if not (houve_erro and merged["total_internacoes"] == 0):
        await pg_cache_set(db, cache_key, merged, ttl_days=30)
    return {**merged, "tem_dados_reais": merged["total_internacoes"] > 0}


async def get_estrutura_cnes(db: AsyncSession, codigo_ibge: str, uf: str) -> dict:
    cache_key = f"cnes:{uf}:{codigo_ibge}"
    cached = await pg_cache_get(db, cache_key)
    if cached:
        return {**cached, "tem_dados_reais": not cached.get("sem_dados", False)}

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, partial(_load_cnes_sync, uf, codigo_ibge))
    # Não cachear falha de download (exceção) por 30 dias
    if not result.get("erro"):
        await pg_cache_set(db, cache_key, result, ttl_days=30)
    return {**result, "tem_dados_reais": not result.get("sem_dados", False)}
