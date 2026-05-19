PYTHON := .venv/bin/python
PIP    := .venv/bin/pip

# ── setup ──────────────────────────────────────────────────────────────────

.venv:
	python3 -m venv .venv
	$(PIP) install --upgrade pip -q
	$(PIP) install pandas pysus psycopg2-binary python-dotenv -q

install: .venv

# ── coleta de dados (requer PostgreSQL rodando) ────────────────────────────
# Uso:  make sia UF=RN ANO=2023
# Uso:  make sih UF=SP ANO=2023
# Uso:  make cnes UF=SP
# Uso:  make siops CSV=dados/siops_302_2022.csv

UF  ?= SP
ANO ?= 2023
CSV ?= dados/siops_302_2022.csv

sia: .venv
	$(PYTHON) scripts/coletar_sia.py --uf $(UF) --ano $(ANO)

sih: .venv
	$(PYTHON) scripts/coletar_sih.py --uf $(UF) --ano $(ANO)

cnes: .venv
	$(PYTHON) scripts/coletar_cnes.py --uf $(UF)

siops: .venv
	$(PYTHON) scripts/coletar_siops.py --csv $(CSV)

# Coleta tudo para uma UF
all-uf: sia sih cnes

.PHONY: install sia sih cnes siops all-uf
