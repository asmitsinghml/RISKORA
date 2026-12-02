
import pandas as pd
from pathlib import Path

input_path = Path("data/processed/sicr_pd_curves.csv")
reference_path = Path("data/processed/sicr_reference_data.csv")
output_path = Path("data/processed/approach_2_results.csv")

df = pd.read_csv(input_path)
reference = pd.read_csv(reference_path)

# Reporting 12-month PD
reporting_columns = [f"reporting_q{i}" for i in range(1, 5)]

df["reporting_12m_pd"] = (
    1 - (1 - df[reporting_columns]).prod(axis=1)
)

# Adjusted origination 12-month PD: shift by one quarter
adjusted_origin_columns = [
    f"origin_q{i}" for i in range(2, 6)
]

df["adjusted_origination_12m_pd"] = (
    df[adjusted_origin_columns].sum(axis=1)
)

df["relative_pd_ratio"] = (
    df["reporting_12m_pd"] /
    df["adjusted_origination_12m_pd"].replace(0, float("nan"))
)

# Excel reference comparison
reference = reference[
    ["account_id", "approach2_rep", "approach2_origin"]
]

results = df.merge(reference, on="account_id", how="left")

results["reporting_difference"] = (
    results["reporting_12m_pd"] - results["approach2_rep"]
)

results["origination_difference"] = (
    results["adjusted_origination_12m_pd"] -
    results["approach2_origin"]
)

results.to_csv(output_path, index=False)

print("Approach 2 calculation completed")
print(results[[
    "account_id",
    "adjusted_origination_12m_pd",
    "reporting_12m_pd",
    "relative_pd_ratio",
    "approach2_origin",
    "origination_difference"
]].head(10).to_string(index=False))

print("Maximum origination difference:",
      results["origination_difference"].abs().max())

print("Maximum reporting difference:",
      results["reporting_difference"].abs().max())

print("Saved:", output_path)
