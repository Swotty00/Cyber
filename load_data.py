import pandas as pd
import gspread

gc = gspread.service_account(filename='ascendant-talon-468503-p0-45194feb70c1.json')

VP24_25_ID = "REMOVIDO"
VP21_23_ID = "REMOVIDO"

sh = gc.open_by_key(VP24_25_ID)

ws = sh.worksheet("Livro Diário")

data = ws.get_all_values()
df = pd.DataFrame(data[1:], columns=data[0])
print(df)