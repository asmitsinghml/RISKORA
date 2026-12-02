
import pandas as pd
from pathlib import Path

input_path = Path("data/processed/sicr_base_data.csv")
output_path = Path("data/processed/staging_results.csv")

df = pd.read_csv(input_path)

df["calculated_stage"] = "Stage 1"

df.loc[df["dpd_30_flag"] == 1, "calculated_stage"] = "Stage 2"
df.loc[df["dpd_90_flag"] == 1, "calculated_stage"] = "Stage 3"

df.to_csv(output_path, index=False)

print("Staging calculation completed")
print(df["calculated_stage"].value_counts())
print("Saved:", output_path)
