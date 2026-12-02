import pandas as pd

workbook = r"C:\Users\asmit\Desktop\IFRS 9 Practice\2.2.1 SICR_dummy example_class.xlsx"

input_path = "data/processed/sicr_input_data.csv"

origin = pd.read_excel(
    workbook,
    sheet_name="2",
    header=4,
    usecols="A,E"
)

origin.columns = ["account_id", "origination_grade"]

origin = origin.dropna(subset=["account_id"])
origin["account_id"] = origin["account_id"].astype(int)

inputs = pd.read_csv(input_path)

inputs = inputs.merge(
    origin,
    on="account_id",
    how="left"
)

inputs.to_csv(input_path, index=False)

print("Origination grade added successfully")
print("Total rows:", len(inputs))
print("Missing origination grades:", inputs["origination_grade"].isna().sum())
print(inputs[["account_id", "origination_grade", "grade"]].head(10))