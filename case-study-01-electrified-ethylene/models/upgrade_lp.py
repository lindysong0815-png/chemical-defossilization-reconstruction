
from pathlib import Path

p = Path("models/ecg_lp.py")
code = p.read_text(encoding="utf-8")

# 1. Correct annualized cost, paper Eq. 3
code = code.replace(
    "crf(DISCOUNT_RATE, PLANT_LIFE)\n    + PLANT_FOM",
    "crf(DISCOUNT_RATE, PLANT_LIFE)\n    * (1 + PLANT_FOM)"
)

code = code.replace(
    "crf(DISCOUNT_RATE, TANK_LIFE)\n    + TANK_FOM",
    "crf(DISCOUNT_RATE, TANK_LIFE)\n    * (1 + TANK_FOM)"
)

# 2. Correct ramping constraint, paper Eq. 11
code = code.replace(
    "ramp = 1 / rt",
    "ramp = FEED_REF / rt"
)

code = code.replace(
    "A[3*N+t, C] = -ramp",
    "b[3*N+t] = ramp"
)

code = code.replace(
    "A[4*N+t, C] = -ramp",
    "b[4*N+t] = ramp"
)

# 3. Prevent overwriting V1.0 results
code = code.replace(
    'f"{name}_hourly.csv"',
    'f"V11_{name}_hourly.csv"'
)

code = code.replace(
    "results/ecg_lp_summary.csv",
    "results/ecg_lp_v11_summary.csv"
)

# 4. Update version
code = code.replace("Model V1.0", "Model V1.1")

Path("models/ecg_lp_v11.py").write_text(
    code, encoding="utf-8"
)

print("EC-G LP V1.1 created successfully.")
