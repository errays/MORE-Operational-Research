# MORE 3.3 Critical Audit — reproduction instructions
This is an independent-code audit performed by an AI assistant, not a signed external peer review or new software release.
Inputs (not redistributed): MORE_v3.1_GitHub_Ready.zip, MORE_3.2_Validation_Scientifique.zip, MORE_Healthcare_2017_2024.csv. STAR98 loaded via installed statsmodels. Use Python and the versions in requirements.txt. Extract the 3.2 ZIP into a fresh replay directory, verify its SHA256SUMS, run source/validate.py with the absolute path to healthcare CSV, then source/tables.py, and recheck hashes. From the audit directory run:

```
python independent_audit.py /path/MORE_v3.1_GitHub_Ready.zip /path/MORE_Healthcare_2017_2024.csv /path/replay/results/validation.json
python tie_audit.py
```

Certificate comparison is an additional exact check against certification.json of the original package (same rational values and statuses). Results in audit_results.json, tie_audit.json and certificate_comparison.json. Numerical rank sensitivity is documented; exact reproduction on another platform is not promised. The original 3.2 archive is unchanged. No raw education or hospital data included. See AUDIT_FR.md for proofs, findings, caveats and references.
