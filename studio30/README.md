# MORE Studio 3.0 — Advanced Operational Research Edition (research preview)

MORE = Multi-Objective Operational and Robust Efficiency. This release extends the exact files of MORE Studio 2.5, preserving its generalized LP/MILP, multidimensional resources, robust static/adaptive and legacy DEA/industry/catalogue modes. It is an experimental scientific distribution, not a certified universal solver or public release.

## Start

- Open `web/MORE_Studio_3.0.html` in Chrome or Edge, or double-click `START_WINDOWS.bat`. No server, Python, Go or network required for the browser application.
- The Advanced tab contains nine new JSON examples. Edit the JSON, run, inspect status, decisions, plots, and export results. The LP/MILP and legacy tabs retain the previous workflows.
- Native: `./bin/more-linux-amd64 advanced_examples/10_nlp.json --out my_result.json`. Windows: `.\bin\more-windows-amd64.exe advanced_examples\10_nlp.json --out my_result.json` (use ordinary Windows backslashes; see GUIDE_FR.md).
- Node: `node source/cli.js advanced_examples/13_stochastic.json result.json`.
- Build native: `go build -o MORE source/main.go`. Build HTML: `python source/build.py`. `source/advanced.js` is a readable copy of the advanced block appended to `source/engine.js`; the latter is the actual runtime. If editing advanced.js, replace that block in engine.js before rebuilding. Go advanced routines are in main.go.

## New modes and mathematical scope

| mode | algorithm | guarantee |
|---|---|---|
| nlp | bounded multistart pattern search, normalized variables, four penalties; paired directions for equality constraints | best feasible solution found, tolerance 1e-7 scaled constraints; no general stationary or global guarantee |
| pareto | exhaustive dominance comparison, mixed senses, exact binary64 comparisons | complete nondominated subset of supplied finite feasible records; no claim on omitted decisions |
| pareto_lp | two-objective supported-point recursion, endpoint lexicographic solves | numerically reconstructed efficient objective segments of bounded LP; no exact certificate of the whole front |
| stochastic | finite-horizon DP with conditional probabilities and observed state | Bellman optimum under supplied transition model, expected or nested worst-case reward |
| dynamic | same DP restricted to deterministic transitions | optimum over given finite state/action model |
| fuzzy | linear max-min goal satisfaction and triangular RHS alpha-cuts | numerical LP optimum of specified model; no general fuzzy nonlinear solver |
| simulation | finite alternative comparison using internal FCFS M/M/c discrete-event simulator, common random numbers, separate validation | training-selected design and approximate held-out paired interval, not global stochastic optimum |
| arena | balanced replication-table import | same finite selection and validation; no Arena executable invoked |
| certificate | independent exact rational primal/dual feasibility and equality of objectives | mathematical LP optimality proof for supplied rational input/witnesses only |

The new NLP mode permits signed bounded continuous variables and a safe expression tree, not arbitrary code. It handles max/min/mixed objectives with fixed finite anchors and optional non-degradation. Constraints use `expr`, `sense: le/ge/eq`, `rhs`, positive `scale`. No automatic conversion from an arbitrary physical system into a mathematical model. Objective anchors are hard constraints in NLP, but utility references only in simulation (observations can lie outside them). The reported MOEI is a ratio only for nonnegative Q and positive V >= Q. For NLP, V is best feasible found, not a certified optimum. For DP, state rewards can be arbitrary real numbers; a ratio is not produced if its mathematical prerequisites fail. Multi-resource recovery, R90 and MOID of v2.5 are not automatically computed in every new mode. Pareto outputs are alternatives rather than one universal score. The Pareto LP routine assumes finite supported optima and refuses solver errors; it does not handle all nonconvex continuous fronts, integer or general high-dimensional front enumeration. DP requires a finite sufficient state with each next-state probability and a baseline action at each node; it does not solve arbitrary continuous-state multistage programs or partial-observability models. Fuzzy soft goals require at least the bad threshold in the LP even at lambda=0; baseline must satisfy it. Alpha-cuts apply to triangular RHS only. No probabilities are inferred from fuzzy numbers.

## Independent validation and certificates

Install optional reference dependencies: `python -m pip install numpy scipy`. For a native build, also install Go and Node if not already present. Run `python source/verify_advanced.py` from the root (uses the compiled Linux binary; on another platform change its path to the appropriate binary). `python source/verify_integration.py` reexecutes the previous v2.5 comparative test. Browser test: install Playwright and Chromium, run `python source/test_advanced_browser.py`.

`python reference_python/advanced_reference.py advanced_examples/10_nlp.json` runs independent local constrained SLSQP with multiple starts. It is an optional stronger local reference, not a globally certified nonlinear solver. `python reference_python/advanced_reference.py advanced_examples/18_certificate.json` independently solves primal and dual with HiGHS and tries rational reconstruction; export `witness` from its JSON output and run it in the certificate mode. The exact certificate checks Ax<=b, x>=0, A^T y>=c, y>=0 and c^T x=b^T y using rational arithmetic. Use decimal or fraction **strings** to preserve exact input (e.g. `"1/3"`). Failed reconstruction is explicitly uncertified, not proof of suboptimality. The certificate does not automatically certify all LP relaxations, branch-and-bound nodes, or nonlinear solutions. `source/verify_advanced.py` also verifies independent exact certificates with Python Fraction.

## Tests actually executed in this environment

- 9 advanced examples, each in Go, Node and Chromium. 20 advanced validation checks, including 4 invalid inputs rejected by both engines; 778 compared numerical values (max 2.498e-16, excluding heuristic NLP trajectories). 192 enumerated policies; 30 independent exact LP certificates generated by 60 HiGHS solves, plus 5 independently formulated fuzzy LP solves. One invalid dual rejected. Independent analytic nonlinear equality case and Rosenbrock SLSQP comparison. Erlang-C comparison of simulation waits.
- Browser: 15 checks passed, no page errors. Includes Arena-format synthetic CSV import, exports, bilingual switch, and previous workflows. Local HTML content loaded directly into Chromium due to test-environment file navigation restrictions.
- v2.5 regression: 9 examples, 30 random models, 7 special models, 1,844 reference LP/MILP calls, max difference Go/HiGHS and JS/HiGHS 1.832e-15. See `results/integration_validation.json`. Older legacy reports and v2.5 browser images are preserved as historical artifacts; not all old legacy CLI examples were rerun in this release.
- Linux native tested. Windows and macOS binaries cross-compiled, not executed on those operating systems. All nine new examples are synthetic. No Arena runtime/license available; the included `arena_synthetic.csv` is a fixture, not a real Arena export. No real clinical, maintenance or economic data validation is claimed for these new modules. No license or public publication is assigned.

See GUIDE_FR.md, Methodology_Advanced.tex, results/advanced/validation.json and browser_validation.json. See README_2.5.md and GUIDE_2.5_FR.md for the previous models. Original MORE 2.5 remains separate.
