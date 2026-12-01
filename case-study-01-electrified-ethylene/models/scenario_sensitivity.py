
import pandas as pd
import numpy as np

g = pd.read_csv(
    "data/processed/NL_generation_2019_hourly.csv",
    index_col=0,
    parse_dates=True
)

results = []

for gas_mode in ["Original", "Harmonized"]:
    for threshold in [0.33, 0.40, 0.45, 0.50, 0.55, 0.60]:

        s = g.copy()

        if gas_mode == "Harmonized":
            s["Fossil gas"] *= (
                51.2e6 / s["Fossil gas"].sum()
            )

        s["Solar"] *= 5
        s["Wind offshore"] *= 6.5
        s["Wind onshore"] *= 3

        s["Fossil hard coal"] = 0
        s["Nuclear"] = 0

        mask = (
            s["Wind offshore"]
            > threshold * s["Wind offshore"].mean()
        )

        s.loc[mask, "Fossil gas"] = 0
        s.loc[mask, "Wind offshore"] *= 2.3

        ci = 0.317 * s["Fossil gas"] / s.sum(axis=1)

        results.append({
            "Gas basis": gas_mode,
            "Threshold": threshold,
            "Gas_TWh": s["Fossil gas"].sum() / 1e6,
            "Offshore_TWh": s["Wind offshore"].sum() / 1e6,
            "Mean_CI": ci.mean(),
            "Zero_CI_hours": int((ci == 0).sum())
        })

df = pd.DataFrame(results)

df.to_csv(
    "results/scenario_sensitivity.csv",
    index=False
)

print(df.round(4).to_string(index=False))

print("\nPublished benchmark:")
print("Gas: 18.7 TWh")
print("Offshore: 50.2 TWh")
print("Mean CI: 0.0909 kg/kWh")
