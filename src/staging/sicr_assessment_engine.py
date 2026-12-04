
import pandas as pd
import numpy as np


def calculate_sicr_staging(
    inputs,
    approach_1,
    approach_2,
    approach_3,
    grades,
    selected_approach=3,
    relative_threshold=3.5,
    reference=None
):
    required_input = [
        "account_id",
        "origination_grade",
        "dpd_30_flag",
        "dpd_90_flag"
    ]

    required_grade = ["grade", "lower_limit"]

    for column in required_input:
        if column not in inputs.columns:
            raise ValueError(f"Missing input column: {column}")

    for column in required_grade:
        if column not in grades.columns:
            raise ValueError(f"Missing grade column: {column}")

    if selected_approach not in [1, 2, 3]:
        raise ValueError("Selected approach must be 1, 2 or 3")

    if len(grades) == 0:
        raise ValueError("Grade mapping is empty")

    inputs = inputs.copy()
    grades = grades.copy()

    approach_frames = [
        approach_1.copy(),
        approach_2.copy(),
        approach_3.copy()
    ]

    inputs["account_id"] = pd.to_numeric(
        inputs["account_id"], errors="coerce"
    ).astype("Int64")

    inputs["origination_grade"] = pd.to_numeric(
        inputs["origination_grade"], errors="coerce"
    )

    for column in ["dpd_30_flag", "dpd_90_flag"]:
        inputs[column] = pd.to_numeric(
            inputs[column], errors="coerce"
        )

    grades["grade"] = pd.to_numeric(
        grades["grade"], errors="coerce"
    )

    grades["lower_limit"] = pd.to_numeric(
        grades["lower_limit"], errors="coerce"
    )

    grades = grades.dropna(
        subset=["grade", "lower_limit"]
    ).sort_values("lower_limit").reset_index(drop=True)

    if inputs["account_id"].isna().any():
        raise ValueError("Invalid account IDs found")

    if inputs["account_id"].duplicated().any():
        raise ValueError("Duplicate account IDs found")

    if inputs[required_input[1:]].isna().any().any():
        raise ValueError("Missing required input values found")

    for column in ["dpd_30_flag", "dpd_90_flag"]:
        if not inputs[column].isin([0, 1]).all():
            raise ValueError(f"{column} must contain only 0 or 1")

    for index, frame in enumerate(approach_frames, start=1):
        required = ["account_id", "relative_pd_ratio"]

        if index == 1:
            required.append("reporting_12m_pd")

        for column in required:
            if column not in frame.columns:
                raise ValueError(
                    f"Approach {index} missing column: {column}"
                )

        frame["account_id"] = pd.to_numeric(
            frame["account_id"], errors="coerce"
        ).astype("Int64")

        if frame["account_id"].duplicated().any():
            raise ValueError(
                f"Duplicate account IDs in Approach {index}"
            )

    results = inputs.copy()

    for index, frame in enumerate(approach_frames, start=1):
        ratio_column = f"approach{index}_ratio"

        selected_columns = [
            "account_id",
            "relative_pd_ratio"
        ]

        rename_columns = {
            "relative_pd_ratio": ratio_column
        }

        if index == 1:
            selected_columns.append("reporting_12m_pd")

        results = results.merge(
            frame[selected_columns].rename(
                columns=rename_columns
            ),
            on="account_id",
            how="left",
            validate="one_to_one"
        )

    if results["reporting_12m_pd"].isna().any():
        raise ValueError(
            "Reporting 12-month PD missing for some accounts"
        )

    lower_limits = grades["lower_limit"].to_numpy()
    grade_values = grades["grade"].to_numpy()

    positions = np.searchsorted(
        lower_limits,
        results["reporting_12m_pd"].to_numpy(),
        side="right"
    ) - 1

    positions = np.clip(
        positions, 0, len(grade_values) - 1
    )

    results["calculated_reporting_grade"] = (
        grade_values[positions]
    )

    results["low_credit_risk_flag"] = (
        results["calculated_reporting_grade"] <= 5
    ).astype(int)

    results["absolute_sicr_flag"] = (
        (results["origination_grade"] <= 5) &
        (results["calculated_reporting_grade"] > 5)
    ).astype(int)

    ratio_column = f"approach{selected_approach}_ratio"

    selected_ratio = results[ratio_column]

    if selected_approach == 1:
        relative_eligible = (
            results["origination_grade"] > 5
        )
    else:
        relative_eligible = (
            results["calculated_reporting_grade"] > 5
        )

    results["selected_approach_ratio"] = selected_ratio

    results["relative_sicr_flag"] = (
        relative_eligible &
        (selected_ratio > relative_threshold)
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

    if reference is not None:
        reference = reference.copy()

        if "existing_stage" in reference.columns:
            reference["account_id"] = pd.to_numeric(
                reference["account_id"],
                errors="coerce"
            ).astype("Int64")

            results = results.merge(
                reference[["account_id", "existing_stage"]],
                on="account_id",
                how="left",
                validate="one_to_one"
            )

            results["stage_match"] = (
                results["calculated_stage"].astype(str).str.strip().str.lower()
                ==
                results["existing_stage"].astype(str).str.strip().str.lower()
            )

    return results
