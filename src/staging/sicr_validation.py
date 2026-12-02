
import pandas as pd
import numpy as np
from pathlib import Path

INPUT_PATH = "data/processed/sicr_decision_results.csv"
APPROACH_1_PATH = "data/processed/approach_1_results.csv"
APPROACH_2_PATH = "data/processed/approach_2_results.csv"
APPROACH_3_PATH = "data/processed/approach_3_results.csv"

OUTPUT_DIR = Path("data/processed")
DETAIL_PATH = OUTPUT_DIR / "sicr_validation_details.csv"
SUMMARY_PATH = OUTPUT_DIR / "sicr_validation_summary.csv"

RELATIVE_THRESHOLDS = [2.0, 2.5, 3.0, 3.5, 4.0]

df = pd.read_csv(INPUT_PATH)

approach_files = {
    1: APPROACH_1_PATH,
    2: APPROACH_2_PATH,
    3: APPROACH_3_PATH
}

approaches = {
    number: pd.read_csv(path)
    for number, path in approach_files.items()
}

total_accounts = len(df)
summary = []

def add_check(check_name, value, details):
    summary.append({
        "validation_check": check_name,
        "result": value,
        "details": details
    })

def stage_counts(data):
    counts = data["calculated_stage"].value_counts()
    return {
        "Stage 1": int(counts.get("Stage 1", 0)),
        "Stage 2": int(counts.get("Stage 2", 0)),
        "Stage 3": int(counts.get("Stage 3", 0))
    }

def assign_stage(data, sicr_flag):
    conditions = [
        data["dpd_90_flag"].eq(1),
        data["dpd_30_flag"].eq(1),
        data["low_credit_risk_flag"].eq(1),
        sicr_flag.eq(1)
    ]

    choices = ["Stage 3", "Stage 2", "Stage 1", "Stage 2"]

    return pd.Series(
        np.select(conditions, choices, default="Stage 1"),
        index=data.index
    )

print("\nSICR VALIDATION FRAMEWORK")
print("=" * 50)

# 1. Stage distribution
counts = stage_counts(df)

for stage, count in counts.items():
    percentage = count / total_accounts * 100
    add_check(
        f"{stage} proportion",
        round(percentage, 4),
        f"{count} accounts out of {total_accounts}"
    )

print("\n1. Stage Distribution")
for stage, count in counts.items():
    print(f"{stage}: {count} ({count / total_accounts * 100:.2f}%)")

# 2. Stage reconciliation against Excel
matches = df["stage_match"].astype(str).str.lower().isin(
    ["true", "1"]
).sum()

mismatches = total_accounts - matches

add_check(
    "Excel stage reconciliation",
    round(matches / total_accounts * 100, 4),
    f"Matches: {matches}, Mismatches: {mismatches}"
)

print("\n2. Excel Stage Reconciliation")
print("Matches:", matches)
print("Mismatches:", mismatches)

# 3. DPD validation
dpd30_accounts = df["dpd_30_flag"].eq(1)
dpd90_accounts = df["dpd_90_flag"].eq(1)

dpd30_stage2 = (
    dpd30_accounts &
    df["calculated_stage"].eq("Stage 2")
).sum()

dpd90_stage3 = (
    dpd90_accounts &
    df["calculated_stage"].eq("Stage 3")
).sum()

add_check(
    "30 DPD Stage 2 treatment",
    int(dpd30_stage2),
    f"30 DPD flagged accounts: {int(dpd30_accounts.sum())}"
)

add_check(
    "90 DPD Stage 3 treatment",
    int(dpd90_stage3),
    f"90 DPD flagged accounts: {int(dpd90_accounts.sum())}"
)

print("\n3. DPD Validation")
print("30 DPD flagged accounts:", int(dpd30_accounts.sum()))
print("30 DPD accounts assigned Stage 2:", int(dpd30_stage2))
print("90 DPD flagged accounts:", int(dpd90_accounts.sum()))
print("90 DPD accounts assigned Stage 3:", int(dpd90_stage3))

# 4. Low credit risk validation
low_risk = df["low_credit_risk_flag"].eq(1)

low_risk_stage1 = (
    low_risk &
    df["calculated_stage"].eq("Stage 1")
).sum()

low_risk_stage2_or_3 = (
    low_risk &
    df["calculated_stage"].isin(["Stage 2", "Stage 3"])
).sum()

add_check(
    "Low credit risk Stage 1 treatment",
    int(low_risk_stage1),
    f"Low-risk accounts: {int(low_risk.sum())}; "
    f"Stage 2/3 exceptions: {int(low_risk_stage2_or_3)}"
)

print("\n4. Low Credit Risk Validation")
print("Low-risk accounts:", int(low_risk.sum()))
print("Low-risk accounts in Stage 1:", int(low_risk_stage1))
print("Low-risk accounts in Stage 2/3:", int(low_risk_stage2_or_3))

# 5. SICR flag analysis
absolute_count = int(df["absolute_sicr_flag"].sum())
relative_count = int(df["relative_sicr_flag"].sum())
combined_count = int(df["sicr_flag"].sum())

add_check(
    "Absolute SICR accounts",
    absolute_count,
    "Origination grade <= 5 and reporting grade > 5"
)

add_check(
    "Relative SICR accounts",
    relative_count,
    "Selected approach ratio exceeds configured threshold"
)

add_check(
    "Combined SICR accounts",
    combined_count,
    "Accounts meeting absolute or relative SICR criteria"
)

print("\n5. SICR Flag Analysis")
print("Absolute SICR:", absolute_count)
print("Relative SICR:", relative_count)
print("Combined SICR:", combined_count)

# 6. Compare all three approaches
print("\n6. Three Approach Comparison")

for number, approach_df in approaches.items():
    ratio_column = "relative_pd_ratio"

    comparison = df[
        ["account_id", "origination_grade", "calculated_reporting_grade",
         "dpd_30_flag", "dpd_90_flag", "low_credit_risk_flag",
         "absolute_sicr_flag"]
    ].merge(
        approach_df[["account_id", ratio_column]],
        on="account_id",
        how="left"
    )

    if number == 1:
        eligible = comparison["origination_grade"] > 5
    else:
        eligible = comparison["calculated_reporting_grade"] > 5

    relative_flag = (
        eligible &
        (comparison[ratio_column] > 3.5)
    ).fillna(False).astype(int)

    combined_flag = (
        (comparison["absolute_sicr_flag"] == 1) |
        (relative_flag == 1)
    ).astype(int)

    comparison["calculated_stage"] = assign_stage(
        comparison,
        combined_flag
    )

    counts_by_approach = stage_counts(comparison)

    print(f"\nApproach {number}")
    print("Relative SICR:", int(relative_flag.sum()))
    print("Stage distribution:", counts_by_approach)

    add_check(
        f"Approach {number} relative SICR",
        int(relative_flag.sum()),
        f"Stage distribution: {counts_by_approach}"
    )

# 7. Threshold sensitivity analysis for selected Approach 3
print("\n7. Threshold Sensitivity Analysis")

ratio = df["approach3_ratio"] if "approach3_ratio" in df.columns else df[
    "selected_approach_ratio"
]

eligible = df["calculated_reporting_grade"] > 5

for threshold in RELATIVE_THRESHOLDS:
    relative_flag = (
        eligible &
        (ratio > threshold)
    ).fillna(False).astype(int)

    combined_flag = (
        (df["absolute_sicr_flag"] == 1) |
        (relative_flag == 1)
    ).astype(int)

    scenario = df.copy()
    scenario["calculated_stage"] = assign_stage(
        scenario,
        combined_flag
    )

    counts_by_threshold = stage_counts(scenario)

    print(
        f"Threshold {threshold}: "
        f"Relative SICR={int(relative_flag.sum())}, "
        f"Stages={counts_by_threshold}"
    )

    add_check(
        f"Threshold sensitivity {threshold}",
        int(relative_flag.sum()),
        f"Stage distribution: {counts_by_threshold}"
    )

# 8. Type I and Type II error availability
add_check(
    "Type I / Type II error analysis",
    "Not calculated",
    "Independent observed default outcome is not available "
    "in the current input dataset."
)

print("\n8. Type I / Type II Error Analysis")
print("Not calculated: independent observed default outcome is required.")

# Save detailed account-level validation
df.to_csv(DETAIL_PATH, index=False)

# Save validation summary
summary_df = pd.DataFrame(summary)
summary_df.to_csv(SUMMARY_PATH, index=False)

print("\n" + "=" * 50)
print("VALIDATION FRAMEWORK COMPLETED")
print("Detailed output:", DETAIL_PATH)
print("Summary output:", SUMMARY_PATH)
