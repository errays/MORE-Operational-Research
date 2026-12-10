# MORE 3.1 â€” Computational reproducibility package

Multi-Objective Operational and Robust Efficiency. Version prepared for a dedicated scientific repository; not yet published. The objective is to reproduce the exact reference tables and verify mathematical certificates, not claim universal numerical or empirical validity.

## Reproduce

Tested on Linux x86-64, Python 3.13.5, Go 1.23.2, Node.js 22.16.0. Python dependencies are pinned in `requirements-lock.txt`. In a terminal at repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python tools/reproduce.py --require-byte-identical --full-native
```

On Windows use WSL for this exact workflow; the runner expects a Linux binary. The script recompiles the Go source, runs Go/Node/Python tests in a temporary workspace, regenerates empirical data and certificates, checks all 49 exact certificates with independent Python rational arithmetic, compares SHA-256 against 60 original outputs, and compares both older native regression reports. It also regenerates article-ready tables in CSV and LaTeX from actual JSON results. Original archived tables are not overwritten. Strict mode fails on any byte discrepancy, even if numerical differences are small; investigate and document rather than silently replacing reference outputs. Historical GitHub Actions runs succeeded on commit da5abf5; see docs/MORE31_RELEASE_GATE.md. Cross-platform byte identity is not guaranteed.

The `reproduction/` directory may contain reconstructed restricted input/row-level data; do not commit or publish it. CI uploads only aggregate tables, a verification summary and exact certificate verification results.

## Structure

- `more31/`: unchanged research sources, methodology, aggregate empirical results, public-domain Stackloss, 49 original mathematical certificate files.
- `studio30/`: Go/JavaScript and Python source, synthetic scientific examples and validation scripts. Some UI assets/data are intentionally omitted for rights review (see DATA_AND_RIGHTS.md); this is a computational package, not a complete GUI distribution.
- `reference/original_sha256.json`: hashes of all 60 original mathematical and empirical outputs (including files reconstructed locally).
- `reference/article_tables.csv` and `.tex`: tables generated from original script output. LaTeX requires `longtable`. The source CSV maps every row to its original JSON file. Add the LaTeX file using `\input{reference/article_tables.tex}`.
- `reference/studio25_integration.json`, `reference/studio30_advanced.json`: archived native reference reports.
- `reference/local_reproduction_report.json`: observed result of strict local re-execution.
- `.github/workflows/reproducibility.yml`: automated full test on GitHub Actions.

## Important scientific limitations

The STAR98/Stackloss studies are observational. The Stackloss temporal validation is inconclusive; retain the zero valid scores. The mathematical verifier covers bounded binary enumeration and a specific convex QP family, not general nonconvex NLP or all MILPs. Exact numerical reproduction in one environment is not independent replication by other researchers. Article novelty and causal effects of interventions remain unproven.

## Publication

Suggested tag `v3.1.0`, subject to the authors' approval. See `PUBLISH_FR.md` for steps. Complete authorship and license before release. Do not include a fictitious DOI. Once deposited, cite the version-specific Zenodo DOI and the immutable Git commit SHA in the manuscript.

### Exact versus portable verification

The strict reference run uses the local environment with default thread settings (no explicit OpenBLAS/OMP/MKL overrides). Historical CI used strict byte identity; the review candidate uses portable verification and has not yet been validated end-to-end. A separate single-thread strict run reproduced the 117 table rows and 49 certificates but failed strict byte comparison of two numerical reports because of SLSQP last-digit differences (see `reference/single_thread_strict_report.json`). An optional non-strict mode allows only pre-specified numerical diagnostics within absolute 1e-8 while still demanding exact tables, exact certificate files and other outputs. Its full single-thread re-execution did not finish within the execution limit, so that mode is not claimed validated end-to-end. No guarantee of strict identity across platforms is made.

## Research consolidation: MORE 3.1-3.5

See [CONSOLIDATION.md](CONSOLIDATION.md) for the versioned research archive, verification scope and limitations. Versions 3.2-3.5 are standalone supplements; the native 3.1 workflow is preserved.

## Reviewer verification candidate

See [certificate contract](docs/MORE31_CERTIFICATION.md) and [release gate](docs/MORE31_RELEASE_GATE.md). Run `python -m unittest discover -s tests/fast -v` and `python tools/verify_archived_certificates.py` before the full portable reproduction (`python tools/reproduce.py --verify-certificates --full-native`). The root citation describes the 3.5 archive; prepare a separately reviewed 3.1 snapshot before release.
