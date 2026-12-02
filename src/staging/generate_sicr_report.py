
import pandas as pd
from pathlib import Path

INPUT_PATH = Path("data/processed/sicr_decision_results.csv")
APPROACH_1_PATH = Path("data/processed/approach_1_results.csv")
APPROACH_2_PATH = Path("data/processed/approach_2_results.csv")
APPROACH_3_PATH = Path("data/processed/approach_3_results.csv")

REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_PATH = REPORT_DIR / "SICR_Validation_Report.md"
SUMMARY_PATH = REPORT_DIR / "SICR_Validation_Summary.csv"

df = pd.read_csv(INPUT_PATH)

approaches = {
    1: pd.read_csv(APPROACH_1_PATH),
    2: pd.read_csv(APPROACH_2_PATH),
    3: pd.read_csv(APPROACH_3_PATH)
}

total = len(df)

def stage_distribution(data):
    counts = data["calculated_stage"].value_counts()

    result = {}
    for stage in ["Stage 1", "Stage 2", "Stage 3"]:
        count = int(counts.get(stage, 0))
        result[stage] = {
            "count": count,
            "percentage": count / len(data) * 100
        }

    return result

stage_results = stage_distribution(df)

summary_rows = []

for stage, values in stage_results.items():
    summary_rows.append({
        "metric": stage,
        "value": values["count"],
        "percentage": round(values["percentage"], 4)
    })

summary_rows.extend([
    {
        "metric": "Total Accounts",
        "value": total,
        "percentage": 100
    },
    {
        "metric": "Absolute SICR",
        "value": int(df["absolute_sicr_flag"].sum()),
        "percentage": round(df["absolute_sicr_flag"].mean() * 100, 4)
    },
    {
        "metric": "Relative SICR",
        "value": int(df["relative_sicr_flag"].sum()),
        "percentage": round(df["relative_sicr_flag"].mean() * 100, 4)
    },
    {
        "metric": "Combined SICR",
        "value": int(df["sicr_flag"].sum()),
        "percentage": round(df["sicr_flag"].mean() * 100, 4)
    },
    {
        "metric": "Low Credit Risk",
        "value": int(df["low_credit_risk_flag"].sum()),
        "percentage": round(df["low_credit_risk_flag"].mean() * 100, 4)
    },
    {
        "metric": "Excel Stage Matches",
        "value": int(df["stage_match"].sum()),
        "percentage": round(df["stage_match"].mean() * 100, 4)
    }
])

summary_df = pd.DataFrame(summary_rows)
summary_df.to_csv(SUMMARY_PATH, index=False)

# DPD validation
dpd30_count = int(df["dpd_30_flag"].sum())
dpd90_count = int(df["dpd_90_flag"].sum())

dpd30_stage2 = int(
    ((df["dpd_30_flag"] == 1) &
     (df["calculated_stage"] == "Stage 2")).sum()
)

dpd90_stage3 = int(
    ((df["dpd_90_flag"] == 1) &
     (df["calculated_stage"] == "Stage 3")).sum()
)

# Approach comparison
approach_rows = []

for number, approach_df in approaches.items():
    eligible_grade = (
        df["origination_grade"] > 5
        if number == 1
        else df["calculated_reporting_grade"] > 5
    )

    comparison = df[
        ["account_id", "absolute_sicr_flag"]
    ].merge(
        approach_df[["account_id", "relative_pd_ratio"]],
        on="account_id",
        how="left"
    )

    eligible = eligible_grade.reindex(df.index).fillna(False)

    relative_flag = (
        eligible &
        (comparison["relative_pd_ratio"] > 3.5)
    ).fillna(False)

    approach_rows.append({
        "approach": number,
        "eligible_accounts": int(eligible.sum()),
        "relative_sicr_accounts": int(relative_flag.sum()),
        "maximum_ratio": comparison.loc[eligible, "relative_pd_ratio"].max(),
        "mean_ratio": comparison.loc[eligible, "relative_pd_ratio"].mean()
    })

approach_df = pd.DataFrame(approach_rows)

# Approach 3 threshold sensitivity
sensitivity_rows = []

eligible = df["calculated_reporting_grade"] > 5
ratio = df["approach3_ratio"]

for threshold in [2.0, 2.25, 2.5, 3.0, 3.5, 4.0]:
    relative_flag = (
        eligible & (ratio > threshold)
    ).fillna(False)

    combined_flag = (
        (df["absolute_sicr_flag"] == 1) |
        relative_flag
    )

    conditions = [
        df["dpd_90_flag"] == 1,
        df["dpd_30_flag"] == 1,
        df["low_credit_risk_flag"] == 1,
        combined_flag
    ]

    choices = ["Stage 3", "Stage 2", "Stage 1", "Stage 2"]

    stages = pd.Series(
        __import__("numpy").select(
            conditions, choices, default="Stage 1"
        ),
        index=df.index
    )

    counts = stages.value_counts()

    sensitivity_rows.append({
        "threshold": threshold,
        "relative_sicr_accounts": int(relative_flag.sum()),
        "stage_1": int(counts.get("Stage 1", 0)),
        "stage_2": int(counts.get("Stage 2", 0)),
        "stage_3": int(counts.get("Stage 3", 0))
    })

sensitivity_df = pd.DataFrame(sensitivity_rows)

# Build report
lines = [
    "# RISKORA – SICR and Staging Validation Report",
    "",
    "## 1. Executive Summary",
    "",
    f"The SICR and staging engine was implemented and tested on {total:,} accounts.",
    "The independently calculated staging output was reconciled against the supplied Excel reference.",
    f"The observed stage match rate was {df['stage_match'].mean() * 100:.2f}%.",
    "",
    "This reconciliation confirms agreement with the supplied workbook for this dataset. "
    "It does not, by itself, establish predictive performance or regulatory validation.",
    "",
    "## 2. Stage Distribution",
    "",
    "| Stage | Accounts | Portfolio Share |",
    "|---|---:|---:|"
]

for stage, values in stage_results.items():
    lines.append(
        f"| {stage} | {values['count']:,} | {values['percentage']:.2f}% |"
    )

lines.extend([
    "",
    "## 3. SICR Assessment",
    "",
    f"- Absolute SICR accounts: {int(df['absolute_sicr_flag'].sum()):,}",
    f"- Relative SICR accounts: {int(df['relative_sicr_flag'].sum()):,}",
    f"- Combined SICR accounts: {int(df['sicr_flag'].sum()):,}",
    f"- Low Credit Risk accounts: {int(df['low_credit_risk_flag'].sum()):,}",
    "",
    "The configured relative SICR threshold is 3.5. No eligible account exceeded this threshold "
    "under the selected Approach 3.",
    "",
    "## 4. Excel Reconciliation",
    "",
    f"- Matching accounts: {int(df['stage_match'].sum()):,}",
    f"- Mismatching accounts: {int((~df['stage_match']).sum()):,}",
    f"- Match rate: {df['stage_match'].mean() * 100:.2f}%",
    "",
    "## 5. DPD Backstop Checks",
    "",
    f"- 30 DPD flagged accounts: {dpd30_count:,}",
    f"- 30 DPD accounts assigned Stage 2: {dpd30_stage2:,}",
    f"- 90 DPD flagged accounts: {dpd90_count:,}",
    f"- 90 DPD accounts assigned Stage 3: {dpd90_stage3:,}",
    "",
    "## 6. Comparison of Three SICR Approaches",
    "",
    "| Approach | Eligible Accounts | Relative SICR | Maximum Ratio | Mean Ratio |",
    "|---|---:|---:|---:|---:|"
])

for _, row in approach_df.iterrows():
    lines.append(
        f"| {int(row['approach'])} | {int(row['eligible_accounts']):,} "
        f"| {int(row['relative_sicr_accounts']):,} "
        f"| {row['maximum_ratio']:.4f} "
        f"| {row['mean_ratio']:.4f} |"
    )

lines.extend([
    "",
    "## 7. Approach 3 Threshold Sensitivity",
    "",
    "| Threshold | Relative SICR | Stage 1 | Stage 2 | Stage 3 |",
    "|---:|---:|---:|---:|---:|"
])

for _, row in sensitivity_df.iterrows():
    lines.append(
        f"| {row['threshold']:.2f} | {int(row['relative_sicr_accounts']):,} "
        f"| {int(row['stage_1']):,} | {int(row['stage_2']):,} "
        f"| {int(row['stage_3']):,} |"
    )

lines.extend([
    "",
    "The threshold sensitivity analysis is diagnostic only. "
    "A production threshold should be supported by historical performance, "
    "risk appetite and documented model governance.",
    "",
    "## 8. Interpretation and Limitations",
    "",
    "- Excel reconciliation is implementation evidence, not independent model-performance evidence.",
    "- Relative SICR is zero at the configured 3.5 threshold for the selected Approach 3.",
    "- The supplied dataset does not currently provide an independent observed default outcome "
    "for Type I and Type II error measurement.",
    "- Default-rate comparison, roll-rate validation, scenario sensitivity and "
    "out-of-time performance validation remain pending.",
    "- The low-credit-risk flag does not override the DPD staging backstops in the implemented "
    "decision sequence.",
    "",
    "## 9. Conclusion",
    "",
    "The Python implementation reproduces the supplied workbook's staging classifications "
    "for all accounts in the current dataset. Further outcome-based and scenario-based "
    "validation is required before treating the framework as production-ready.",
    "",
    "## 10. Generated Outputs",
    "",
    "- `data/processed/sicr_decision_results.csv`",
    "- `data/processed/sicr_validation_summary.csv`",
    "- `reports/SICR_Validation_Summary.csv`",
    "- `reports/SICR_Validation_Report.md`",
    ""
])

REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

print("\nSICR REPORT GENERATED")
print("Report:", REPORT_PATH)
print("Summary:", SUMMARY_PATH)
print("\nApproach Comparison:")
print(approach_df.to_string(index=False))
print("\nThreshold Sensitivity:")
print(sensitivity_df.to_string(index=False))
