
from pathlib import Path

import pandas as pd
import streamlit as st

from src.staging.portfolio_assessment_engine import assess_portfolio


PROJECT_ROOT = Path(__file__).parent

DEFAULT_RESULTS = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "sicr_decision_results.csv"
)

TEMPLATE_DIR = PROJECT_ROOT / "templates"

INPUT_COLUMNS = [
    "account_id",
    "origination_grade",
    "res_q",
    "dpd_30_flag",
    "dpd_90_flag"
]

CURVE_COLUMNS = (
    ["account_id"]
    + [f"origin_q{i}" for i in range(1, 21)]
    + [f"reporting_q{i}" for i in range(1, 21)]
)

GRADE_COLUMNS = ["grade", "lower_limit"]


st.set_page_config(
    page_title="RISKORA | SICR & Staging",
    page_icon="🏦",
    layout="wide"
)


def read_csv(upload, label):
    if upload is None:
        st.error(f"Please upload {label}.")
        st.stop()

    try:
        return pd.read_csv(upload)
    except Exception as exc:
        st.error(f"Could not read {label}: {exc}")
        st.stop()


def validate_grade_mapping(grades):
    missing = set(GRADE_COLUMNS) - set(grades.columns)

    if missing:
        raise ValueError(
            f"Grade mapping missing columns: {sorted(missing)}"
        )

    return grades


def show_results(result, title):
    if result.empty:
        st.warning("No assessment results available.")
        return

    st.success(
        f"{len(result):,} account(s) processed successfully."
    )

    counts = (
        result["calculated_stage"]
        .value_counts()
        .reindex(
            ["Stage 1", "Stage 2", "Stage 3"],
            fill_value=0
        )
    )

    total = len(result)

    a, b, c, d = st.columns(4)

    a.metric("Total Accounts", f"{total:,}")

    for col, stage in zip(
        [b, c, d],
        ["Stage 1", "Stage 2", "Stage 3"]
    ):
        count = int(counts[stage])

        col.metric(
            stage,
            f"{count:,}",
            f"{count / total:.1%}"
        )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.markdown("### Stage Distribution")
        st.bar_chart(
            pd.DataFrame({"Accounts": counts})
        )

    with right:
        st.markdown("### SICR Flags")

        flag_counts = pd.DataFrame({
            "Flag": [
                "Absolute SICR",
                "Relative SICR",
                "Combined SICR"
            ],
            "Accounts": [
                int(result["absolute_sicr_flag"].sum()),
                int(result["relative_sicr_flag"].sum()),
                int(result["sicr_flag"].sum())
            ]
        }).set_index("Flag")

        st.bar_chart(flag_counts)

    st.divider()

    st.markdown("### Assessment Results")

    st.dataframe(
        result,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label=f"Download {title} Results",
        data=result.to_csv(index=False).encode("utf-8"),
        file_name=(
            f"riskora_{title.lower().replace(' ', '_')}_results.csv"
        ),
        mime="text/csv",
        key=f"download_{title}"
    )


def run_engine(inputs, curves, grades, approach, threshold):
    try:
        result = assess_portfolio(
            inputs=inputs,
            curves=curves,
            grades=grades,
            selected_approach=approach,
            relative_threshold=threshold
        )

        result["selected_approach"] = approach
        result["relative_threshold"] = threshold

        return result

    except Exception as exc:
        st.error(
            f"Staging calculation could not be completed: {exc}"
        )
        st.stop()


st.title("🏦 RISKORA")
st.subheader("IFRS 9 | SICR & Staging Assessment")

st.caption(
    "Credit Risk Assessment Platform | "
    "Portfolio-level and Individual Loan SICR Assessment"
)


with st.sidebar:
    st.header("Methodology Settings")

    approach = st.selectbox(
        "Relative PD Approach",
        options=[1, 2, 3],
        index=2
    )

    threshold = st.number_input(
        "Relative PD Threshold",
        min_value=0.01,
        value=3.5,
        step=0.25,
        help=(
            "Relative SICR is flagged when the selected "
            "PD ratio exceeds this threshold."
        )
    )

    st.caption(
        "Default configuration: Approach 3 and threshold 3.5."
    )

    st.divider()

    st.markdown("**Calculation Engine**")
    st.success("Original RISKORA SICR methodology")


tab_existing, tab_portfolio, tab_individual, tab_guide = st.tabs([
    "Existing Portfolio",
    "New Portfolio Assessment",
    "Individual Loan Assessment",
    "Input Guide"
])


with tab_existing:
    st.markdown("## Existing Portfolio")

    st.write(
        "View the previously calculated demonstration portfolio."
    )

    if DEFAULT_RESULTS.exists():
        try:
            existing_results = pd.read_csv(DEFAULT_RESULTS)

            if "calculated_stage" in existing_results.columns:
                st.info(
                    "These are saved results. This tab does not "
                    "recalculate or modify the original portfolio."
                )

                show_results(
                    existing_results,
                    "Existing Portfolio"
                )

            else:
                st.error(
                    "Existing results file does not contain "
                    "calculated_stage."
                )

        except Exception as exc:
            st.error(
                f"Could not load existing results: {exc}"
            )

    else:
        st.warning(
            "No existing demonstration results file found."
        )


with tab_portfolio:
    st.markdown("## New Portfolio Assessment")

    st.write(
        "Upload account-level data, quarterly PD curves "
        "and the approved grade mapping."
    )

    p1, p2, p3 = st.columns(3)

    with p1:
        input_file = st.file_uploader(
            "1. Portfolio Input CSV",
            type=["csv"],
            key="portfolio_inputs"
        )

    with p2:
        curve_file = st.file_uploader(
            "2. PD Curves CSV",
            type=["csv"],
            key="portfolio_curves"
        )

    with p3:
        grade_file = st.file_uploader(
            "3. Grade Mapping CSV",
            type=["csv"],
            key="portfolio_grades"
        )

    st.caption(
        "Input: account_id, origination_grade, res_q, "
        "dpd_30_flag, dpd_90_flag."
    )

    st.caption(
        "PD curves: account_id, origin_q1 to origin_q20 "
        "and reporting_q1 to reporting_q20."
    )

    if st.button(
        "Calculate Portfolio Staging",
        type="primary",
        key="run_portfolio"
    ):
        inputs = read_csv(
            input_file,
            "portfolio input CSV"
        )

        curves = read_csv(
            curve_file,
            "portfolio PD curves CSV"
        )

        grades = validate_grade_mapping(
            read_csv(grade_file, "grade mapping CSV")
        )

        with st.spinner(
            "Calculating SICR and staging..."
        ):
            result = run_engine(
                inputs,
                curves,
                grades,
                approach,
                threshold
            )

        st.session_state["portfolio_result"] = result

        st.success(
            "New portfolio assessment completed."
        )

    if "portfolio_result" in st.session_state:
        show_results(
            st.session_state["portfolio_result"],
            "New Portfolio"
        )


with tab_individual:
    st.markdown("## Individual Loan Assessment")

    st.write(
        "Assess one customer account using its origination "
        "grade, residual maturity, DPD flags and quarterly PD curves."
    )

    with st.form("individual_account_form"):

        c1, c2, c3 = st.columns(3)

        account_id = c1.number_input(
            "Account ID",
            min_value=1,
            step=1
        )

        origination_grade = c2.number_input(
            "Origination Grade",
            min_value=1,
            step=1
        )

        residual_quarters = c3.number_input(
            "Residual Maturity (Quarters)",
            min_value=1,
            max_value=19,
            value=8,
            step=1
        )

        c4, c5 = st.columns(2)

        dpd30 = c4.selectbox(
            "30+ DPD Flag",
            [0, 1],
            format_func=lambda x: "No" if x == 0 else "Yes"
        )

        dpd90 = c5.selectbox(
            "90+ DPD Flag",
            [0, 1],
            format_func=lambda x: "No" if x == 0 else "Yes"
        )

        individual_curve_file = st.file_uploader(
            "Upload One-row PD Curves CSV",
            type=["csv"],
            key="individual_curves"
        )

        individual_grade_file = st.file_uploader(
            "Upload Grade Mapping CSV",
            type=["csv"],
            key="individual_grades"
        )

        submitted = st.form_submit_button(
            "Assess Individual Loan",
            type="primary"
        )

    if submitted:
        curves = read_csv(
            individual_curve_file,
            "one-row PD curve CSV"
        )

        grades = validate_grade_mapping(
            read_csv(
                individual_grade_file,
                "grade mapping CSV"
            )
        )

        one_input = pd.DataFrame([{
            "account_id": account_id,
            "origination_grade": origination_grade,
            "res_q": residual_quarters,
            "dpd_30_flag": dpd30,
            "dpd_90_flag": dpd90
        }])

        with st.spinner(
            "Assessing individual loan..."
        ):
            result = run_engine(
                one_input,
                curves,
                grades,
                approach,
                threshold
            )

        st.session_state["individual_result"] = result

        st.success("Individual assessment completed.")

    if "individual_result" in st.session_state:
        result = st.session_state["individual_result"]
        row = result.iloc[0]

        st.divider()

        st.markdown("### Individual Risk Assessment")

        k1, k2, k3 = st.columns(3)

        k1.metric(
            "Calculated Stage",
            row["calculated_stage"]
        )

        k2.metric(
            "Reporting Grade",
            int(row["calculated_reporting_grade"])
        )

        ratio = row["selected_approach_ratio"]

        k3.metric(
            "Selected PD Ratio",
            f"{ratio:.4f}" if pd.notna(ratio) else "Not available"
        )

        st.markdown("### SICR Assessment")

        x, y, z = st.columns(3)

        x.metric(
            "Absolute SICR",
            "Yes" if row["absolute_sicr_flag"] else "No"
        )

        y.metric(
            "Relative SICR",
            "Yes" if row["relative_sicr_flag"] else "No"
        )

        z.metric(
            "Combined SICR",
            "Yes" if row["sicr_flag"] else "No"
        )

        st.markdown("### Detailed Result")

        st.dataframe(
            result,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Individual Assessment",
            result.to_csv(index=False).encode("utf-8"),
            file_name="riskora_individual_sicr_assessment.csv",
            mime="text/csv"
        )


with tab_guide:
    st.markdown("## Input Guide")

    st.write(
        "Download the templates and prepare your input files "
        "before running a new assessment."
    )

    t1, t2, t3 = st.columns(3)

    template_files = [
        (
            t1,
            "Portfolio Input Template",
            "portfolio_input_template.csv"
        ),
        (
            t2,
            "PD Curves Template",
            "pd_curves_template.csv"
        ),
        (
            t3,
            "Grade Mapping Template",
            "grade_mapping_template.csv"
        )
    ]

    for column, label, filename in template_files:
        path = TEMPLATE_DIR / filename

        if path.exists():
            column.download_button(
                label,
                path.read_bytes(),
                filename,
                "text/csv"
            )
        else:
            column.warning(
                f"{filename} not found."
            )

    st.divider()

    st.markdown("### Portfolio Input CSV")

    st.code(
        "account_id,origination_grade,res_q,dpd_30_flag,dpd_90_flag\n"
        "1001,4,8,0,0\n"
        "1002,7,12,1,0",
        language="csv"
    )

    st.markdown("### PD Curves CSV")

    st.write(
        "One row per account. Required columns: account_id, "
        "origin_q1 to origin_q20 and reporting_q1 to reporting_q20."
    )

    st.markdown("### Grade Mapping CSV")

    st.code(
        "grade,lower_limit\n"
        "1,0.0000\n"
        "2,0.0020\n"
        "3,0.0040\n"
        "4,0.0070\n"
        "5,0.0100\n"
        "6,0.0150",
        language="csv"
    )

    st.warning(
        "The grade mapping values above are illustrative only. "
        "Use the approved grade-to-PD boundaries for your portfolio."
    )

    st.divider()

    st.markdown("### Calculation Sequence")

    st.write("""
    1. Validate account inputs, PD curves and grade mapping.
    2. Calculate Approach 1, Approach 2 and Approach 3 PD ratios.
    3. Calculate reporting 12-month PD.
    4. Map reporting PD to reporting grade.
    5. Apply low-credit-risk, absolute SICR and relative SICR rules.
    6. Allocate Stage 1, Stage 2 or Stage 3.
    """)

    st.warning(
        "This application implements the project's configured "
        "SICR prototype methodology. Validate qualitative triggers, "
        "POCI, cure rules, assessment level and other institution-specific "
        "IFRS 9 policies before production use."
    )
