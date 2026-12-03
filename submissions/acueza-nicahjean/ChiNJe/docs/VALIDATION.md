# Validation Record

**Updated:** 24 November 2026  
**Purpose:** Record only validation supported by the available test output and project evidence. This is not a declaration that the Tower model is analysis-ready.

## 1. Automated test record

### Focused assigned-property and frame integration tests

Command:

```powershell
& .\.venv312\Scripts\python.exe -m pytest -q `
    tests/test_api_real_analysis.py `
    tests/test_property_assignment.py `
    tests/test_structure_solver_per_member_frame.py
```

Recorded result: **35 passed in 1.63 s**.

The covered path includes assigned section/material resolution, assigned-member self-weight accounting, member-specific truss properties, a synthetic assigned frame cantilever, frame-property handoff, and relevant invalid-property/configuration cases.

### Full test suite

Use the offscreen Qt platform on this Windows checkout:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
& .\.venv312\Scripts\python.exe -m pytest -q tests
$pytestExit = $LASTEXITCODE
Write-Host "pytest exit code: $pytestExit"

& .\.venv312\Scripts\python.exe -m compileall -q core tests
$compileExit = $LASTEXITCODE
Write-Host "compileall exit code: $compileExit"
```

Recorded result on 24 November 2026:

```text
204 passed in 6.83s
pytest exit code: 0
compileall exit code: 0
```

A preceding run without `QT_QPA_PLATFORM=offscreen` printed a Windows fatal exception (`0x8001010d`) inside `pytest-qt` event processing but continued and reported 197 passed. The offscreen rerun completed without that exception. Preserve this note for reproducibility.

## 2. Implemented numerical scope

| Item | Evidence/status | Boundary |
|---|---|---|
| 3D truss element/direct-stiffness solver | Implemented; included in full test suite | Tested formulations only; not proof of full Tower validity. |
| In-house LU | Implemented and tested | B0 n=50 LU/Cholesky/NumPy comparisons pass relative, absolute, and residual checks. Large 3000 x 3000 solve completed in 30.166 s; performance target of a few seconds not met. |
| B4 tripod truss | PASS for tested reference model | Does not validate the full Tower model. |
| Stability diagnostic | Executes and returns Tower `UNSTABLE` | This is a diagnostic result under stated assumptions; not a source-confirmed as-built support model. |
| Mixed truss/frame solver | Implemented and tested in current suite | Dedicated B1-B3 benchmark harness and synthetic public API integration tests pass for the tested configurations; full Tower validity is not established. |
| Assigned section/material resolver | Focused and full test suites pass | Synthetic models only; the original Tower still has unassigned source property IDs. |
| Assigned LC1 API | Synthetic ready-model tests pass | Does not authorize Tower LC1; Tower readiness and D8 gates remain blocking. |
| GUI tests | Included in the latest 204-test suite | Automated GUI tests passed; manual GUI acceptance and all end-to-end behaviors still require explicit evidence. |

## 3. Benchmark register

| Benchmark | Status | Evidence / remaining limitation |
|---|---|---|
| B0 50 x 50 SPD | PASS for tested system | Custom LU and Cholesky agree with NumPy; relative difference < 1e-10, maximum absolute difference < 1e-12, and normalized residual < 1e-10. |
| B0 1,467 x 1,467 | PASS for recorded representative run | Performance test passed again; preserve exact environment and timing record. |
| B0 3,000 x 3,000 | NUMERICAL PASS; PERFORMANCE TARGET NOT MET | Separate script completed using own_lu in 30.166 s; normalized residual 2.603e-15. The benchmark's "few seconds" target was not achieved. This is a standalone script, not a pytest test. |
| B1 simply supported beam | PASS for tested benchmark harness and public API integration | Independent harness passed 1, 2, 4, 8 and 16 element configurations. Public API integration passed for a four-element model. |
| B2a cantilever point load | PASS for tested benchmark harness and public API integration | Reactions, fixed-end moment, tip deflection and rotation passed in the tested configurations. |
| B2b cantilever UDL | PASS for tested benchmark harness and public API integration | Reactions, fixed-end moment, tip deflection and rotation passed in the tested configurations. |
| B3 portal frame | PASS for tested benchmark harness and public API integration | Public API results passed against the separate 2D reference implementation. Same idealized assumptions; not an independent engineering model review. |
| B4 tripod truss | PASS for tested model | Preserve reference inputs, full precision and tolerance record. |

## 4. Tower stability/readiness record

Current source-model facts:

- 505 nodes, 1,941 members, 16 conceptual support locations, 13 groups.
- All member section/material assignments remain `UNASSIGNED` in the audited source dataset.
- All source support restraint labels remain `TBD`.
- Model classification is conceptual/not-as-built and not-analysis-ready.

Diagnostic accounting previously recorded:

- 3,030 nominal DOFs;
- 48 diagnostic translational restraints (3 per each of 16 base support locations);
- 1,515 automatically inactive truss rotational DOFs;
- 1,467 free translational DOFs;
- 16 direct zero-stiffness directions;
- 72 total zero-energy modes (the 16 direct directions are contained within these 72).

Diagnostic result: **UNSTABLE**. Do not report the Tower as stable, do not publish trusted real Tower LC1 results, and do not apply arbitrary stiffness/support/member changes to make it pass.

## 5. Required checks not yet demonstrated

- B0 performance improvement or formally accepted deviation from the 3000 x 3000 "few seconds" target.
- Extend production API benchmark coverage where needed, including additional mesh-refinement cases and internal member station-action checks.
- Complete N1-N14 validation, including no-support failure, load-case equilibrium, superposition, unit invariance, rotation invariance, mesh refinement, and relevant Tower response checks.
- Approved source-backed Tower supports, member properties, deck/platform loads and antenna/equipment loads.
- Authoritative NSCP load combination, wind, dead/live and occupancy extracts; instructor decisions on seismic procedure/site assumptions.
- GUI manual acceptance: Analyze, visible results, mock banner, stale marking after edits, clearing old results on failure, save/reopen and rerun.
- Consistent exports from one identified run.

## 6. Validation sign-off rule

The latest recorded full-suite result is `204 passed in 6.83s`, with pytest exit code 0 and `compileall` exit code 0. The complete `tests/test_api_real_analysis.py` file also passed independently: `15 passed in 0.50s`. A test count is evidence only for the tests actually executed. Do not use any test count as a substitute for unrun benchmarks, missing source data, unresolved D8, or manual GUI checks. Keep all limitations visible in the final report and demo.

