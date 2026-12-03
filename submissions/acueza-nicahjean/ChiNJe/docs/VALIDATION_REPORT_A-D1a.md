# Structural Solver Validation Report
## A-D1a — Checkpoint 1a

**Overall status: VALIDATED WITH LIMITATIONS**  
**Project:** Tokyo Tower Solver  
**Run date:** November 21, 2026  
**Environment:** Windows, Python 3.12.10, `.venv312`  
**Test command:** ` .\.venv312\Scripts\python.exe -m pytest tests -v`  
**GUI test environment:** `QT_QPA_PLATFORM=offscreen`  
**Git branch / baseline commit (latest read-only audit):** `solver` / `9536692`.

---

## 1. Executive summary

Checkpoint 1a passed the complete project test suite: **89 passed, 0 failed**, in **7.31 seconds** on the latest recorded run.

The checkpoint includes a 3D pin-jointed truss element, an in-house LU decomposition with partial pivoting, a direct-stiffness truss solver, and a stability diagnostic based on the free-translational stiffness matrix. The previously missing `run_stability_diagnostic()` function was recovered from Git checkpoint `014480c`, adapted to use the current node-ID mapping helper, and restored to `core/stability.py`.

The Tokyo Tower diagnostic ran on the current conceptual model and returned **UNSTABLE** under the documented diagnostic-only assumptions. This is a conclusion about this model representation and its assumptions; it is not a conclusion about the actual built Tokyo Tower.

## 2. Test-suite results

| Test group | Passed | Result |
|---|---:|---|
| 3D truss elements | 7 | PASS |
| Own LU implementation | 17 | PASS |
| Direct-stiffness solver / B4 | 11 | PASS |
| Stability and threshold tests (T1-T4) | 14 | PASS |
| Tokyo Tower stability diagnostic | 1 | PASS (diagnostic computed; conclusion UNSTABLE) |
| GUI tests | 7 | PASS |
| Model import tests | 6 | PASS |
| JSON round-trip tests | 2 | PASS |
| Results contract and API tests | 24 | PASS |
| **Total** | **89** | **PASS** |

Latest recorded full-suite output: `docs/A-D1a_Evidence/full_test_suite_after_threshold_tests.txt`

Latest recorded summary: **89 passed in 7.31s**. Earlier full-suite logs are retained in the evidence folder.

## 3. Scope, formulation, and assumptions

- **Analysis formulation:** 3D pin-jointed truss.
- **Nominal nodal DOFs:** 6 per node (`ux`, `uy`, `uz`, `rx`, `ry`, `rz`).
- **Active structural DOFs:** translations. Rotations at truss-only nodes are automatically restrained numerically and reported separately from user-imposed translational supports.
- **Linear system solution:** in-house LU with partial pivoting (`own_lu`).
- **Stability eigenanalysis:** NumPy `eigvalsh()` / `eigh()` on the Jacobi-scaled free-translational stiffness matrix.
- **Internal units:** N, m, Pa, as stated in the implementation documentation.
- **Axes and signs:** right-handed global axes; X and Y horizontal; Z positive upward; tension positive and compression negative. Gravity convention is -Z, but no gravity load is part of the B4 or tower stability diagnostic runs reported here.
- **Tower supports:** pinned translational restraints (`ux`, `uy`, `uz`) applied in memory to the 16 base support nodes.
- **Tower placeholder properties:** E = 200 GPa and uniform A = 0.01 m². These are diagnostic assumptions, not verified material or production section assignments.

The tower geometry is conceptual and includes visually inferred geometry. It is not as-built or analysis-ready. Geometry and connectivity checks do not establish engineering adequacy, code compliance, or safety.

## 4. B0 — Linear algebra

### 4.1 50 × 50 SPD comparison

The 50 × 50 SPD matrix was generated as `G.T @ G + 50 * I`, with matrix seed 1234 and right-hand-side seed 7. The in-house LU result was compared with `numpy.linalg.solve`.

| Metric | Measured value | Criterion | Result |
|---|---:|---:|---|
| Solver | `own_lu` | In-house LU | PASS |
| Relative difference from NumPy | 1.9907716275266754e-14 | < 1e-10 | PASS |
| Relative residual | 4.8979635039806390e-16 | < 1e-10 | PASS |

The benchmark document specifies a fixed seed but does not specify its numeric value in the inspected section. The seeds used for this recorded run are stated above so the run is reproducible.

### 4.2 1467 × 1467 representative performance / accuracy run

The matrix was generated as `G.T @ G + n * I`, with matrix seed 20260101 and RHS seed 99.

| Metric | Measured value | Criterion | Result |
|---|---:|---:|---|
| Matrix size | 1467 × 1467 | 1467 × 1467 | PASS |
| Solver | `own_lu` | In-house LU | PASS |
| Elapsed LU time | 3.5738018999982160 s | < 10 s | PASS |
| Relative difference from NumPy | 3.9767190186002738e-13 | < 1e-10 | PASS |
| Relative residual | 1.9371732127135964e-15 | < 1e-10 | PASS |

This is the A-D1a representative 1467 × 1467 run. It does not establish the separate 3000 × 3000 performance target.

### 4.3 Robustness tests and limitations

All 17 tests in `tests/test_core_linalg.py` passed. They cover comparisons with NumPy, singular-matrix handling, finite-input validation, invalid and empty matrix dimensions, incompatible inputs, the 1467 x 1467 performance case, tiny-pivot warning behavior, and uniform matrix scaling.

The current LU input-validation behavior is:

- `lu_factor()` rejects invalid dimensions, empty matrices, and non-finite matrix entries.
- `lu_solve()` validates matrix and right-hand-side dimensions and rejects non-finite inputs.
- Exact-zero pivots are still handled by the existing exact-zero singularity check.

The current near-zero pivot reporting behavior is:

- `_diagnose_pivots()` is called by `lu_solve()` and compares pivot magnitudes against a heuristic threshold based on machine epsilon, matrix size, and the matrix infinity norm: `eps * n * ||A||_inf`.
- Tiny-pivot indices, magnitudes, and a pivot-magnitude ratio are included in diagnostic details. Warning messages are propagated into `SolverResult.warning`.
- A test confirms that a tiny nonzero pivot produces a warning. Another confirms that uniformly scaling a matrix does not, by itself, trigger the warning.
- This reporting is integrated into `lu_solve()`; direct calls to `lu_factor()` do not currently return these diagnostic details.

This threshold is a diagnostic heuristic. It is not proof that a matrix is singular, and the pivot ratio is not a condition-number estimate. The implementation does not currently report a condition-number estimate. Although the spectral gap is calculated and reported, the final conclusion does not apply a separate gap-based unresolved rule for ambiguous spectra. Section 5.6 does not provide a numerical definition of a clear gap; this criterion requires an agreed and tested rule before full compliance can be claimed.

Other B0 limitations remain:

- No Cholesky implementation was found in `core` or `tests`; the benchmark's LU-versus-Cholesky comparison was not performed.
- The separate 3000 x 3000 SPD performance target was not run.

**B0 status: PARTIALLY VALIDATED.** The LU comparisons, input-validation tests, tiny-pivot warning tests, and 1467 x 1467 performance target passed. The Cholesky comparison and 3000 x 3000 target remain outstanding.

## 5. B4 — 3D tripod truss

### 5.1 Model and inputs

- A = (3, 0, 0) m; B = (-1.5, 2.598076, 0) m; C = (-1.5, -2.598076, 0) m; D = (0, 0, 4) m.
- Three members: D–A, D–B, D–C.
- E = 200 GPa; A = 0.002 m².
- Nodes A, B, C have `ux`, `uy`, `uz` fixed.
- Applied load: -60,000 N in global Z at apex D.

The B4 implementation tests passed, including member compression, reactions, apex displacement, automatic rotational restraints, per-member overrides, and global equilibrium.

### 5.2 Computed results

Member axial forces, N (compression negative):

| Member | Computed force (N) | Reference (N) |
|---|---:|---:|
| D–A | -25000.000000000000 | -25000 |
| D–B | -24999.999450887997 | -25000 |
| D–C | -24999.999450887997 | -25000 |

Support reactions, N:

| Support | Fx (N) | Fy (N) | Fz (N) |
|---|---:|---:|---:|
| A | -15000.000000000000 | 0.000000000000 | 20000.000000000004 |
| B | 7500.000000000001 | -12990.380000000001 | 20000.000000000000 |
| C | 7500.000000000001 | 12990.380000000001 | 20000.000000000000 |

Apex displacement, m:

| DOF | Computed value | Reference / criterion |
|---|---:|---|
| ux | 2.2879666386182327e-11 | 0; absolute tolerance 1e-9 m |
| uy | 0 | 0; absolute tolerance 1e-9 m |
| uz | -3.9062498284025022e-4 | -3.90625e-4 m |

Automatic rotational restraints: nodes 1, 2, 3, and 4 each have `rx`, `ry`, and `rz` automatically restrained (12 rotational DOFs total). This is separate from the 9 user-imposed translational support restraints.

### 5.3 Equilibrium

| Direction | Residual (N) |
|---|---:|
| X | 1.8189894035458565e-12 |
| Y | 0 |
| Z | 0 |

The equilibrium tolerance in `docs/BENCHMARKS.md` is 1e-9 of the total applied load, with a 1e-6 kN absolute tolerance near zero. The measured residuals are far below the applicable force-balance threshold.

The B4 input coordinate `2.598076` is rounded. Therefore, computed horizontal reactions show a small difference from ideal values derived using the exact equilateral-triangle coordinate. The measured nonzero reaction and member-force differences are within the 1e-6 relative criterion when compared with full-precision analytical references. Compare against unrounded references, not only the three-decimal values printed in the benchmark table.

**B4 status: PASS for the tested model and recorded numerical comparisons.**

## 6. T1–T4 — Stability tests

Five structural stability tests passed: T1, T2, T3, T4 square scaling, and T4 tripod scaling. In addition, nine dedicated eigenvalue-classification boundary tests passed in `tests/test_core_stability_thresholds.py`.

| Test | Model / configuration | Computed result | Test status |
|---|---|---|---|
| T1 | Four-node square without diagonal; `uz` restrained at all nodes; nodes 1 and 2 also restrained in `ux`, `uy` | 1 zero-energy mode; participants nodes 3 and 4 | PASS |
| T2 | Same square with diagonal member 1–3 | 0 zero-energy modes; conclusion STABLE | PASS |
| T3 | B4 tripod with three pinned base nodes | 0 zero-energy modes | PASS |
| T4 | T1 with all member areas scaled by 1000 | Same zero-mode count and soft-mode count as baseline | PASS |
| T4 | T3 with all member areas scaled by 1000 | Same classifications and zero-mode count as baseline | PASS |

T1 participation values: node 3 = 0.7071067811865475; node 4 = 0.7071067811865475; pinned nodes 1 and 2 = 0.

The T2 diagonal member definition was corrected to `Member(5, 1, 3, ...)`, connecting existing nodes 1 and 3.

**T1–T4 status: PASS for the tested definitions and assumptions.**

## 7. Tokyo Tower stability diagnostic

### 7.1 Model / DOF accounting

| Item | Computed value |
|---|---:|
| Nodes | 505 |
| Members | 1941 |
| Support locations | 16 |
| Nominal DOFs | 3030 |
| User-restrained translations | 48 |
| Automatically restrained rotations | 1515 |
| Free translational DOFs | 1467 |

The pinned translational supports were applied in memory to base nodes 1–16. Diagnostic material and section placeholders were E = 200 GPa and A = 0.01 m².

### 7.2 Computed stability findings

| Diagnostic item | Computed result |
|---|---:|
| Direct zero-stiffness directions | 16 |
| Zero-energy modes | 72 |
| Soft modes | 0 |
| Unresolved modes | 0 |
| Negative modes | 0 |
| Nodes with fewer than 3 members | 4 |
| Largest zero-mode eigenvalue | 1.895930696408751e-15 |
| Smallest eigenvalue above zero | 4.996994687707701e-05 |
| Spectral gap | 4.996994687518108e-05 |
| Overall diagnostic conclusion | **UNSTABLE** |

The 16 direct zero-stiffness directions were:

- `uz` at nodes 353, 354, 355, 356, 373, 374, 375, and 376.
- `ux` and `uy` at nodes 502, 503, 504, and 505.

The four nodes with fewer than three connected members were 502, 503, 504, and 505.

The diagnostic reported 65 participating nodes using the full zero-mode subspace and the 5% participation threshold. The node IDs were 353–356, 373–376, 445–488, and 493–505.

The 72 zero-energy modes include the 16 directly identified zero-stiffness directions. The remaining modes are additional zero-energy combinations in the free-translational stiffness matrix; they should not be interpreted as 56 separate defective members or nodes.

The diagnostic applies Jacobi scaling to the free-translational stiffness block and uses NumPy eigenvalue routines. No artificial members, springs, supports, or stiffness were added to force a stable result.

**Tower test status: PASS as a diagnostic computation and regression test. Structural diagnostic conclusion: UNSTABLE under the stated conceptual-model assumptions.**

## 8. Restoration and file preservation

The missing `run_stability_diagnostic()` implementation was recovered from Git checkpoint `014480c`. The restored function was adapted to preserve and use the current `_dof_global_to_node_id()` helper rather than assuming sequential node IDs. The diagnostic's eigenvalue solver reporting was changed to identify NumPy's `eigvalsh()` / `eigh()` routines rather than incorrectly reporting `own_lu` for eigenanalysis.

Verification performed:

- `py_compile core/stability.py`: passed.
- Import of `run_stability_diagnostic`: passed.
- T1 targeted test: passed.
- T1–T4 test module and tower diagnostic: 6 passed.
- Complete test suite: 89 passed, 0 failed, in 7.31 seconds.

Pre-restoration backup: `C:\Users\Camille\Downloads\a_d1a_backup\stability.py_before_restore_20261121_225036.bak`.

Earlier full source checkpoint archive (created before this report update): `C:\Users\Camille\Downloads\A-D1a_full_checkpoint_20261121_235716.zip` (Git metadata and Python environments excluded).

Additional test-file backups were created before the T2, T4, tripod-scaling, and tower-assertion edits.

## 9. Git and evidence status

At the latest read-only audit:

- Current branch: `solver`.
- HEAD and remote baseline: `9536692` (`feat: add validated analysis options and LC1-only API`).
- `git status --short` listed the A-D1a implementation files, tests, report, evidence, and backup files as untracked. No tracked-file modifications were listed.
- `git diff --check` produced no output.
- `git diff --stat` was empty because the A-D1a files are untracked; this does not mean those files are absent or reviewed by Git's tracked-file diff.
- No files were staged, committed, pushed, or moved to another branch.

Evidence files saved under `docs/A-D1a_Evidence/`:

- `B0_B4_numerical_evidence.txt`
- `full_test_suite.txt`
- `full_test_suite_after_lu_fix.txt`
- `full_test_suite_after_tiny_pivot_fix.txt`
- `full_test_suite_after_threshold_tests.txt`
- `tower_stability_diagnostic.txt`

The latest full-suite log records 89 passed tests in 7.31 seconds.

## 10. Outstanding items and limitations

1. No Cholesky implementation was found in `core` or `tests`; the LU-versus-Cholesky comparison in `docs/BENCHMARKS.md` was not performed.
2. The separate 3000 × 3000 SPD performance target was not run.
3. Tiny-pivot warnings are now reported from `lu_solve()` using a scale-aware heuristic. This is not a condition-number estimate or proof of singularity; condition-number estimation and stronger near-singularity characterization remain outstanding.
4. Instructor approval of the benchmark tolerances is marked pending in `docs/BENCHMARKS.md`.
5. Tower material and area values are diagnostic placeholders; final material and section assignments are not established.
6. The tower dataset is conceptual rather than as-built or analysis-ready.
7. The current Git audit showed the new source/test files as untracked. They need an intentional file-by-file preservation and staging decision before a formal commit.
8. This checkpoint validates a 3D truss solver. It does not validate 3D frame elements, production section assignment, self-weight / gravity load analysis, or full commercial-software capabilities.

## 11. Overall conclusion

**Overall status: VALIDATED WITH LIMITATIONS.**

The current implementation passed all 89 recorded project tests, including the latest LU input-validation, tiny-pivot warning, and eigenvalue-classification boundary tests. The B0 LU comparisons and 1467 × 1467 representative performance test passed their recorded numerical criteria. The B4 tripod benchmark passed the solver tests and the measured numerical checks. T1–T4 passed their current test definitions, and the Tokyo Tower stability diagnostic executed with the expected DOF accounting and identified an **UNSTABLE** conceptual truss model under placeholder assumptions.

The outstanding Cholesky comparison, 3000 × 3000 performance target, condition-number estimation and stronger near-singularity characterization, instructor tolerance approval, final tower section/material assignments, and Git preservation decision remain open. These limitations must remain visible in any handoff or submission.

**End of A-D1a Checkpoint 1a report.**
