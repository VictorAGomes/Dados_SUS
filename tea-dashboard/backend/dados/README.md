# Dados SIOPS

O arquivo `siops_302_XXXX.csv` deve ser baixado manualmente:

1. Acesse http://siops.datasus.gov.br
2. Vá em **Relatórios → Despesas por Subfunção**
3. Selecione **Subfunção 302 (Assistência Hospitalar e Ambulatorial)** ou **302 (Saúde Mental)**
4. Escolha o ano e exporte como CSV
5. Salve nesta pasta como `siops_302_2022.csv`

## Uso

```bash
make siops CSV=dados/siops_302_2022.csv
```
