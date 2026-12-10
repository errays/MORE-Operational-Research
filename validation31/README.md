# MORE 3.1 — Phase 2 validation candidate

This standalone supplement preserves the historical core and reference data. It is not a replacement for the main reproduction workflow. Phase 1 portable reproduction passed on commit `46104350e773907326ea74968b607e6d94aa4fda` (GitHub Actions run 48558077147). Phase 2 CI, OSQP and Docker results must be checked on the new commit; this text does not claim that they have passed.

## Reproduce

Use Python 3.13.5 from this directory:

```sh
python -m pip install -r requirements.txt osqp==1.0.4
python tools/replay.py --workers 1 --output evidence/serial
python tools/replay.py --workers 2 --output evidence/parallel
python tools/test_validation.py
python tools/compare_qp.py --certificates evidence/serial --output evidence/qp_comparison.json --require-osqp
python tools/synthetic_bench.py --output evidence/synthetic
```

`tools/more_cli.py` supports LP, bounded binary MILP (at most 12 binary variables), and factorized convex QP. For example: `python tools/more_cli.py solve --input fixtures/lp.json --certify`. A numerical QP candidate may fail exact rational certification. Unbounded LP and infeasible QP certificates are not supported. The synthetic analogue is not calibrated to real data and supports no causal claim. The benchmark reports solver objective errors and feasibility, not universal superiority. Generated evidence stays outside Git except the historical hash manifest; CI uploads selected reports. The Docker image is a candidate, not digest-pinned; its default command compares SLSQP and optional OSQP (OSQP is tested separately by the phase2 CI job).

Licensing and redistribution remain subject to the repository's LICENSE_SCOPE.md and DATA_AND_RIGHTS.md. No release or DOI is assigned here.
