import pandas as pd
import logging
from load_data import load_data

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def process_data(saldo_inicial_2024: float = None) -> pd.DataFrame:
    df_vp24_25, df_vp21_23 = load_data()

    # Remover espaços extras nos nomes das colunas
    df_vp24_25.columns = df_vp24_25.columns.str.strip()
    df_vp21_23.columns = df_vp21_23.columns.str.strip()

    # Função para padronizar fluxo de caixa
    def normalize_cashflow(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()  # evita SettingWithCopyWarning
        df = df.loc[:, ~df.columns.duplicated()]  # remove colunas duplicadas

        colunas_lower = [c.lower() for c in df.columns]

        if "recebido" in colunas_lower and "pago" in colunas_lower:
            df.loc[:, "Entrada"] = pd.to_numeric(
                df.iloc[:, colunas_lower.index("recebido")].str.replace("R$", "").str.replace(".", "").str.replace(",", "."),
                errors="coerce"
            )
            df.loc[:, "Saida"] = pd.to_numeric(
                df.iloc[:, colunas_lower.index("pago")].str.replace("R$", "").str.replace(".", "").str.replace(",", "."),
                errors="coerce"
            )
        elif "entrada" in colunas_lower and "saída" in colunas_lower:
            df.loc[:, "Entrada"] = pd.to_numeric(
                df.iloc[:, colunas_lower.index("entrada")].str.replace("R$", "").str.replace(".", "").str.replace(",", "."),
                errors="coerce"
            )
            df.loc[:, "Saida"] = pd.to_numeric(
                df.iloc[:, colunas_lower.index("saída")].str.replace("R$", "").str.replace(".", "").str.replace(",", "."),
                errors="coerce"
            )
        else:
            raise ValueError("Formato de planilha não reconhecido.")

        if "data" in colunas_lower:
            df.loc[:, "Data"] = pd.to_datetime(
                df.iloc[:, colunas_lower.index("data")],
                errors="coerce",
                dayfirst=True
            )
        else:
            raise ValueError("Coluna de data não encontrada.")

        return df[["Data", "Entrada", "Saida"]]

    # Normaliza os DataFrames
    df_vp24_25 = normalize_cashflow(df_vp24_25)
    df_vp21_23 = normalize_cashflow(df_vp21_23)

    # Concatena e ordena os DataFrames, respectivamente
    df_all = pd.concat([df_vp21_23, df_vp24_25], ignore_index=True)
    df_all = df_all.sort_values(by="Data")

    # Substitui valores NaN
    df_all["Entrada"] = df_all["Entrada"].astype(float).fillna(0)
    df_all["Saida"] = df_all["Saida"].astype(float).fillna(0)

    # Calcular fluxo diário
    df_all["Fluxo_diario"] = df_all["Entrada"] - df_all["Saida"]

    # Agregar por data
    df_all = df_all.groupby("Data", as_index=False)["Fluxo_diario"].sum()

    # Reordena a indexação do DataFrames por frequência diária
    data_min = df_all["Data"].min()
    data_max = df_all["Data"].max()
    datas_completas = pd.date_range(start=data_min, end=data_max, freq="D")
    df_all = df_all.set_index("Data").reindex(datas_completas)

    '''
    ---- Revisar ----
    '''
    # Interpolação linear + média móvel
    df_all["Fluxo_diario"] = df_all["Fluxo_diario"].interpolate(method="linear")
    df_all["Fluxo_diario"] = df_all["Fluxo_diario"].fillna(
        df_all["Fluxo_diario"].rolling(window=7, min_periods=1, center=True).mean()
    )

    df_all = df_all.reset_index().rename(columns={"index": "Data"})

    # Cálculo de saldo com base no saldo inicial de 2024 (Precisou ser estimado)
    if saldo_inicial_2024 is not None:
        if pd.Timestamp("2024-01-01") in df_all["Data"].values:
            idx_inicio_2024 = df_all[df_all["Data"] == "2024-01-01"].index[0]
            df_all.loc[idx_inicio_2024, "Saldo"] = saldo_inicial_2024
            for i in range(idx_inicio_2024 + 1, len(df_all)):
                df_all.loc[i, "Saldo"] = df_all.loc[i - 1, "Saldo"] + df_all.loc[i, "Fluxo_diario"]
            for i in range(idx_inicio_2024 - 1, -1, -1):
                df_all.loc[i, "Saldo"] = df_all.loc[i + 1, "Saldo"] - df_all.loc[i + 1, "Fluxo_diario"]
        else:
            logging.warning("Data 2024-01-01 não encontrada para cálculo do saldo inicial.")

    # Preparar para Prophet
    df_prophet = df_all.rename(columns={"Data": "ds", "Fluxo_diario": "y"})

    return df_prophet

if __name__ == "__main__":
    SALDO_INICIAL_2024 = 55267.4
    df_final = process_data(saldo_inicial_2024=SALDO_INICIAL_2024)
    df_final.to_csv("dados_finais.csv")
    print(df_final.head(10))
    print(df_final.tail(10))