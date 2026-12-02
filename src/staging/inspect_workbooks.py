
import pandas as pd
from pathlib import Path

source = Path(r"C:\Users\asmit\Desktop\IFRS 9 Practice\2.2.1 SICR_dummy example_class.xlsx")
output = Path("data/processed/sicr_base_data.csv")

df = pd.read_excel(source, sheet_name="3", header=3)

selected = df.iloc[:, list(range(16)) + list(range(57, 63))].copy()

selected.columns = [
    "account_id", "ttc_pd", "ttc_q_pd", "pit_pd_12m",
    "grade", "maturity", "res_q", "lcr",
    "absolute_threshold", "relative_threshold",
    "dpd_30_flag", "dpd_90_flag", "existing_stage",
    "pd_change", "dpd_30", "q1",
    "approach1_rep", "approach1_origin",
    "approach2_rep", "approach2_origin",
    "approach3_rep", "approach3_origin"
]

selected = selected.dropna(subset=["account_id"])
selected.to_csv(output, index=False)

print("Updated dataset saved")
print("Shape:", selected.shape)
print(selected.iloc[:, -6:].head())
