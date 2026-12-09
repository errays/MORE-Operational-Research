# MORE 3.1–3.5 — Research consolidation

This is a consolidated research archive, **not a new integrated native engine**, a peer-reviewed publication, or a claim of universal superiority. The original MORE 3.1 source, certificates, reference outputs, and strict CI workflow are unchanged. Versions 3.2–3.5 are standalone research supplements, kept byte-for-byte as delivered in their original archives. Preserve each version's methodology, assumptions, negative results, and limitations.

| Version | Contents | Verification |
|---|---|---|
| [3.1](more31/README.md) | Formal core, exact certificates, empirical results; [Studio source](studio30/source/) | Existing strict workflow `reproducibility.yml`; two successful GitHub runs (48320848494, 48322952858), one earlier unsuccessful run (48319734996). |
| [3.2](research/v3.2/README.md) | DEA/FDH comparisons, four mathematical propositions, 120 synthetic portfolios | Archive integrity and regeneration of article tables from archived JSON; full empirical model requires original data. |
| [3.3](research/v3.3/README.md) | Separate rational verifier, interval bounds, statistical tie sensitivity | 49 exact witnesses, 49 tamper rejections, 1,000 interval cases, tie diagnostic. Full empirical rerun requires original data. |
| [3.4](research/v3.4/README.md) | Decision quality, regret, synthetic scenarios and retrospective healthcare | 960 archived decisions checked, not a full rerun of the generator. |
| [3.5](research/v3.5/README.md) | Adaptive risk strategy, 320 simulated instances, historical NSW experiment | 2,240 archived decisions and selection checks. NSW replay is optional with original input. |

## Reproduction

Use Python 3.13.5 and `requirements-lock.txt` (existing root lock). For the extensions, use single-thread BLAS settings. The original MORE 3.1 workflow intentionally retains its original environment; byte-identical numerical output is not guaranteed on every runner.

```sh
python -m pip install -r requirements-lock.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python tools/verify_consolidation.py
```

The new workflow writes `reproduction/consolidation.json` and uploads it even if a test fails. `PASS_SELECTED_CHECKS` means exactly that, not full scientific validation. It checks SHA-256 for 52 files in the four original manifests, independently regenerates selected metrics, and reports missing inputs. The generated files are written in temporary copies. Original archived files remain unchanged. To reproduce 3.1, use the existing documented procedure. To regenerate full research experiments, work in fresh copies of each version and follow its README. For v3.3, the historical `MORE_v3.1_GitHub_Ready.zip` is the original input; the consolidated check reconstructs an archive of the same 49 certificate files from the repository instead. For v3.5 NSW, obtain the original CSV separately and execute `python tools/verify_consolidation.py --nsw /path/to/nsw_mixtape.csv` (requires Node.js). This verifies the original Git blob identifier and compares numerical results with the archived output. Never commit the raw input.

## Data and rights

See [DATA_AND_RIGHTS.md](DATA_AND_RIGHTS.md). Raw Moroccan healthcare, STAR98 and NSW data are excluded. Published candidate outputs are derived statistics/decisions, not the restricted source datasets. Rights for publication of derived outputs, author attribution, institutional obligations and software license still require author approval. No license or DOI is assigned here. The original research supplements' manifests and caveats are preserved; no fabricated outcomes or references were added. NSW and historical hospital evaluations are retrospective; MORE recommendations have not been prospectively implemented. Results do not demonstrate universal superiority. An AI-assisted second implementation is not independent human peer review.

## Release gate

Review the pull request and both workflows, preserve and investigate failures, resolve any data rights and attribution questions, then merge. Only after these checks consider a versioned release and Zenodo deposit. Do not claim 3.2–3.5 are integrated into Go/JavaScript Studio; they are research extensions. Full public reproduction is limited by the omitted source datasets. No prospective or human-independent validation is claimed.
