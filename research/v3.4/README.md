# MORE 3.4 — Decision Quality and Robustness
Exploratory extension to the critical audit 3.3; not a new native Studio release. No GitHub changes. No independent human peer review. All synthetic inputs are archived in results/synthetic_inputs.npz. No observed intervention outcomes are claimed.

## Reproduction
Python 3.13.5, numpy 2.3.5, scipy 1.17.0, pandas 2.2.3. Obtain the original MORE_Healthcare_2017_2024.csv (96 region-year observations; not redistributed here). Check its SHA256 against results/validation.json before running. Run from the project directory:

```
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 python source/benchmark.py /path/to/MORE_Healthcare_2017_2024.csv
OPENBLAS_NUM_THREADS=1 python source/verify.py
```
In PowerShell set `$env:OPENBLAS_NUM_THREADS='1'` before the commands. Outputs are written to results/. Preserve archived outputs before rerunning. The original Moroccan data provenance and quality have not been independently verified in this audit; the exclusion of R10 is a sensitivity analysis only. No replacement or imputation. The Hillstrom randomized campaign dataset could not be downloaded (network/DNS); it was not analyzed.

## Outputs
simulation_summary.csv: group means; simulated_decisions.csv: one row per case-policy; paired_contrasts.csv: exploratory paired bootstrap intervals, 4000 resamples per regime, no multiplicity adjustment. health_retrospective.csv and health_summary.csv: historical surveillance decisions and measured decline captured, not causal intervention gains. synthetic_inputs.npz: costs, capacities, train/test coefficient matrices (3 resources, 8 actions, 28 interaction coefficients). verification.json: separate recomputation of 960 policies and metrics. validation.json: environment, input hash and MILP cross-checks. Methodology.tex is a standalone section, PROSPECTIVE_FR.md describes the next real-world study.

Four synthetic regimes, each with 40 independently generated instances; additive means pair effects have zero expectation but nonzero scenario noise. Shift regime reduces first four singleton coefficients by 5 and alternating interaction coefficients by 3 in held-out scenarios. Robust and all comparator policies use the same training information; test oracle has perfect foresight and is not deployable. Fixed-hindsight oracle uses all test scenarios to pick a single portfolio; also not deployable. No guarantees of transfer to new distributions. Tail gain is mean of worst 13 of 128 (approximately 10%). Aggregate scenario event rates use equally sized test sets. Bootstrap resamples independent generated instances rather than scenarios. The no-action comparator has zero gain by definition and no negative gain, not a superior policy by default.

For healthcare, the decision is to choose three regions for hypothetical monitoring, based on historical per-capita weighted activity decline. Four held-out years are evaluated; the 2017 normalization is fixed. Real observed activity is the evaluation target, not the result of an implemented MORE intervention; no causal inference. Multiple weights and R10 exclusion are sensitivity checks, not independent experiments.
