
from pathlib import Path
import pandas as pd

# Generate future electricity price profile
p = Path("data/processed/Model_Input_8760.csv")

df = pd.read_csv(
    p, index_col=0, parse_dates=True
)

base = df["Price_EUR_MWh"]

MU_FUTURE = 61.8
SD_FUTURE = 25.4

df["Price_Future_EUR_MWh"] = (
    MU_FUTURE
    + (base - base.mean())
    * SD_FUTURE / base.std()
)

df.to_csv(
    "data/processed/Model_Input_Future.csv"
)

print("Future price statistics:")
print(df["Price_Future_EUR_MWh"].describe())

# Generate new LP model
code = Path("models/ecg_lp_v11.py").read_text(
    encoding="utf-8"
)

code = code.replace(
    "Model_Input_8760.csv",
    "Model_Input_Future.csv"
)

code = code.replace(
    'data["Price_EUR_MWh"].to_numpy()',
    'data["Price_Future_EUR_MWh"].to_numpy()'
)

code = code.replace(
    "V11_", "V12_Future_"
)

code = code.replace(
    "ecg_lp_v11_summary.csv",
    "ecg_lp_v12_future_summary.csv"
)

code = code.replace(
    "Model V1.1", "Model V1.2"
)

Path("models/ecg_lp_v12.py").write_text(
    code, encoding="utf-8"
)

print("\nFuture scenario model created.")
