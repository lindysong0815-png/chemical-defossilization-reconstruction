# Independent Computational Research Case Studies for Chemical Industry Defossilization

Two independent, partial numerical reconstructions of published process systems engineering studies. The aim is not just to reproduce results, but to understand what matched, what did not, how discrepancies were investigated, and what these findings teach us.

## 1. Flexible electrified chemical production

[Case Study I](case-study-01-electrified-ethylene/README.md) examines plant sizing, hourly operation and electricity-related emissions.

- **Matched:** 24 benchmark cases solved; cracker capacity MAPE 2.98%.
- **Gap:** storage capacity MAPE 50.26% across nonzero-storage cases.
- **Diagnosis:** electricity price variability and financial assumptions were tested; the storage discrepancy remains unresolved.
- **Extension:** cost-optimal scheduling reduced electricity expenditure by 4.88%; carbon-optimal scheduling reduced electricity-related emissions by 15.50%, relative to constant operation in the selected scenario.

## 2. Industrial cluster defossilization

[Case Study II](case-study-02-cluster-defossilization/README.md) examines engineering data, economic risk and investment optimization.

- **Matched:** 12 technologies, 30 resources, and 588 reported successful NLP solutions.
- **Gap:** bottom-up economics were only partially reconstructed; CO2 route ROI and independent re-costing remain unresolved.
- **Diagnosis:** an engineering-motivated olefins row-mapping hypothesis reduced the mean ROI error from 25.166 to 0.302 percentage points. The full transcribed correlation matrices were not positive semidefinite.
- **Verification:** 559 of 588 NLP cases passed strict SOCP cross-validation; 29 require solver-status review.

## 3. Research lessons

1. Accurate annual production and plant sizing do not guarantee accurate dynamic inventory sizing.
2. A solver success flag does not establish physical or economic validity.
3. Source-data checks, sensitivity tests and independent mathematical formulations provide complementary evidence.
4. Dynamic process outputs could inform future investment models, but the two models have not been coupled.

## Reproducibility and scope

Python scripts and selected aggregate outputs are provided. External input datasets, original papers and supplementary workbooks are excluded. Obtain the input data separately under their applicable terms. The repository is a research snapshot, not an end-to-end self-contained reproduction package. Scripts preserve the original experimental implementations; some assumptions remain provisional. No proprietary industrial thesis data or research proposal is included.

## References

- Tiggeloven et al. (2023), *Optimization of Electric Ethylene Production: Exploring the Role of Cracker Flexibility, Batteries, and Renewable Energy Integration*.
- Moradvandi and Ramírez (2026), *Portfolio optimization for industrial cluster defossilization in the Port of Rotterdam*. https://doi.org/10.1038/s41598-026-34990-z

## Rights and reuse

Third-party material remains subject to its original terms. No blanket open-source or data license is granted in this snapshot. Contact the repository owner regarding reuse of original scripts.
