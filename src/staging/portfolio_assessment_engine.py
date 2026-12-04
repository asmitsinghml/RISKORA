
import numpy as np
import pandas as pd

from src.staging.sicr_assessment_engine import calculate_sicr_staging


def calculate_approach_results(inputs, curves, selected_approach):
    inputs = inputs.copy()
    curves = curves.copy()

    inputs["account_id"] = pd.to_numeric(
        inputs["account_id"], errors="coerce"
    ).astype("Int64")

    curves["account_id"] = pd.to_numeric(
        curves["account_id"], errors="coerce"
    ).astype("Int64")

    if inputs["account_id"].duplicated().any():
        raise ValueError("Duplicate account IDs in portfolio inputs")

    if curves["account_id"].duplicated().any():
        raise ValueError("Duplicate account IDs in PD curves")

    if inputs["account_id"].isna().any():
        raise ValueError("Invalid account IDs in inputs")

    if curves["account_id"].isna().any():
        raise ValueError("Invalid account IDs in curves")

    origin_columns = [f"origin_q{i}" for i in range(1, 21)]
    reporting_columns = [f"reporting_q{i}" for i in range(1, 21)]

    required = ["account_id"] + origin_columns + reporting_columns

    missing = [c for c in required if c not in curves.columns]

    if missing:
        raise ValueError(f"Missing PD curve columns: {missing}")

    curves[origin_columns + reporting_columns] = (
        curves[origin_columns + reporting_columns]
        .apply(pd.to_numeric, errors="coerce")
    )

    if curves[origin_columns + reporting_columns].isna().any().any():
        raise ValueError("Missing or invalid PD curve values")

    if not curves[origin_columns + reporting_columns].apply(
        lambda column: column.between(0, 1).all()
    ).all():
        raise ValueError("PD values must be between 0 and 1")

    merged = inputs.merge(
        curves,
        on="account_id",
        how="left",
        validate="one_to_one",
        indicator=True
    )

    if (merged["_merge"] != "both").any():
        raise ValueError("PD curves missing for some accounts")

    merged = merged.drop(columns="_merge")

    approach_results = []

    for approach in [1, 2, 3]:
        result = merged[["account_id"]].copy()

        if approach == 1:
            origin_pd = merged[
                [f"origin_q{i}" for i in range(1, 5)]
            ].sum(axis=1)

            reporting_pd = 1 - (
                1 - merged[
                    [f"reporting_q{i}" for i in range(1, 5)]
                ]
            ).prod(axis=1)

        elif approach == 2:
            origin_pd = merged[
                [f"origin_q{i}" for i in range(2, 6)]
            ].sum(axis=1)

            reporting_pd = 1 - (
                1 - merged[
                    [f"reporting_q{i}" for i in range(1, 5)]
                ]
            ).prod(axis=1)

        else:
            if "res_q" not in merged.columns:
                raise ValueError("res_q required for Approach 3")

            res_q = pd.to_numeric(
                merged["res_q"], errors="coerce"
            )

            if res_q.isna().any() or not res_q.between(1, 19).all():
                raise ValueError("res_q must be between 1 and 19")

            origin_pd = pd.Series(
                np.nan, index=merged.index, dtype=float
            )
            reporting_pd = pd.Series(
                np.nan, index=merged.index, dtype=float
            )

            for quarter in res_q.unique():
                mask = res_q == quarter
                q = int(quarter)

                origin_cols = [
                    f"origin_q{i}" for i in range(2, q + 2)
                ]

                reporting_cols = [
                    f"reporting_q{i}" for i in range(1, q + 1)
                ]

                origin_pd.loc[mask] = merged.loc[
                    mask, origin_cols
                ].sum(axis=1)

                reporting_pd.loc[mask] = 1 - (
                    1 - merged.loc[mask, reporting_cols]
                ).prod(axis=1)

        result["relative_pd_ratio"] = (
            reporting_pd / origin_pd.replace(0, np.nan)
        )

        if approach == 1:
            result["reporting_12m_pd"] = reporting_pd

        approach_results.append(result)

    return approach_results


def assess_portfolio(
    inputs,
    curves,
    grades,
    selected_approach=3,
    relative_threshold=3.5
):
    approach_1, approach_2, approach_3 = calculate_approach_results(
        inputs,
        curves,
        selected_approach
    )

    return calculate_sicr_staging(
        inputs=inputs,
        approach_1=approach_1,
        approach_2=approach_2,
        approach_3=approach_3,
        grades=grades,
        selected_approach=selected_approach,
        relative_threshold=relative_threshold
    )
