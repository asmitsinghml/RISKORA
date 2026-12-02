
import pandas as pd
from pathlib import Path

source = r"C:\Users\asmit\Desktop\IFRS 9 Practice\2.2.1 SICR_dummy example_class.xlsx"

df = pd.read_excel(source, sheet_name="1", header=2)

df = df.iloc[:, 2:6].copy()
df.columns = ["grade", "lower_limit", "upper_limit", "standard_error"]

df = df.dropna(subset=["grade"])
df = df[pd.to_numeric(df["grade"], errors="coerce").notna()]

df.to_csv("data/processed/grade_mapping.csv", index=False)

print("Grade mapping extracted")
print(df.to_string(index=False))
print("Saved: data/processed/grade_mapping.csv")
