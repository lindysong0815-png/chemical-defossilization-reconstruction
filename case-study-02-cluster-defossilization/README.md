# Case Study II — Industrial Cluster Defossilization

## 1. Aim
Reconstruct the engineering and economic inputs and five principal portfolio scenarios in Moradvandi and Ramírez (2026), and independently test a convex reformulation.

## 2. Findings and limitations
All 588 NLP cases reported successful solution status, and 559 passed strict SOCP checks. Selected endpoints agree closely with published values. The remaining 29 cases require numerical-status review. The olefins remapping is an engineering hypothesis, not an author-confirmed correction. The full transcribed covariance matrices are indefinite; scenario-specific submatrices pass PSD tests. PSD clipping is a separate sensitivity assumption. CO2 prices, independent subsidy/re-costing calculations, supplementary pyrolysis and continuous epsilon-constraint frontiers remain unresolved. The optimization uses published economic statistics rather than a fully reconstructed economic database.

## 3. Source data
Original article and supplementary materials: https://doi.org/10.1038/s41598-026-34990-z . Obtain Supplementary A from the publisher and place the workbook at `data/raw/Supplementary_A.xlsx`. The original audit recorded SHA-256 `a08d28ab2339796b02a001db9a43fb5c6aebc5372a9e2f421b0dbdaea52cb574`. The workbook is not distributed here.

## 4. Execution
Run from this case-study directory using Python 3.11. Install with `python -m pip install -r requirements.txt`. Then run in order:

```sh
python models/01_audit_workbook.py
python models/02_extract_plant_database.py
python models/03_build_material_matrix.py
python models/04_reconstruct_market_prices.py
python models/05_calculate_plant_roi.py
python models/06_validate_statistics.py
python models/07_prepare_portfolio_inputs.py
python models/08_optimize_portfolios.py
python models/09_socp_cross_validation.py
python models/10_plot_pareto_frontiers.py
```

Selected aggregate diagnostics are in `results/`. Full outputs are generated locally. No new end-to-end execution of the packaged repository has been performed. Dependencies are portable but unpinned; solver versions may affect results.
