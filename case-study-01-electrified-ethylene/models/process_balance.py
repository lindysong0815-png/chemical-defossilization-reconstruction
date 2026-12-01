
# Process Balance V1.1
# Reference: Tiggeloven et al. (2023)
# Table 1, Products section, Figure 7

HOURS = 8760
DEMAND = 115.0       # t ethylene/h
YIELD = 0.3025

SEC_CRACKER = 1.476
SEC_COMPRESSION = 0.383
SEC_SEPARATION = 0.083

SEC_TOTAL = (
    SEC_CRACKER
    + SEC_COMPRESSION
    + SEC_SEPARATION
)

STEAM_GENERATION = 0.542
STEAM_CONSUMPTION = 0.492

FEED_REF = DEMAND / YIELD
ANNUAL_DEMAND = DEMAND * HOURS

print("=== PROCESS BALANCE V1.1 ===")

print(f"Ethylene demand: {DEMAND:.3f} t/h")
print(f"Annual demand: {ANNUAL_DEMAND:,.0f} t/y")
print(f"Naphtha feed: {FEED_REF:.3f} t/h")

print("\nElectricity balance:")
print(f"Cracker: {FEED_REF*SEC_CRACKER:.3f} MW")
print(f"Compression: {FEED_REF*SEC_COMPRESSION:.3f} MW")
print(f"Separation: {FEED_REF*SEC_SEPARATION:.3f} MW")
print(f"Total: {FEED_REF*SEC_TOTAL:.3f} MW")

print("\nAnnual electricity:")
print(f"Cracker: {FEED_REF*SEC_CRACKER*HOURS/1e6:.4f} TWh")
print(f"Total: {FEED_REF*SEC_TOTAL*HOURS/1e6:.4f} TWh")

print("\nSteam balance:")
print(f"Generation: {FEED_REF*STEAM_GENERATION:.3f} MW")
print(f"Consumption: {FEED_REF*STEAM_CONSUMPTION:.3f} MW")

print("\nBenchmark validation:")
print("Published capacity: 380.2 t/h")
print(f"Calculated capacity: {FEED_REF:.3f} t/h")
print(f"Deviation: {(FEED_REF/380.2-1)*100:.4f}%")
