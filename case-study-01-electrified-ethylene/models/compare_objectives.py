
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

data = pd.read_csv(
    ROOT / "data/processed/Model_Input_Future.csv",
    index_col=0,
    parse_dates=True
)

economic = pd.read_csv(
    ROOT / "results/V12_Future_Flexible_OE40_RT8_hourly.csv",
    index_col=0,
    parse_dates=True
)

environmental = pd.read_csv(
    ROOT / "results/carbon_optimization/2030_Calibrated_D2_Reconstructed.csv",
    index_col=0,
    parse_dates=True
)

assert data.index.equals(economic.index)
assert data.index.equals(environmental.index)

price = data["Price_Future_EUR_MWh"].to_numpy()
ci = data["CI_2030_calibrated_kg_kWh"].to_numpy()

reference_power = np.full(
    len(data), 115 / 0.3025 * 1.942
)

profiles = {
    "Constant": reference_power,
    "Cost-optimal": economic["Electricity_MW"].to_numpy(),
    "Carbon-optimal": environmental["Electricity_MW"].to_numpy()
}

results = []

for name, power in profiles.items():

    results.append({
        "Operating_strategy": name,
        "Electricity_TWh": power.sum()/1e6,
        "Electricity_cost_MEUR_y":
            np.sum(power*price)/1e6,
        "CO2_kt_y":
            np.sum(power*ci)/1000,
        "Weighted_price_EUR_MWh":
            np.sum(power*price)/power.sum(),
        "Weighted_CI_kg_kWh":
            np.sum(power*ci)/power.sum()
    })

df = pd.DataFrame(results)

df["Electricity_saving_pct"] = (
    100 * (
        1 - df["Electricity_cost_MEUR_y"]
        / df.loc[0, "Electricity_cost_MEUR_y"]
    )
)

df["CO2_reduction_pct"] = (
    100 * (
        1 - df["CO2_kt_y"]
        / df.loc[0, "CO2_kt_y"]
    )
)

df.to_csv(
    ROOT / "results/objective_comparison.csv",
    index=False
)

print("\n=== COST VS CARBON OPTIMIZATION ===")
print(df.round(4).to_string(index=False))
