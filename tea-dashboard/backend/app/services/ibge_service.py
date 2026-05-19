import httpx
from typing import List, Optional
from app.database.cache import cache_get, cache_set


IBGE_BASE = "https://servicodados.ibge.gov.br/api"


async def buscar_municipios(nome: str) -> List[dict]:
    cache_key = f"ibge:municipios:{nome.lower()}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{IBGE_BASE}/v1/localidades/municipios",
            params={"nome": nome, "orderBy": "nome"},
        )
        resp.raise_for_status()
        data = resp.json()

    municipios = [
        {
            "id": m["id"],
            "nome": m["nome"],
            "uf": m["microrregiao"]["mesorregiao"]["UF"]["sigla"],
            "codigo_ibge": str(m["id"]),
        }
        for m in data[:20]
    ]

    await cache_set(cache_key, municipios, ttl_seconds=86400)
    return municipios


async def buscar_populacao(codigo_ibge: str) -> Optional[dict]:
    cache_key = f"ibge:populacao:{codigo_ibge}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{IBGE_BASE}/v3/agregados/9514/periodos/2022/variaveis/93",
            params={"localidades": f"N6[{codigo_ibge}]"},
        )
        resp.raise_for_status()
        data = resp.json()

    try:
        resultado = data[0]["resultados"][0]["series"][0]
        populacao = int(resultado["serie"]["2022"])
        nome = resultado["localidade"]["nome"]
        result = {
            "codigo_ibge": codigo_ibge,
            "nome": nome,
            "populacao": populacao,
            "fonte": "IBGE_CENSO_2022",
            "ano": 2022,
        }
        await cache_set(cache_key, result, ttl_seconds=86400 * 30)
        return result
    except (KeyError, IndexError, ValueError):
        return None


async def buscar_municipio_info(codigo_ibge: str) -> Optional[dict]:
    cache_key = f"ibge:info:{codigo_ibge}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{IBGE_BASE}/v1/localidades/municipios/{codigo_ibge}")
        resp.raise_for_status()
        m = resp.json()

    result = {
        "id": m["id"],
        "nome": m["nome"],
        "uf": m["microrregiao"]["mesorregiao"]["UF"]["sigla"],
        "codigo_ibge": str(m["id"]),
    }
    await cache_set(cache_key, result, ttl_seconds=86400 * 7)
    return result
