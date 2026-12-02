
import pandas as pd
from pathlib import Path

input_path = Path("data/processed/sicr_base_data.csv")
output_path = Path("data/processed/pd_sicr_results.csv")

df = pd.read_csv(input_path)

approaches = [1, 2, 3]

for approach in approaches:
    rep = f"approach{approach}_rep"
    origin = f"approach{approach}_origin"

    df[rep] = pd.to_numeric(df[rep], errors="coerce")
    df[origin] = pd.to_numeric(df[origin], errors="coerce")

    df[f"approach{approach}_relative_change"] = (
        df[rep] / df[origin].replace(0, float("nan"))
    )

df.to_csv(output_path, index=False)

print("PD comparison completed")
print(df[[
    "account_id",
    "approach1_relative_change",
    "approach2_relative_change",
    "approach3_relative_change"
]].head(10).to_string(index=False))

print("Saved:", output_path)
