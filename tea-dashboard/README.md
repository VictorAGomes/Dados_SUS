# TEA Dashboard

Plataforma web para visualização e estimativa de dados sobre o Transtorno do Espectro Autista (TEA/autismo) por município brasileiro, destinada a gestores de saúde pública, pesquisadores e tomadores de decisão no contexto do SUS.

## Módulos

- **Prevalência** — estimativas populacionais por município aplicando taxas do Censo 2022 (IBGE)
- **Custos** — estimativa de gastos municipais com TEA com parâmetros ajustáveis

## Stack

| Camada | Tecnologia |
|--------|-----------|
| Frontend | React 18 + Tailwind CSS + Recharts |
| Backend | Python 3.11 + FastAPI |
| Dados | PySUS (DATASUS), IBGE APIs |
| Banco | PostgreSQL 16 (cache) + Redis 7 (cache curto) |
| Container | Docker + docker-compose |

## Início rápido

```bash
# Subir tudo
docker compose up --build

# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# Docs da API: http://localhost:8000/docs
```

## Desenvolvimento local (sem Docker)

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev        # http://localhost:5173
```

## Coleta de dados DATASUS

Os dados do DATASUS via PySUS são pesados (arquivos .dbc). Execute os scripts uma vez por UF/ano:

```bash
# Coletar SIA-SUS (RAAS Psicossocial — CID F84)
cd backend
python scripts/coletar_sia.py --uf RN --ano 2023

# Importar SIOPS (baixar CSV em http://siops.datasus.gov.br)
python scripts/coletar_siops.py --csv dados/siops_302_2022.csv --ano 2022
```

Dados ficam em cache PostgreSQL por 30 dias.

## Fontes de dados

| Fonte | Dados | Tipo |
|-------|-------|------|
| IBGE Censo 2022 | População municipal, taxas TEA | Dado real |
| IBGE SIDRA | População por faixa etária | Dado real |
| SIA-SUS (PySUS) | Atendimentos ambulatoriais CID F84 | Dado real |
| SIH-SUS (PySUS) | Internações CID F84 | Dado real |
| CNES | Estabelecimentos (CAPS, CER) | Dado real |
| SIOPS | Gasto declarado Saúde Mental (subfunção 302) | Declaratório |
| SIGTAP | Tabela de procedimentos SUS | Referência |

## Disclaimers obrigatórios

- Esta plataforma **NÃO** é ferramenta de diagnóstico clínico
- As estimativas são projeções estatísticas, **não** contagens individuais
- O valor SIGTAP **não** representa o custo real — apenas o repasse federal
- O SIOPS é declaratório e pode ter inconsistências
- Para fins regulatórios, use dados diretos do DATASUS/TABNET

## Metodologia de prevalência

Taxas aplicadas: Censo Demográfico 2022, IBGE (publicação maio/2025)
Cobertura SUS estimada: 38% (SIA-SUS 2021 — 9,6M atendimentos / 5,95M estimativa CDC)
Razão M:F nacional: 1,4:1

## Licença

Dados públicos do governo brasileiro (IBGE, DATASUS, SIOPS) são de domínio público.
