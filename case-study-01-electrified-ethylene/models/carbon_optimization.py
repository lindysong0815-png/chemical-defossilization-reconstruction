
# Carbon-driven operation optimization
# Fixed plant and storage capacities
# Extension of the reconstructed EC-G LP model

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

ROOT = Path(__file__).resolve().parents[1]

data = pd.read_csv(
    ROOT / "data/processed/Model_Input_8760.csv",
    index_col=0,
    parse_dates=True
)

N = len(data)

DEMAND = 115.0
YIELD = 0.3025
SEC = 1.942

FEED_REF = DEMAND / YIELD
RT = 8
RAMP = FEED_REF / RT

price = data["Price_EUR_MWh"].to_numpy()

output = ROOT / "results/carbon_optimization"
output.mkdir(parents=True, exist_ok=True)

designs = [
    ("D0_Constant", FEED_REF, 0.0, 0.0),
    ("D1_Published", 424.8, 554.2, 0.4),
    ("D2_Reconstructed", 432.8315, 821.4809, 0.4)
]

scenarios = [
    ("2019", "CI_2019_kg_kWh"),
    ("2030_Direct", "CI_2030_kg_kWh"),
    ("2030_Calibrated", "CI_2030_calibrated_kg_kWh")
]


def solve_carbon(ci, capacity, storage, oe):

    # Decision variables:
    # First N: hourly naphtha feed
    # Second N: hourly ethylene inventory

    nv = 2*N

    f = np.arange(N)
    inv = np.arange(N, nv)

    # Objective: annual electricity-related CO2
    # kg/kWh = tonne/MWh

    c = np.zeros(nv)
    c[f] = SEC * ci / 1e6

    # Ramping constraints
    A = lil_matrix((2*N, nv))
    b = np.full(2*N, RAMP)

    for t in range(N):

        prev = (t-1) % N

        A[t, f[t]] = 1
        A[t, f[prev]] = -1

        A[N+t, f[t]] = -1
        A[N+t, f[prev]] = 1

    # Cyclic material balance
    Aeq = lil_matrix((N, nv))
    beq = np.full(N, -DEMAND)

    for t in range(N):

        prev = (t-1) % N

        Aeq[t, inv[t]] = 1
        Aeq[t, inv[prev]] = -1
        Aeq[t, f[t]] = -YIELD

    bounds = (
        [(capacity*(1-oe), capacity)] * N
        + [(0, storage)] * N
    )

    result = linprog(
        c,
        A_ub=A.tocsr(),
        b_ub=b,
        A_eq=Aeq.tocsr(),
        b_eq=beq,
        bounds=bounds,
        method="highs"
    )

    if not result.success:
        raise RuntimeError(result.message)

    feed = result.x[f]
    inventory = result.x[inv]

    production = YIELD * feed
    power = SEC * feed

    # CO2 emissions in tonnes per hour
    emissions = power * ci

    electricity_cost = power * price

    # Validate production and inventory
    assert abs(production.sum()-DEMAND*N) < 0.01

    assert np.max(np.abs(
        inventory
        - np.roll(inventory, 1)
        - production
        + DEMAND
    )) < 1e-5

    assert np.max(np.abs(
        feed - np.roll(feed, 1)
    )) <= RAMP + 1e-5

    reference_emissions = (
        FEED_REF * SEC * ci.sum()
    )

    annual_emissions = emissions.sum()

    summary = {
        "Capacity_t_h": capacity,
        "Storage_t": storage,
        "OE_percent": oe*100,
        "Production_t_y": production.sum(),
        "Electricity_TWh": power.sum()/1e6,

        "CO2_t_y": annual_emissions,

        "CO2_kg_per_kg_ethylene":
            annual_emissions/production.sum(),

        "Reduction_vs_constant_pct":
            100*(1-annual_emissions/reference_emissions),

        "Electricity_cost_at_2019_prices_MEUR_y":
            electricity_cost.sum()/1e6
    }

    profile = pd.DataFrame({
        "Price_2019_EUR_MWh": price,
        "Carbon_intensity_kg_kWh": ci,
        "Naphtha_feed_t_h": feed,
        "Ethylene_production_t_h": production,
        "Inventory_t": inventory,
        "Electricity_MW": power,
        "CO2_t_h": emissions
    }, index=data.index)

    return summary, profile


results = []

for scenario, column in scenarios:

    ci = data[column].to_numpy()

    for name, capacity, storage, oe in designs:

        print(
            f"Solving {scenario} | {name}",
            flush=True
        )

        summary, profile = solve_carbon(
            ci, capacity, storage, oe
        )

        summary["Scenario"] = scenario
        summary["Design"] = name

        results.append(summary)

        profile.to_csv(
            output / f"{scenario}_{name}.csv"
        )

        print(
            f"CO2: {summary['CO2_t_y']:,.2f} t/y"
            f" | Reduction: "
            f"{summary['Reduction_vs_constant_pct']:.3f}%"
        )

df = pd.DataFrame(results)

df.to_csv(
    output / "summary.csv",
    index=False
)

columns = [
    "Scenario",
    "Design",
    "CO2_t_y",
    "CO2_kg_per_kg_ethylene",
    "Reduction_vs_constant_pct",
    "Electricity_cost_at_2019_prices_MEUR_y"
]

print("\n=== CARBON OPTIMIZATION RESULTS ===")
print(df[columns].round(4).to_string(index=False))
