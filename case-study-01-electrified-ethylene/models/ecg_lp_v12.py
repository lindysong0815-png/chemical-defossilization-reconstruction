
# EC-G Linear Programming Model V1.2
# Based on Tiggeloven et al. (2023)
# Non-interruptible operation
# Provisional economic and ramping assumptions

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

ROOT = Path(__file__).resolve().parents[1]

data = pd.read_csv(
    ROOT / "data/processed/Model_Input_Future.csv",
    index_col=0,
    parse_dates=True
)

price = data["Price_Future_EUR_MWh"].to_numpy()

N = len(price)
assert N == 8760
assert np.isfinite(price).all()

# -------------------------------
# 1. Process parameters
# -------------------------------

DEMAND = 115.0
YIELD = 0.3025
SEC = 1.942
FEED_REF = DEMAND / YIELD

# -------------------------------
# 2. Economic parameters
# -------------------------------

DISCOUNT_RATE = 0.08
PLANT_LIFE = 25
TANK_LIFE = 15

PLANT_CAPEX_FIXED = 405e6
PLANT_CAPEX_VARIABLE = 5126 * 1000 * YIELD
TANK_CAPEX = 19500

PLANT_FOM = 0.02
TANK_FOM = 0.02

def crf(r, n):
    return r * (1+r)**n / ((1+r)**n - 1)

plant_factor = (
    crf(DISCOUNT_RATE, PLANT_LIFE)
    * (1 + PLANT_FOM)
)

tank_factor = (
    crf(DISCOUNT_RATE, TANK_LIFE)
    * (1 + TANK_FOM)
)

# -------------------------------
# 3. Optimization function
# -------------------------------

def solve_ecg(price, oe, rt):

    # Variables:
    # x[0]       cracker capacity
    # x[1]       storage capacity
    # x[2:N+2]   hourly feed
    # x[N+2:]    hourly inventory

    nv = 2 + 2*N

    C = 0
    S = 1

    f = np.arange(2, N+2)
    inv = np.arange(N+2, nv)

    # Objective: annual cost
    # Scale EUR to million EUR

    c = np.zeros(nv)

    c[C] = PLANT_CAPEX_VARIABLE * plant_factor
    c[S] = TANK_CAPEX * tank_factor
    c[f] = SEC * price

    c /= 1e6

    # Inequality constraints

    A = lil_matrix((5*N, nv))
    b = np.zeros(5*N)

    gamma = 1 - oe

    # Provisional ramping formulation:
    # Full capacity divided by ramping time
    ramp = FEED_REF / rt

    for t in range(N):

        prev = (t-1) % N

        # Maximum load
        A[t, f[t]] = 1
        A[t, C] = -1

        # Minimum load
        A[N+t, f[t]] = -1
        A[N+t, C] = gamma

        # Maximum inventory
        A[2*N+t, inv[t]] = 1
        A[2*N+t, S] = -1

        # Ramp up
        A[3*N+t, f[t]] = 1
        A[3*N+t, f[prev]] = -1
        b[3*N+t] = ramp

        # Ramp down
        A[4*N+t, f[t]] = -1
        A[4*N+t, f[prev]] = 1
        b[4*N+t] = ramp

    # Material balance
    # Cyclic annual inventory

    Aeq = lil_matrix((N, nv))
    beq = np.full(N, -DEMAND)

    for t in range(N):

        prev = (t-1) % N

        Aeq[t, inv[t]] = 1
        Aeq[t, inv[prev]] = -1
        Aeq[t, f[t]] = -YIELD

    # Solve LP

    result = linprog(
        c,
        A_ub=A.tocsr(),
        b_ub=b,
        A_eq=Aeq.tocsr(),
        b_eq=beq,
        bounds=(0, None),
        method="highs"
    )

    if not result.success:
        raise RuntimeError(result.message)

    capacity = result.x[C]
    storage = result.x[S]
    feed = result.x[f]
    inventory = result.x[inv]

    production = YIELD * feed
    power = SEC * feed

    electricity_cost = np.sum(power * price)

    plant_capex = (
        PLANT_CAPEX_FIXED
        + PLANT_CAPEX_VARIABLE * capacity
    )

    tank_capex = TANK_CAPEX * storage

    annual_cost = (
        plant_capex * plant_factor
        + tank_capex * tank_factor
        + electricity_cost
    )

    # Validation

    assert abs(
        production.sum() - DEMAND*N
    ) < 0.01

    assert np.max(feed) <= capacity + 1e-5
    assert np.min(feed) >= gamma*capacity - 1e-5
    assert np.max(inventory) <= storage + 1e-5

    balance_error = (
        inventory
        - np.roll(inventory, 1)
        - production
        + DEMAND
    )

    assert np.max(np.abs(balance_error)) < 1e-5

    profile = pd.DataFrame({
        "Price_EUR_MWh": price,
        "Naphtha_feed_t_h": feed,
        "Ethylene_production_t_h": production,
        "Ethylene_inventory_t": inventory,
        "Electricity_MW": power
    }, index=data.index)

    summary = {
        "OE_percent": oe*100,
        "RT_h": rt,
        "Capacity_t_h": capacity,
        "Storage_t": storage,
        "Utilization_percent": 100*feed.mean()/capacity,
        "Production_t_y": production.sum(),
        "Electricity_TWh": power.sum()/1e6,
        "Electricity_cost_MEUR_y": electricity_cost/1e6,
        "Annual_cost_MEUR_y": annual_cost/1e6,
        "Cost_EUR_t": annual_cost/production.sum()
    }

    return summary, profile


# -------------------------------
# 4. Solve reference and flexible
# -------------------------------

results = []

cases = [
    ("Reference", 0.0, 8),
    ("Flexible_OE40_RT8", 0.4, 8)
]

for name, oe, rt in cases:

    print("\nSolving:", name, flush=True)

    summary, profile = solve_ecg(price, oe, rt)

    summary["Case"] = name
    results.append(summary)

    profile.to_csv(
        ROOT / "results" / f"V12_Future_{name}_hourly.csv"
    )

    for key, value in summary.items():
        print(key, ":", value)

summary_df = pd.DataFrame(results)

summary_df.to_csv(
    ROOT / "results/ecg_lp_v12_future_summary.csv",
    index=False
)

reference = results[0]["Annual_cost_MEUR_y"]
flexible = results[1]["Annual_cost_MEUR_y"]

print("\nAnnual cost saving (%):")
print(100*(reference-flexible)/reference)

print("\nOptimization completed.")
