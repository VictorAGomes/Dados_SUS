# pysus 0.13.0 requer Python <3.12.
# Setup: conda create -n tea-dashboard python=3.11 -y
#         conda run -n tea-dashboard pip install pysus==0.13.0 pandas psycopg2-binary python-dotenv

CONDA_BASE := $(shell conda info --base 2>/dev/null || echo /opt/homebrew/Caskroom/miniconda/base)
PYTHON     := $(CONDA_BASE)/envs/tea-dashboard/bin/python

# ── setup ──────────────────────────────────────────────────────────────────

install:
	conda create -n tea-dashboard python=3.11 -y
	$(CONDA_BASE)/envs/tea-dashboard/bin/pip install \
	    "pysus==0.13.0" pandas psycopg2-binary python-dotenv -q

# ── coleta de dados (requer PostgreSQL em localhost:5432) ──────────────────
# Uso:  make sia UF=RN ANO=2023
# Uso:  make sih UF=SP ANO=2023
# Uso:  make cnes UF=SP
# Uso:  make siops CSV=dados/siops_302_2022.csv

UF  ?= SP
ANO ?= 2023
CSV ?= dados/siops_302_2022.csv

sia:
	$(PYTHON) scripts/coletar_sia.py --uf $(UF) --ano $(ANO)

sih:
	$(PYTHON) scripts/coletar_sih.py --uf $(UF) --ano $(ANO)

cnes:
	$(PYTHON) scripts/coletar_cnes.py --uf $(UF)

siops:
	$(PYTHON) scripts/coletar_siops.py --csv $(CSV)

all-uf: sia sih cnes

.PHONY: install sia sih cnes siops all-uf
