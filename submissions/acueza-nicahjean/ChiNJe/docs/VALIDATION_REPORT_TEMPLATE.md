# Structural Solver Validation Report

> \\\*\\\*Status:\\\*\\\* TEMPLATE â€” NOT YET A VALIDATION RESULT  
> Complete this report only with outputs from the actual solver and recorded test runs. Do not fill missing values by estimation. Keep mock results separate from numerical solver results.

## 1\. Project and run identification

|Item|Recorded value|
|-|-|
|Project|Tokyo Tower Solver|
|Report version|\[enter]|
|Run date and time|\[enter]|
|Git branch|\[enter]|
|Git commit|\[enter]|
|Python interpreter|`.\\\\.venv312\\\\Scripts\\\\python.exe`|
|Python version|\[enter]|
|Operating system|\[enter]|
|Test command|\[enter exact command]|
|Solver version / implementation|\[enter]|

### Run status

Choose one for each test: **PASS / FAIL / NOT RUN / UNRESOLVED / NOT APPLICABLE**.

|Validation group|Status|Evidence / test output reference|
|-|-|-|
|B0 â€” Linear algebra|NOT RUN|\[enter]|
|B4 â€” 3D tripod truss|NOT RUN|\[enter]|
|T1 â€” Stability test|UNRESOLVED|\[enter approved definition and evidence]|
|T2 â€” Stability test|UNRESOLVED|\[enter approved definition and evidence]|
|T3 â€” Stability test|UNRESOLVED|\[enter approved definition and evidence]|
|T4 â€” Stability test|UNRESOLVED|\[enter approved definition and evidence]|
|Tokyo Tower stability diagnostic|NOT RUN|\[enter]|
|Full test suite|NOT RUN|\[enter]|

## 2\. Model scope, conventions, and limitations

### 2.1 Formulation used in this validation

* Analysis type: \[enter]
* Element formulation: \[enter; e.g., 3D pin-jointed truss for the current solver scope]
* Nominal nodal DOFs: \[enter]
* Active DOFs and automatic restraints: \[enter]
* Support configuration: \[enter explicitly]
* Solution method: \[enter]
* Units used internally: \[enter]

### 2.2 Sign and axis conventions

Record the conventions actually used for the run. The project assumptions currently state: right-handed global axes, X and Y horizontal, Z positive upward; gravity acts in -Z; tension is positive and compression negative; reactions and displacements are positive along the corresponding global positive axis.

|Convention|Used in this run?|Notes / deviations|
|-|-|-|
|Global axes: X, Y horizontal; Z up|\[yes/no]|\[enter]|
|Gravity direction: -Z|\[yes/no/not applicable]|\[enter]|
|Axial force: tension +, compression -|\[yes/no]|\[enter]|
|Internal units: N, m, Pa|\[yes/no]|\[enter]|
|Display units|\[enter]|\[enter]|

### 2.3 Model limitations and honesty statement

The tower dataset is conceptual geometry, not as-built and not analysis-ready. Dimensions, bracing, platforms, and transitions include visually inferred geometry. Geometry/connectivity checks do not establish structural stability or engineering adequacy. Record all assumed material properties, section properties, supports, and loads as analysis assumptions rather than source-data facts.

Additional limitations for this run:

* \[enter]
* \[enter]

## 3\. Numerical acceptance criteria

Use the reference criteria in the project benchmark documentation. For near-zero reference values, use the stated absolute tolerance rather than relying on relative error.

|Benchmark / quantity|Relative tolerance|Absolute tolerance|Source / approval status|
|-|-:|-:|-|
|B0 linear algebra|1e-10|1e-12|`docs/BENCHMARKS.md`; instructor approval status: pending in current documentation|
|B4 exact closed-form results|1e-6|Displacement: 1e-9 m; force: 1e-6 kN|`docs/BENCHMARKS.md`; instructor approval status: pending in current documentation|
|Other tests|\[enter]|\[enter]|\[cite project document / approval]|

For a nonzero reference value, report relative error as:

`relative error = abs(computed - reference) / abs(reference)`

For a reference value that is zero or sufficiently close to zero, report absolute error and compare it with the applicable absolute tolerance. State the rule used for deciding that a reference is near zero: \[enter approved rule].

## 4\. B0 â€” Linear algebra self-test

### 4.1 Test configuration

|Item|Value|
|-|-|
|Matrix type|Symmetric positive definite (SPD)|
|Matrix size|\[enter; documented BENCHMARKS.md case is n = 50]|
|Random seed|\[enter]|
|Right-hand side|\[enter]|
|Solver used|\[enter actual value, e.g. `own\\\_lu`]|
|NumPy reference|`numpy.linalg.solve`|
|Cholesky comparison|\[enter result, or NOT RUN if not performed]|

### 4.2 Accuracy results

|Metric|Computed value|Acceptance criterion|Status|
|-|-:|-:|-|
|Relative difference from NumPy|\[enter]|< 1e-10|\[PASS/FAIL]|
|Relative residual, `||A x - b||
|Cholesky comparison|\[enter]|\[state criterion used]|\[status]|

### 4.3 Robustness tests

|Test|Expected behavior|Actual behavior / evidence|Status|
|-|-|-|-|
|Singular matrix with two equal rows|Raise `AnalysisError`; do not return a solution|\[enter]|\[status]|
|Zero matrix|Raise `AnalysisError`|\[enter]|\[status]|
|Explicit row-pivoting case|Correctly swap rows and solve|\[enter]|\[status]|
|Numerical near-singularity case|Follow documented scale-aware detection policy|\[enter policy and result]|\[status]|
|NaN / Inf in matrix or RHS|Raise clear `AnalysisError`|\[enter separately for `lu\\\_factor` and `lu\\\_solve`]|\[status]|
|Invalid matrix/vector dimensions|Raise `AnalysisError` with a useful message|\[enter]|\[status]|

### 4.4 Performance result for the representative free-DOF system

This is the A-D1a representative solve requirement. It does **not** replace the separate 3000 x 3000 performance target in the repository benchmark document.

|Item|Actual result|
|-|-:|
|Matrix size|1467 x 1467|
|Solver used|\[enter]|
|Elapsed time (seconds)|\[enter measured time]|
|Relative difference from NumPy|\[enter]|
|Relative residual|\[enter]|
|Target|< 10 seconds|
|Status|\[PASS/FAIL]|

### 4.5 Separate 3000 x 3000 documented target

|Item|Actual result|
|-|-|
|Run performed?|\[YES / NO]|
|Matrix generation and seed|\[enter]|
|Solver used|\[enter]|
|Elapsed time|\[enter]|
|Accuracy / residual evidence|\[enter]|
|Status|\[PASS / FAIL / NOT RUN]|

Do not claim the 3000 x 3000 target passed based on the 1467 x 1467 test.

## 5\. B4 â€” 3D tripod truss benchmark

### 5.1 Reference model

|Input|Reference value|
|-|-|
|Node A|(3, 0, 0) m|
|Node B|(-1.5, 2.598076, 0) m|
|Node C|(-1.5, -2.598076, 0) m|
|Apex D|(0, 0, 4) m|
|Members|D-A, D-B, D-C|
|Member length|5.000 m each|
|Area|0.002 m^2|
|Young's modulus|200 GPa|
|Supports|A, B, C: ux, uy, uz fixed|
|Applied load|60 kN downward (-Z) at D|

### 5.2 Computed versus reference results

Use compression as negative, consistent with the project sign convention.

|Quantity|Reference|Computed|Absolute error|Relative error (if meaningful)|Tolerance|Status|
|-|-:|-:|-:|-:|-:|-|
|Axial force, D-A (kN)|-25.000|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Axial force, D-B (kN)|-25.000|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Axial force, D-C (kN)|-25.000|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Reaction A, Fx (kN)|-15.000|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Reaction A, Fy (kN)|0.000|\[ ]|\[ ]|N/A|1e-6 kN absolute|\[ ]|
|Reaction A, Fz (kN)|+20.000|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Reaction B, Fx (kN)|+7.500|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Reaction B, Fy (kN)|-12.990|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Reaction B, Fz (kN)|+20.000|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Reaction C, Fx (kN)|+7.500|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Reaction C, Fy (kN)|+12.990|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Reaction C, Fz (kN)|+20.000|\[ ]|\[ ]|\[ ]|\[ ]|\[ ]|
|Apex D, ux (m)|0.000|\[ ]|\[ ]|N/A|1e-9 m absolute|\[ ]|
|Apex D, uy (m)|0.000|\[ ]|\[ ]|N/A|1e-9 m absolute|\[ ]|
|Apex D, uz (m)|-0.000390625|\[ ]|\[ ]|\[ ]|1e-9 m absolute|\[ ]|

Reference reactions and member forces are from `docs/BENCHMARKS.md`. Retain the full precision of computed values in the evidence; the table may display rounded values.

### 5.3 Automatic rotational restraints

The B4 reference requires reporting that rotational DOFs at A, B, C, and D were automatically restrained because the connected elements are trusses. These are numerical DOF handling for truss-only nodes and must be reported separately from the physical translational support constraints.

|Item|Expected|Computed|Status|
|-|-:|-:|-|
|Nodes with auto-restrained rotations|A, B, C, D|\[enter]|\[status]|
|Rotational DOFs auto-restrained|12|\[enter]|\[status]|
|User-imposed translational support restraints|9|\[enter]|\[status]|

### 5.4 Equilibrium

|Check|Computed value|Acceptance criterion|Status|
|-|-:|-:|-|
|Sum of applied and reaction forces in X|\[enter]|applicable benchmark tolerance|\[status]|
|Sum of applied and reaction forces in Y|\[enter]|applicable benchmark tolerance|\[status]|
|Sum of applied and reaction forces in Z|\[enter]|applicable benchmark tolerance|\[status]|
|Other equilibrium checks performed|\[enter]|\[enter]|\[status]|

## 6\. T1â€“T4 â€” Stability diagnostic test suite

> \\\*\\\*Do not implement or report expected mode counts from this template.\\\*\\\* The detailed T1â€“T4 definitions and expectations must first be reconciled against the controlling A-D1a instructions and the latest approved project decisions. Record the approved test definition here before running it.

|Test|Approved geometry / supports / restraints|Expected zero modes and participating nodes|Computed findings|Status|
|-|-|-|-|-|
|T1|\[enter after reconciliation]|\[enter after reconciliation]|\[enter]|UNRESOLVED|
|T2|\[enter after reconciliation]|\[enter after reconciliation]|\[enter]|UNRESOLVED|
|T3|B4 tripod benchmark, if confirmed by approved test plan|\[enter approved expectation]|\[enter]|NOT RUN|
|T4|\[enter area-scaling definition after reconciliation]|\[enter approved expectation]|\[enter]|UNRESOLVED|

For each test, record:

* Full node coordinates and member incidences.
* Explicit physical support restraints.
* Automatically restrained DOFs, separately from user restraints.
* Free DOF count and matrix dimensions.
* Eigenvalue scaling and classification thresholds actually used.
* Zero, soft, unresolved, and negative mode counts.
* Numerical evidence and test output.
* Whether the result is PASS, FAIL, or UNRESOLVED. An unresolved classification must not be reported as stable.

## 7\. Tokyo Tower stability diagnostic

### 7.1 Model identity and diagnostic-only assumptions

|Item|Expected / documented value|Actual value|
|-|-:|-:|
|Nodes|505|\[enter]|
|Members|1,941|\[enter]|
|Support locations|16|\[enter]|
|Nominal DOFs|3,030|\[enter]|
|Translational DOFs|1,515|\[enter]|
|Rotational DOFs|1,515|\[enter]|
|User-restrained translations (16 x 3)|48|\[enter]|
|Auto-restrained rotations, if all nodes are truss-only|1,515|\[enter]|
|Free translational DOFs|1,467|\[enter]|

Diagnostic baseline, only if used exactly as approved: pinned translational restraints (ux, uy, uz) at all 16 base nodes; E = 200 GPa; uniform A = 0.01 m^2. These are diagnostic assumptions, not source-data properties or production section assignments. Label them **DIAGNOSTIC ONLY â€” PLACEHOLDER SECTION**.

### 7.2 Stability computation and classification

|Item|Actual value|
|-|-|
|Reduced free-translational stiffness matrix size|\[enter]|
|Zero / negligible diagonal DOFs|\[enter]|
|Relative zero-diagonal tolerance and justification|\[enter]|
|Jacobi scaling applied|\[yes/no; details]|
|Eigenvalue solver|\[enter]|
|Symmetry check / treatment|\[enter]|
|Smallest ten eigenvalues|\[attach table]|
|Largest eigenvalue classified as zero mode|\[enter]|
|Smallest eigenvalue above zero threshold|\[enter]|
|Spectral gap|\[enter; define calculation]|
|Zero-mode count|\[enter]|
|Soft-mode count|\[enter]|
|Unresolved-mode count|\[enter]|
|Negative-mode count|\[enter]|
|Overall classification|\[STABLE / UNSTABLE / UNRESOLVED]|

Record the approved eigenvalue classification thresholds used by the A-D1a specification and the actual computation. Do not change thresholds silently.

### 7.3 Participating nodes and connectivity observations

Use the entire zero-mode subspace for participation analysis, not separate interpretations of arbitrary individual eigenvectors. Record the participation calculation and threshold used.

|Result|Finding|
|-|-|
|Maximum nodal participation measure|\[enter]|
|Participation threshold|\[enter]|
|Participating node IDs|\[list or attach]|
|Nodes connected to fewer than three members|\[list or attach]|
|Any data/connectivity anomalies|\[enter]|

### 7.4 Engineering interpretation and restrictions

* Stability conclusion: \[enter only after completed diagnostic]
* Mechanisms identified: \[enter]
* Limitations: \[enter]
* Required follow-up decision, if unstable or unresolved: \[enter]
* Confirm that no supports, members, or stiffness were silently added: \[yes/no and evidence]

## 8\. Test-suite record

Record the exact commands and full test summaries. Use the project virtual-environment interpreter, not an unqualified `python` command.

|Test run|Exact command|Result|Duration|Output / log reference|
|-|-|-|-:|-|
|LU tests|`\\\\.venv312\\\\Scripts\\\\python.exe -m pytest tests\\\\test\\\_core\\\_linalg.py -q`|\[enter]|\[enter]|\[attach]|
|Element tests|`\\\\.venv312\\\\Scripts\\\\python.exe -m pytest tests\\\\test\\\_core\\\_elements.py -q`|\[enter]|\[enter]|\[attach]|
|Solver tests|`\\\\.venv312\\\\Scripts\\\\python.exe -m pytest tests\\\\test\\\_core\\\_solver.py -q`|\[enter]|\[enter]|\[attach]|
|Stability tests|`\\\\.venv312\\\\Scripts\\\\python.exe -m pytest tests\\\\test\\\_core\\\_stability.py -q`|\[enter]|\[enter]|\[attach]|
|Full test suite|`\\\\.venv312\\\\Scripts\\\\python.exe -m pytest tests -q`|\[enter]|\[enter]|\[attach]|

Historical baseline noted during development: 18 tests passed across the then-existing element, LU, and solver test files. This is a prior targeted-test result, not evidence that the current full test suite passes. Rerun tests and record fresh output before submission.

## 9\. Deviations, failures, and unresolved issues

|ID|Requirement / test|Finding|Impact|Corrective action / owner|Status|
|-|-|-|-|-|-|
|\[enter]|\[enter]|\[enter]|\[enter]|\[enter]|\[open/closed]|

Do not hide failed, skipped, unresolved, or not-run tests. Explain any deviation from the approved model, reference values, assumptions, or tolerances.

## 10\. Overall validation conclusion

**Overall status:** \[NOT YET VALIDATED / PARTIALLY VALIDATED / VALIDATED WITH LIMITATIONS / FAILED]

### Supported and validated capabilities

* \[list only features with test evidence]

### Unsupported or unvalidated capabilities

* \[list]

### Model-specific conclusion

\[State what the evidence supports. Do not describe a conceptual model as as-built, analysis-ready, structurally adequate, code-compliant, or safe unless separate verified evidence supports that claim.]

### Evidence attached

* \[ ] Full test output
* \[ ] Benchmark computed-versus-reference tables
* \[ ] LU timing and numerical error
* \[ ] T1â€“T4 test definitions and outputs
* \[ ] Tower stability diagnostic output
* \[ ] Relevant plots / matrix diagnostics
* \[ ] Git commit and environment details

\---

**Preparation note:** This template is a reporting aid. It does not change the project source files, benchmark definitions, tolerance approvals, or the controlling A-D1a task. Keep all placeholders until measured results and approved test definitions are available.



## Environment and Test Verification



\*\*Date:\*\* November 20, 2026



\*\*Python environment:\*\* `.venv312` (Python 3.12)



\*\*Test command:\*\*



```powershell

.\\\\.venv312\\\\Scripts\\\\python.exe -m pytest tests -q

```



\*\*Test environment:\*\* `QT\\\_QPA\\\_PLATFORM=offscreen`



\*\*Results:\*\*



| Item | Result |

|---|---|

| Tests collected | 57 |

| Tests passed | 57 |

| Tests failed | 0 |

| Execution time | 8.13 seconds |

| Required package imports | Successful |

| Dependency check | No broken requirements found |



\*\*Status:\*\* The existing test suite passes. This does not establish completion of the outstanding A-D1a benchmarks or the Tokyo Tower stability diagnostic.



## Demonstration Model Save and Reopen Verification

**Date:** November 20, 2026

**File:** `models/tokyo_tower_demo.json`

| Check | Result |
|---|---|
| Model import | Successful |
| Model save | Successful |
| Model reopen | Successful |
| Model name | Tokyo Tower |
| Node count | 505 |
| Member count | 1,941 |
| Support count | 16 |

**Status:** Geometry-model saving and reopening verified.

**Limitation:** This verifies model persistence only. It does not establish structural stability or analysis readiness.