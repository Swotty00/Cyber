# Previsão de Fluxo de Caixa com Prophet

Previsão do fluxo de caixa diário a partir dos lançamentos de um livro-caixa (Google Sheets), usando o Prophet com sazonalidade semanal e anual. O projeto cobre a ingestão via API, a normalização de duas planilhas com formatos diferentes, o treino, a avaliação em um período de teste reservado e a validação cruzada temporal.

> **Contexto:** projeto inicial de previsão de fluxo de caixa dentro da CEFET Jr., empresa júnior do CEFET-RJ.
> **Dados:** livro-caixa da CEFET Jr., usado com autorização. Os dados não devem ser reproduzidos nem distribuídos por terceiros (ver "Sobre os dados").

---

## Pipeline

```
Google Sheets (2 planilhas "Livro Diário")
        │  data/load_data.py   — gspread + service account
        ▼
Normalização e série diária
        │  data/processor.py   — gera data/dados_finais.csv
        ▼
Treino, previsão e avaliação
        │  model/ml_prophet.py — gera model/prophet_model.joblib e model/forecast_results.csv
        ▼
Gráfico
           data/plot_data.py   — gera data/plots/forecast_plot.png
```

### 1. Ingestão (`data/load_data.py`)
Conecta ao Google Sheets com uma service account do Google Cloud e lê a aba "Livro Diário" de duas planilhas: uma de 2021–2023 e outra de 2024–2025.

### 2. Processamento (`data/processor.py`)
- As duas planilhas usam nomes de coluna diferentes ("Recebido"/"Pago" e "Entrada"/"Saída"). A função `normalize_cashflow` detecta o formato e converte para um esquema único `Data, Entrada, Saida`.
- Os valores monetários em texto (`R$ 1.234,56`) são convertidos para número. As datas são lidas no formato brasileiro (`dayfirst=True`).
- O fluxo diário é calculado como `Entrada − Saída` e agregado por dia.
- A série é reindexada para frequência diária contínua (de 01/11/2021 a 30/07/2025, 1.368 dias). Os dias sem lançamento são preenchidos por interpolação linear. As bordas da série, onde a interpolação não alcança, são preenchidas por média móvel centrada de 7 dias. A justificativa está em "Decisões de dados".
- O saldo acumulado é reconstruído a partir de um saldo inicial em 01/01/2024, que precisou ser estimado.
- A saída está no formato do Prophet (`ds`, `y`).

### 3. Modelo (`model/ml_prophet.py`)
- **Prophet** com sazonalidade semanal e anual, sem sazonalidade diária.
- **Split temporal:** treino até 29/12/2024 (1.155 dias) e teste de 30/12/2024 a 30/07/2025 (213 dias). Não há embaralhamento, para evitar vazamento do futuro no treino.
- **Intervalos de previsão de 80% e 95%.** Como o Prophet calcula um único `interval_width` por modelo, um segundo modelo é treinado sobre o mesmo histórico só para obter o intervalo de 95%.
- **Avaliação no teste:** RMSE, MAE e cobertura empírica dos intervalos (percentual de dias reais dentro de cada faixa).
- **Validação cruzada temporal** (`prophet.diagnostics.cross_validation`): janela inicial de 365 dias, novo corte a cada 180 dias e horizonte de 90 dias.

## Resultados

Versão atual, ainda com os dias sem lançamento preenchidos por interpolação (ver Limitações). Valores em R$ por dia, no teste de 30/12/2024 a 30/07/2025 (213 dias).

| Modelo | RMSE | MAE |
|---|---|---|
| **Prophet** | 3.228,05 | 1.638,22 |
| Baseline: prever 0 | 3.171,20 | 1.507,49 |
| Baseline: média do treino | 3.171,46 | 1.501,59 |
| Baseline: mediana do treino | 3.182,39 | 1.496,90 |
| Baseline: média por dia da semana | 3.183,07 | 1.518,12 |
| Baseline: repetir a última semana do treino | 3.376,55 | 2.144,68 |

| Intervalo | Cobertura nominal | Cobertura no teste |
|---|---|---|
| 80% | 80% | 90,14% |
| 95% | 95% | 96,24% |

Validação cruzada (4 cortes no período de treino, horizonte de 90 dias): RMSE médio de 2.239,66 e MAE médio de 1.520,35.

**Leitura dos resultados.** No período de teste, o Prophet **não supera** baselines constantes. Prever fluxo zero todo dia, ou a média do treino, erra menos. O fluxo diário tem média próxima de zero (R$ 14) e desvio de R$ 3.171, ou seja, é dominado por lançamentos pontuais que a sazonalidade semanal e anual não explica. Os intervalos são mais largos que o necessário: o de 80% contém 90% dos dias reais. Os próximos passos estão em "Limitações e próximos passos".

![Previsão](data/plots/forecast_plot.png)

## Decisões de dados

### Dias sem lançamento: por que interpolar

O livro-caixa tem dias sem nenhum lançamento, e esses dias não significam todos a mesma coisa. Houve períodos em que ninguém registrava as movimentações, como nas trocas de gestão. Preencher esses períodos com zero faria o modelo aprender que não houve entrada nem saída de dinheiro, o que é falso. Por isso, a versão atual interpola linearmente os dias vazios, em vez de usar zero.

### O que uma análise posterior mostrou

Uma análise das lacunas, feita depois do treino, mostrou que a interpolação resolve mal os dois casos:

| Tamanho da lacuna | Lacunas | Dias |
|---|---|---|
| 1 a 3 dias | 140 | 229 |
| 4 a 7 dias | 16 | 75 |
| 12 dias (nov/2021) | 1 | 12 |
| 96 dias (out/2023 a jan/2024) | 1 | 96 |

- **Lacunas curtas (156 das 158) são, em sua maioria, ausência real de movimento.** 188 dos 412 dias interpolados são sábados ou domingos. A interpolação leva valores de dias úteis para o fim de semana e distorce a sazonalidade semanal que o modelo tenta aprender.
- **Na lacuna longa, a interpolação também afirma algo que não se sabe.** A reta entre o dia anterior (−R$ 1.070,66) e o seguinte (−R$ 1.400,00) preenche 96 dias com saídas de cerca de R$ 1.200 por dia.
- **O período de teste também tem dias interpolados** (40 de 213). Parte das métricas mede o erro contra valores preenchidos, e não observados.

### Correção planejada

Separar três situações:

1. **Dia sem lançamento num período com registro → 0.**
2. **Período sem registro → valor ausente (NaN).** O Prophet ajusta o modelo ignorando valores ausentes no histórico, então não aprende nem zero nem uma movimentação inventada. Esses dias também saem da avaliação. Critério proposto: lacunas acima de 7 dias, confirmadas pelo histórico de gestões.
3. **Eventos anuais em datas variáveis → parâmetro `holidays` do Prophet**, com as datas de cada ano.

## Limitações e próximos passos

- **O modelo não supera baselines simples no nível diário.** Os próximos passos são incluir os baselines no código de avaliação e testar a previsão agregada por semana ou por mês, que é a granularidade útil para planejar caixa.
- **Tratamento das lacunas:** ver "Decisões de dados".
- **Janela inicial da validação cruzada curta demais.** Com `initial="365 days"`, o primeiro corte tem menos de um ano de dados para estimar a sazonalidade anual, e o Prophet emite um aviso sobre isso. A correção prevista é `initial="730 days"`.
- **Os baselines da tabela de resultados foram calculados à parte,** sobre o mesmo split. Ainda não estão no código.
- **Saldo inicial estimado.** O saldo de 01/01/2024 não estava nas planilhas, e essa data cai dentro da lacuna de 96 dias. O saldo acumulado serve só para leitura e não entra no modelo.
- **Uma única série, sem variáveis externas.** O modelo não usa calendário de eventos, feriados nem regressores.

## Como rodar

Pré-requisito: Python 3.10+ (64 bits).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

O arquivo `data/dados_finais.csv` já vem no repositório, então os passos 2 e 3 rodam sem credenciais. O passo 1 lê as planilhas originais e exige uma service account do Google Cloud com acesso de leitura a elas. O arquivo JSON da credencial **não** está no repositório e é ignorado pelo `.gitignore`. Coloque-o em `data/` com o nome esperado por `load_data.py`, ou ajuste o caminho no código.

```bash
# 1. Processamento: rode de dentro de data/ (o import e o CSV de saída são relativos a essa pasta)
cd data && python processor.py && cd ..

# 2. Treino e avaliação: rode da raiz
python model/ml_prophet.py

# 3. Gráfico: rode da raiz
python data/plot_data.py
```

## Sobre os dados

Os dados são da CEFET Jr. e foram usados com autorização. Eles não devem ser distribuídos nem reutilizados por terceiros.
