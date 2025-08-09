import pandas as pd
import gspread
import os

gs_consumed = gspread.service_account(os.path.join(os.getcwd(), 'ascendant-talon-468503-p0-45194feb70c1.json'))


VP24_25_ID = "REMOVIDO"
VP21_23_ID = "REMOVIDO"

sheet1 = gs_consumed.open_by_key(VP24_25_ID) 
sheet2 = gs_consumed.open_by_key(VP21_23_ID) 

read1 = sheet1.worksheet("Livro Diário")
read2 = sheet2.worksheet("Livro Diário")

data1 = read1.get_all_values()
data2 = read2.get_all_values()

df1 = pd.DataFrame(data1[1:], columns=data1[0])
df2 = pd.DataFrame(data2[1:], columns=data2[0])
print(df1)
print(df2)
