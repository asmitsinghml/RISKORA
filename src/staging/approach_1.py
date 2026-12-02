
import pandas as pd
from pathlib import Path

input_path = Path("data/processed/sicr_pd_curves.csv")
reference_path = Path("data/processed/sicr_reference_data.csv")
output_path = Path("data/processed/approach_1_results.csv")

df = pd.read_csv(input_path)
reference = pd.read_csv(reference_path)

origin_columns = [f"origin_q{i}" for i in range(1, 5)]
reporting_columns = [f"reporting_q{i}" for i in range(1, 5)]

df["origination_12m_pd"] = df[origin_columns].sum(axis=1)

df["reporting_12m_pd"] = (
    1 - (1 - df[reporting_columns]).prod(axis=1)
)

df["relative_pd_ratio"] = (
    df["reporting_12m_pd"] /
    df["origination_12m_pd"].replace(0, float("nan"))
)

reference = reference[["account_id", "approach1_rep", "approach1_origin"]]

results = df.merge(reference, on="account_id", how="left")

results["reporting_difference"] = (
    results["reporting_12m_pd"] - results["approach1_rep"]
)

results["origination_difference"] = (
    results["origination_12m_pd"] - results["approach1_origin"]
)

results.to_csv(output_path, index=False)

print("Approach 1 recalculated and validated")
print(results[[
    "account_id",
    "origination_12m_pd",
    "reporting_12m_pd",
    "relative_pd_ratio",
    "approach1_rep",
    "approach1_origin",
    "reporting_difference",
    "origination_difference"
]].head(10).to_string(index=False))

print("Saved:", output_path)
