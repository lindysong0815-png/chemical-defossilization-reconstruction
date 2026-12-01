
from pathlib import Path
import pandas as pd
import numpy as np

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

solve = namespace["solve_ecg"]

base = pd.read_csv(
    "data/processed/Model_Input_8760.csv"
)["Price_EUR_MWh"].to_numpy()

results = []

# One-factor-at-a-time sensitivity analysis
tests = [
    ("Baseline", 25.4, 0.08, 25),

    ("Price_SD20", 20.0, 0.08, 25),
    ("Price_SD22", 22.0, 0.08, 25),
    ("Price_SD24", 24.0, 0.08, 25),

    ("Discount6", 25.4, 0.06, 25),
    ("Discount10", 25.4, 0.10, 25),

    ("Lifetime20", 25.4, 0.08, 20),
    ("Lifetime30", 25.4, 0.08, 30)
]

for name, sd, rate, life in tests:

    print("Solving:", name, flush=True)

    price = (
        61.8 + (base - base.mean())
        * sd / base.std(ddof=1)
    )

    crf = namespace["crf"]

    namespace["plant_factor"] = (
        crf(rate, life) * 1.02
    )

    namespace["tank_factor"] = (
        crf(rate, 15) * 1.02
    )

    summary, profile = solve(
        price, 0.4, 8
    )

    capacity = summary["Capacity_t_h"]
    storage = summary["Storage_t"]

    results.append({
        "Case": name,
        "Price_SD": sd,
        "Discount_rate": rate,
        "Plant_life": life,
        "Capacity_t_h": capacity,
        "Storage_t": storage,
        "Capacity_error_pct":
            100*(capacity/424.8-1),
        "Storage_error_pct":
            100*(storage/554.2-1)
    })

    print(
        f"Capacity: {capacity:.2f} t/h | "
        f"Storage: {storage:.2f} t"
    )

df = pd.DataFrame(results)

df.to_csv(
    "results/model_diagnostics.csv",
    index=False
)

print("\n=== MODEL DIAGNOSTICS ===")
print(df.round(3).to_string(index=False))
