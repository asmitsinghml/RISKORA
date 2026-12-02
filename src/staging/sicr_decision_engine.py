
import pandas as pd
import numpy as np

INPUT_PATH = "data/processed/sicr_input_data.csv"
GRADE_PATH = "data/processed/grade_mapping.csv"
APPROACH_1_PATH = "data/processed/approach_1_results.csv"
APPROACH_2_PATH = "data/processed/approach_2_results.csv"
APPROACH_3_PATH = "data/processed/approach_3_results.csv"
REFERENCE_PATH = "data/processed/sicr_reference_data.csv"

OUTPUT_PATH = "data/processed/sicr_decision_results.csv"

SELECTED_APPROACH = 3
RELATIVE_THRESHOLD = 3.5

inputs = pd.read_csv(INPUT_PATH)
grades = pd.read_csv(GRADE_PATH)
approach_1 = pd.read_csv(APPROACH_1_PATH)
approach_2 = pd.read_csv(APPROACH_2_PATH)
approach_3 = pd.read_csv(APPROACH_3_PATH)
reference = pd.read_csv(REFERENCE_PATH)

for df in [inputs, approach_1, approach_2, approach_3, reference]:
    df["account_id"] = pd.to_numeric(
        df["account_id"], errors="coerce"
    ).astype("Int64")

grades = grades.sort_values("lower_limit").reset_index(drop=True)

results = inputs.merge(
    approach_1[["account_id", "relative_pd_ratio"]].rename(
        columns={"relative_pd_ratio": "approach1_ratio"}
    ),
    on="account_id",
    how="left"
)

results = results.merge(
    approach_2[["account_id", "relative_pd_ratio"]].rename(
        columns={"relative_pd_ratio": "approach2_ratio"}
    ),
    on="account_id",
    how="left"
)

results = results.merge(
    approach_3[["account_id", "relative_pd_ratio"]].rename(
        columns={"relative_pd_ratio": "approach3_ratio"}
    ),
    on="account_id",
    how="left"
)

approach1_pd = approach_1[
    ["account_id", "reporting_12m_pd"]
].rename(columns={"reporting_12m_pd": "reporting_12m_pd"})

results = results.merge(
    approach1_pd,
    on="account_id",
    how="left"
)

lower_limits = grades["lower_limit"].to_numpy()
grade_values = grades["grade"].to_numpy()

positions = np.searchsorted(
    lower_limits,
    results["reporting_12m_pd"].to_numpy(),
    side="right"
) - 1

positions = np.clip(positions, 0, len(grade_values) - 1)

results["calculated_reporting_grade"] = grade_values[positions]

results["low_credit_risk_flag"] = (
    results["calculated_reporting_grade"] <= 5
).astype(int)

results["absolute_sicr_flag"] = (
    (results["origination_grade"] <= 5) &
    (results["calculated_reporting_grade"] > 5)
).astype(int)

if SELECTED_APPROACH == 1:
    selected_ratio = results["approach1_ratio"]
    relative_eligible = results["origination_grade"] > 5

elif SELECTED_APPROACH == 2:
    selected_ratio = results["approach2_ratio"]
    relative_eligible = results["calculated_reporting_grade"] > 5

elif SELECTED_APPROACH == 3:
    selected_ratio = results["approach3_ratio"]
    relative_eligible = results["calculated_reporting_grade"] > 5

else:
    raise ValueError("SELECTED_APPROACH must be 1, 2 or 3")

results["selected_approach_ratio"] = selected_ratio

results["relative_sicr_flag"] = (
    relative_eligible &
    (selected_ratio > RELATIVE_THRESHOLD)
).fillna(False).astype(int)

results["sicr_flag"] = (
    (results["absolute_sicr_flag"] == 1) |
    (results["relative_sicr_flag"] == 1)
).astype(int)

conditions = [
    results["dpd_90_flag"] == 1,
    results["dpd_30_flag"] == 1,
    results["low_credit_risk_flag"] == 1,
    results["sicr_flag"] == 1
]

stages = [
    "Stage 3",
    "Stage 2",
    "Stage 1",
    "Stage 2"
]

results["calculated_stage"] = np.select(
    conditions,
    stages,
    default="Stage 1"
)

results = results.merge(
    reference[["account_id", "existing_stage"]],
    on="account_id",
    how="left"
)

results["stage_match"] = (
    results["calculated_stage"].astype(str).str.strip().str.lower()
    ==
    results["existing_stage"].astype(str).str.strip().str.lower()
)

results.to_csv(OUTPUT_PATH, index=False)

print("\nSICR DECISION ENGINE COMPLETED")
print("Selected approach:", SELECTED_APPROACH)
print("Relative threshold:", RELATIVE_THRESHOLD)

print("\nStage Distribution:")
print(results["calculated_stage"].value_counts())

print("\nSICR Flag Distribution:")
print(results["sicr_flag"].value_counts())

print("\nAbsolute SICR Flags:", results["absolute_sicr_flag"].sum())
print("Relative SICR Flags:", results["relative_sicr_flag"].sum())
print("Low Credit Risk Accounts:", results["low_credit_risk_flag"].sum())

print("\nExcel Stage Validation:")
print("Matching accounts:", results["stage_match"].sum())
print("Mismatching accounts:", (~results["stage_match"]).sum())
print(
    "Stage Match Percentage:",
    round(results["stage_match"].mean() * 100, 4), "%"
)

print("\nSaved:", OUTPUT_PATH)
