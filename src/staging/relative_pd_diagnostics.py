
import pandas as pd

INPUT_PATH = "data/processed/sicr_decision_results.csv"

df = pd.read_csv(INPUT_PATH)

approaches = {
    1: ("approach1_ratio", df["origination_grade"] > 5),
    2: ("approach2_ratio", df["calculated_reporting_grade"] > 5),
    3: ("approach3_ratio", df["calculated_reporting_grade"] > 5)
}

print("\nRELATIVE PD RATIO DIAGNOSTICS")
print("=" * 60)

for number, (column, eligible) in approaches.items():

    data = df.loc[eligible, column].dropna()

    print(f"\nAPPROACH {number}")
    print("Eligible accounts:", len(data))

    if data.empty:
        print("No eligible accounts")
        continue

    print("Minimum:", data.min())
    print("Maximum:", data.max())
    print("Mean:", data.mean())
    print("Median:", data.median())

    print("\nRatio Threshold Analysis")

    for threshold in [1.5, 2.0, 2.25, 2.5, 3.0, 3.5, 4.0]:
        count = (data > threshold).sum()
        print(
            f"Above {threshold}: {count} "
            f"({count / len(data) * 100:.2f}%)"
        )

    print("\nTop 10 Relative PD Ratios")

    top = df.loc[eligible, ["account_id", column]].nlargest(
        10, column
    )

    print(top.to_string(index=False))

print("\nDiagnostics completed.")
