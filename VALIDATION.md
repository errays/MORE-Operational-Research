# Verification evidence — proposed MORE v3.5.0

Reference commit: `6a4968ed1b339a3be8ee038218ee2986346f1575` ([source](https://github.com/errays/MORE-Operational-Research/commit/6a4968ed1b339a3be8ee038218ee2986346f1575)).

## Verified GitHub Actions on main — 2026-12-09

- [Strict v3.1 reproduction](https://github.com/errays/MORE-Operational-Research/actions/runs/48347646451): success, 60/60 byte-identical files, 117 article-table rows, 49 exact certificates, two native regression reports identical.
- [Selected v3.2–3.5 checks](https://github.com/errays/MORE-Operational-Research/actions/runs/48347646384): success, 52 archive hashes, v3.2 tables regenerated from archived JSON, 49 valid certificates and 49 tamper rejections, 1,000 interval cases (290 strictly tightened), 960 v3.4 and 2,240 v3.5 simulated decisions checked, maximum archived metric discrepancy about 5e-11. The v3.5 selection checks cover 2,240 decisions.

The first v3.1 strict run [48319734996](https://github.com/errays/MORE-Operational-Research/actions/runs/48319734996) failed; subsequent successful runs do not resolve its exact cause or guarantee cross-platform byte identity. The selected checks do not fully rerun the v3.2 empirical model and generator, v3.3 full empirical audit, v3.4 historical healthcare analysis and generator, or v3.5 synthetic generator and bootstrap contrasts. NSW full replay requires a separately acquired original CSV and Node.js.

## Scope and limitations

- Mathematical properties hold under stated hypotheses and certificates apply to the tested problem classes.
- Mixed empirical results and negative findings are retained. No claim of universal superiority.
- NSW evaluates historical randomized interventions retrospectively; MORE policies themselves were not implemented prospectively.
- No independent human replication or formal peer review is claimed.
- Some original datasets are not redistributed. Derived outputs and third-party rights still require review.
- See repository CONSOLIDATION.md and DATA_AND_RIGHTS.md.
