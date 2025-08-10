import pandas as pd
import gspread
import os
import logging
from typing import Tuple


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Conexão com a API do Cloud
def connect_to_gs(credentials_file:str)->gspread.client.Client:
    try:
        client=gspread.service_account(credentials_file)
        logging.info("Conexão com o Google Sheets estabelecida com sucesso.")
        return client
    except Exception as e:
        logging.error(f"Erro ao conectar ao Google Sheets: {e}")
        raise

# Carregar DataFrame
def load_worksheet_as_df(client:gspread.client.Client, sheet_id:str, worksheet_name:str) -> pd.DataFrame:
    try:
        sheet = client.open_by_key(sheet_id)
        worksheet = sheet.worksheet(worksheet_name)
        data = worksheet.get_all_values()
        df = pd.DataFrame(data[1:], columns=data[0])
        logging.info(f"Planilha '{worksheet_name}' carregada com sucesso ({len(df)} linhas).")
        return df
    except Exception as e:
        logging.error(f"Erro ao carregar planilha {worksheet_name}")
        raise

def load_data() -> Tuple[pd.DataFrame, pd.DataFrame]:
    credentials_path = os.path.join(os.getcwd(), "ascendant-talon-468503-p0-45194feb70c1.json")

    VP24_25_ID = "REMOVIDO"
    VP21_23_ID = "REMOVIDO"

    client = connect_to_gs(credentials_path)
    df1 = load_worksheet_as_df(client, VP24_25_ID, "Livro Diário")
    df2 = load_worksheet_as_df(client, VP21_23_ID, "Livro Diário")

    return df1, df2

if __name__ == "__main__":
    df1, df2 = load_data()
    print(df1.head())
    print(df2.head())