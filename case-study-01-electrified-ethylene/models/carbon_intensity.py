
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

# Load historical generation data
g2019 = pd.read_csv(
    DATA / "NL_generation_2019_hourly.csv",
    index_col=0,
    parse_dates=True
)

# Construct the 2030 scenario
g2030 = g2019.copy()

g2030["Solar"] *= 5.0
g2030["Wind offshore"] *= 6.5
g2030["Wind onshore"] *= 3.0

g2030["Fossil hard coal"] = 0.0
g2030["Nuclear"] = 0.0

# Offshore wind threshold
threshold = 0.33 * g2030["Wind offshore"].mean()
mask = g2030["Wind offshore"] > threshold

g2030.loc[mask, "Fossil gas"] = 0.0
g2030.loc[mask, "Wind offshore"] *= 2.3

# Direct generation CO2 emission factors
ef = pd.Series({
    "Fossil gas": 0.317,
    "Fossil hard coal": 0.811,
    "Nuclear": 0.0,
    "Solar": 0.0,
    "Wind offshore": 0.0,
    "Wind onshore": 0.0
})

def carbon_intensity(g):
    total = g.sum(axis=1)
    assert (total > 0).all()
    return g.mul(ef, axis=1).sum(axis=1) / total

ci2019 = carbon_intensity(g2019)
ci2030 = carbon_intensity(g2030)

# Save scenario
g2030.to_csv(DATA / "NL_generation_2030_hourly.csv")

output = pd.DataFrame({
    "CI_2019_kg_kWh": ci2019,
    "CI_2030_kg_kWh": ci2030
})

output.to_csv(DATA / "NL_CO2_scenarios.csv")

print("\n2030 generation (TWh):")
print(g2030.sum() / 1e6)

print("\nCarbon intensity statistics:")
print(output.describe())

print("\nPublished benchmark:")
print("2019: 0.3716 kg CO2/kWh")
print("2030: 0.0909 kg CO2/kWh")
