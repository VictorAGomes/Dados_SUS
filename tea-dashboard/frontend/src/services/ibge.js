const BASE = "https://servicodados.ibge.gov.br/api";

// Cache in-memory da lista completa de municípios (~5570 registros, ~380KB)
let _todosCache = null;
let _cacheFetching = null;

async function getTodosMunicipios() {
  if (_todosCache) return _todosCache;
  if (_cacheFetching) return _cacheFetching;

  _cacheFetching = fetch(`${BASE}/v1/localidades/municipios?orderBy=nome`)
    .then((res) => {
      if (!res.ok) throw new Error("Erro ao buscar municípios");
      return res.json();
    })
    .then((data) => {
      _todosCache = data.map((m) => ({
        id: m.id,
        nome: m.nome,
        uf: m.microrregiao?.mesorregiao?.UF?.sigla ?? "—",
        codigoIbge: String(m.id),
        _nomeNorm: m.nome.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase(),
      }));
      _cacheFetching = null;
      return _todosCache;
    });

  return _cacheFetching;
}

// Pré-carregar em segundo plano assim que o módulo é importado
getTodosMunicipios().catch(() => {});

export async function searchMunicipios(nome) {
  if (!nome || nome.length < 2) return [];

  const todos = await getTodosMunicipios();
  const query = nome.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();

  return todos
    .filter((m) => m._nomeNorm.includes(query))
    .slice(0, 20)
    .map(({ _nomeNorm, ...m }) => m);
}

export async function fetchPopulacao(codigoIbge) {
  const res = await fetch(
    `${BASE}/v3/agregados/9514/periodos/2022/variaveis/93?localidades=N6[${codigoIbge}]`
  );
  if (!res.ok) throw new Error("Erro ao buscar população");
  const data = await res.json();
  try {
    const serie = data[0].resultados[0].series[0];
    return {
      populacao: parseInt(serie.serie["2022"], 10),
      nome: serie.localidade.nome,
      fonte: "IBGE_CENSO_2022",
      ano: 2022,
    };
  } catch {
    return null;
  }
}
