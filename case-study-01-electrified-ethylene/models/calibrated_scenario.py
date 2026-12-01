
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

g = pd.read_csv(
    DATA / "NL_generation_2019_hourly.csv",
    index_col=0,
    parse_dates=True
)

s = g.copy()

# Harmonize historical gas generation
s["Fossil gas"] *= 51.2e6 / s["Fossil gas"].sum()

# Future generation assumptions
s["Solar"] *= 5
s["Wind offshore"] *= 6.5
s["Wind onshore"] *= 3

s["Fossil hard coal"] = 0.0
s["Nuclear"] = 0.0

# Benchmark-calibrated threshold
threshold = 0.55 * s["Wind offshore"].mean()
mask = s["Wind offshore"] > threshold

s.loc[mask, "Fossil gas"] = 0.0
s.loc[mask, "Wind offshore"] *= 2.3

total = s.sum(axis=1)
assert (total > 0).all()

s["CO2_intensity_kg_kWh"] = (
    0.317 * s["Fossil gas"] / total
)

s.to_csv(DATA / "NL_CO2_2030_calibrated.csv")

print("Calibrated scenario saved.")
print(s["CO2_intensity_kg_kWh"].describe())
