
import pandas as pd
import numpy as np
from pathlib import Path

curves = pd.read_csv("data/processed/sicr_pd_curves.csv")
inputs = pd.read_csv("data/processed/sicr_input_data.csv")
reference = pd.read_csv("data/processed/sicr_reference_data.csv")

df = curves.merge(
    inputs[["account_id", "res_q"]],
    on="account_id",
    how="inner"
)

origin_cols = [f"origin_q{i}" for i in range(1, 21)]
reporting_cols = [f"reporting_q{i}" for i in range(1, 21)]

def reporting_residual(row):
    periods = int(row["res_q"])
    values = row[reporting_cols[:periods]]
    if periods <= 0 or values.isna().any():
        return np.nan
    return 1 - np.prod(1 - values)

def origination_residual(row):
    periods = int(row["res_q"])
    start = 2
    end = start + periods - 1

    if periods <= 0 or end > 20:
        return np.nan

    values = row[[f"origin_q{i}" for i in range(start, end + 1)]]

    if values.isna().any():
        return np.nan

    return values.sum()

df["reporting_residual_pd"] = df.apply(reporting_residual, axis=1)
df["expected_origin_residual_pd"] = df.apply(origination_residual, axis=1)

df["relative_pd_ratio"] = (
    df["reporting_residual_pd"] /
    df["expected_origin_residual_pd"].replace(0, np.nan)
)

reference = reference[
    ["account_id", "approach3_rep", "approach3_origin"]
]

results = df.merge(reference, on="account_id", how="left")

results["reporting_difference"] = (
    results["reporting_residual_pd"] - results["approach3_rep"]
)

results["origination_difference"] = (
    results["expected_origin_residual_pd"] - results["approach3_origin"]
)

results.to_csv("data/processed/approach_3_results.csv", index=False)

print("Approach 3 recalculated")
print(results[[
    "account_id",
    "res_q",
    "expected_origin_residual_pd",
    "approach3_origin",
    "reporting_residual_pd",
    "approach3_rep",
    "relative_pd_ratio"
]].head(10).to_string(index=False))

print("\nMaximum origination difference:",
      results["origination_difference"].abs().max())

print("Maximum reporting difference:",
      results["reporting_difference"].abs().max())

print("Saved: data/processed/approach_3_results.csv")
