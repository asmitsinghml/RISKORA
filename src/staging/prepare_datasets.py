
import pandas as pd
from pathlib import Path

source = Path(
    r"C:\Users\asmit\Desktop\IFRS 9 Practice\2.2.1 SICR_dummy example_class.xlsx"
)

output = Path("data/processed")
output.mkdir(parents=True, exist_ok=True)

df = pd.read_excel(source, sheet_name="3", header=3)

input_df = df.iloc[:, [0, 1, 4, 5, 6, 7, 10, 11, 14]].copy()

input_df.columns = [
    "account_id",
    "ttc_pd",
    "grade",
    "maturity",
    "res_q",
    "lcr",
    "dpd_30_flag",
    "dpd_90_flag",
    "dpd_30"
]

reference_df = df.iloc[:, [0, 3, 12, 13, 57, 58, 59, 60, 61, 62]].copy()

reference_df.columns = [
    "account_id",
    "pit_pd_12m",
    "existing_stage",
    "pd_change",
    "one_year_pit_pd",
    "approach1_rep",
    "approach1_origin",
    "approach2_rep",
    "approach2_origin",
    "approach3_rep"
]

reference_df["approach3_origin"] = df.iloc[:, 63]

input_df = input_df.dropna(subset=["account_id"])
reference_df = reference_df.dropna(subset=["account_id"])

input_df.to_csv(output / "sicr_input_data.csv", index=False)
reference_df.to_csv(output / "sicr_reference_data.csv", index=False)

print("Dataset preparation completed")
print("Input dataset:", input_df.shape)
print("Reference dataset:", reference_df.shape)
print("\nReference preview:")
print(reference_df.head().to_string(index=False))
