# Case Study I — Flexible Electrified Chemical Production

## 1. Aim
Reconstruct the grid-connected electrified cracker benchmark of Tiggeloven et al. (2023), then compare cost- and carbon-oriented operation.

## 2. Findings and limitations
Capacity MAPE was 2.98%; nonzero storage MAPE was 50.26%. The future price series is an affine transformation of a historical profile, not the original future series. Carbon intensity is a constructed scenario. The battery and dedicated renewable systems are outside the reconstruction scope. Sensitivity tests do not establish a unique cause of the storage gap. Emissions cover electricity use, not full lifecycle emissions.

## 3. Input requirements
Run from this case-study directory with Python 3.11 and `python -m pip install -r requirements.txt`.

Obtain the original historical electricity and generation series separately; redistribution rights and exact source retrieval instructions have not yet been confirmed. Prepare `data/processed/Model_Input_8760.csv` with 8760 aligned hourly rows, timestamp index `utc_timestamp`, and columns `Price_EUR_MWh`, `CI_2019_kg_kWh`, `CI_2030_kg_kWh`, `CI_2030_calibrated_kg_kWh`. The independent carbon scenario scripts additionally use `NL_generation_2019_hourly.csv` with columns Fossil gas, Fossil hard coal, Nuclear, Solar, Wind offshore, Wind onshore. The original upstream data acquisition pipeline is not included.

## 4. Main execution sequence
Once the prepared input is available:

```sh
python models/future_price.py
python models/ecg_lp_v12.py
python models/batch_optimization.py
python models/model_diagnostics.py
python models/carbon_optimization.py
python models/compare_objectives.py
```

`future_price.py` regenerates `ecg_lp_v12.py` from the archived v1.1 script; review changes before running. Earlier versions and diagnostic scripts are retained for transparency. Selected aggregate outputs are included under `results/`. This package has not been rerun from a fresh environment.
