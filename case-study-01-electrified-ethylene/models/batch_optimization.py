
from pathlib import Path
import pandas as pd
import numpy as np

# Load the validated LP functions without
# automatically executing the previous cases.

code = Path("models/ecg_lp_v12.py").read_text(
    encoding="utf-8"
)

marker = "# 4. Solve reference and flexible"
assert marker in code

namespace = {
    "__file__": str(
        Path("models/ecg_lp_v12.py").resolve()
    )
}

exec(code.split(marker)[0], namespace)

solve_ecg = namespace["solve_ecg"]
price = namespace["price"]

# Published benchmarks, SI Table S2

OE = [100, 80, 60, 40, 20, 0]
RT = [1, 2, 4, 8]

paper_capacity = np.array([
    [571.3, 552.5, 499.3, 451.9],
    [509.7, 501.3, 481.2, 448.2],
    [466.0, 463.6, 459.5, 440.6],
    [430.3, 430.3, 429.6, 424.8],
    [402.8, 402.8, 402.8, 402.4],
    [380.2, 380.2, 380.2, 380.2]
])

paper_storage = np.array([
    [1904.5, 1854.4, 1612.7, 1133.9],
    [1365.3, 1311.3, 1272.3, 1028.2],
    [935.7, 903.3, 903.5, 839.4],
    [566.3, 566.3, 559.4, 554.2],
    [265.8, 265.8, 265.8, 261.9],
    [0.0, 0.0, 0.0, 0.0]
])

results = []

output = Path("results/OE_RT_matrix")
output.mkdir(parents=True, exist_ok=True)

for i, oe in enumerate(OE):
    for j, rt in enumerate(RT):

        print(
            f"Solving OE={oe}%, RT={rt} h",
            flush=True
        )

        summary, profile = solve_ecg(
            price, oe/100, rt
        )

        cap = summary["Capacity_t_h"]
        tank = max(0, summary["Storage_t"])

        ref_cap = paper_capacity[i, j]
        ref_tank = paper_storage[i, j]

        summary.update({
            "Paper_capacity_t_h": ref_cap,
            "Paper_storage_t": ref_tank,
            "Capacity_error_percent":
                100*(cap/ref_cap-1),
            "Storage_error_percent":
                100*(tank/ref_tank-1)
                if ref_tank > 0 else np.nan
        })

        results.append(summary)

        profile.to_csv(
            output / f"OE{oe}_RT{rt}.csv"
        )

        pd.DataFrame(results).to_csv(
            output / "summary.csv",
            index=False
        )

        print(
            f"Capacity: {cap:.2f} t/h | "
            f"Storage: {tank:.2f} t"
        )

df = pd.DataFrame(results)

reference = df.loc[
    df["OE_percent"] == 0,
    "Annual_cost_MEUR_y"
].iloc[0]

df["Cost_saving_percent"] = (
    100 * (
        reference - df["Annual_cost_MEUR_y"]
    ) / reference
)

df.to_csv(output / "summary.csv", index=False)

columns = [
    "OE_percent",
    "RT_h",
    "Capacity_t_h",
    "Paper_capacity_t_h",
    "Capacity_error_percent",
    "Storage_t",
    "Paper_storage_t",
    "Storage_error_percent",
    "Cost_saving_percent"
]

print("\n=== BENCHMARK COMPARISON ===")
print(df[columns].round(3).to_string(index=False))

print("\nMean absolute capacity error (%):")
print(df["Capacity_error_percent"].abs().mean())

print("\nMean absolute storage error (%):")
print(df["Storage_error_percent"].abs().mean())

print("\nBatch optimization completed.")
