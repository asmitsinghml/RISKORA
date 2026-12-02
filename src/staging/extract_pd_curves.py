
import pandas as pd
from pathlib import Path
from openpyxl import load_workbook

source = Path(
    r"C:\Users\asmit\Desktop\IFRS 9 Practice\2.2.1 SICR_dummy example_class.xlsx"
)

output = Path("data/processed")
output.mkdir(parents=True, exist_ok=True)

wb = load_workbook(source, data_only=True, read_only=True)

origin = pd.read_excel(source, sheet_name="2", header=4)
reporting = pd.read_excel(source, sheet_name="3", header=4)

origin_curve = origin.iloc[:, [0] + list(range(30, 50))].copy()
reporting_curve = reporting.iloc[:, [0] + list(range(15, 35))].copy()

origin_curve.columns = ["account_id"] + [
    f"origin_q{i}" for i in range(1, 21)
]

reporting_curve.columns = ["account_id"] + [
    f"reporting_q{i}" for i in range(1, 21)
]

curves = origin_curve.merge(
    reporting_curve,
    on="account_id",
    how="inner"
)

curves.to_csv(output / "sicr_pd_curves.csv", index=False)

print("PD curve extraction completed")
print("Shape:", curves.shape)
print(curves.head().to_string(index=False))
print("Saved:", output / "sicr_pd_curves.csv")

wb.close()
