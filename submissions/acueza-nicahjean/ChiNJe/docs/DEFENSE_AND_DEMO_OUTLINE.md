# Project Defense and Demonstration Outline

**Prepared:** 24 November 2026  
**Purpose:** A truthful demonstration sequence that can be used while the full Tower analysis remains blocked.

## 1. Suggested demonstration sequence

1. **Introduce the model.** Show the conceptual Tower geometry and report 505 nodes, 1,941 members, 16 conceptual support locations and 13 member groups. State that the geometry is visually inferred and not as-built.
2. **Explain the solver formulation.** Describe the 3D truss direct-stiffness method, global stiffness assembly, boundary-condition handling, solution, reactions and axial member-force recovery. Explain that truss-only rotations are numerically inactive DOFs, not physical rotational fixity.
3. **Demonstrate validated benchmark capability.** Run the B4 tripod truss benchmark and show its reference comparison/equilibrium evidence. Do not imply B4 validates a full tower.
4. **Show frame capability separately.** Demonstrate the synthetic assigned frame cantilever only if it is available in the current application/test harness. Explain that the required B1–B3 benchmark acceptance is still pending.
5. **Show property resolution.** Use a synthetic model with explicit section/material assignments. Explain per-member E/A/density and, for frames, G/Iy/Iz/J. State that the original Tower itself still has unassigned source properties.
6. **Show the Tower readiness audit.** Explain the distinction between geometry/connectivity PASS and structural analysis readiness BLOCKED.
7. **Show the D8 diagnostic.** Report `UNSTABLE` under the stated diagnostic assumptions. Explain that the antenna/platform evidence is under review and the baseline has not been modified to force stability.
8. **Show test evidence.** Report the full suite: 197 passed in 12.56 s with `QT_QPA_PLATFORM=offscreen`; compile check exit code 0. Explain that tests establish only their tested scope.
9. **Close with limitations and next work.** Identify B1–B3, production properties/supports, code/load basis, GUI acceptance and final output generation as outstanding.

## 2. Suggested narration

> Our project implements a 3D structural-analysis solver using the direct stiffness method. The current validated foundation includes the 3D truss formulation, linear algebra, stability diagnostics, a tripod benchmark, and a mixed truss/frame analysis path tested on synthetic ready models. The full automated test suite currently reports 197 passing tests. For the Tokyo Tower dataset, geometry/connectivity checks pass, but the model is conceptual and not as-built. Source material and section assignments are unassigned, support restraint descriptions are TBD, and the stability diagnostic reports UNSTABLE under the declared assumptions. We therefore preserve the original model and do not present trusted real Tower LC1 results. Our remaining work is the independent frame benchmarks, evidence-based D8 review, approved properties and loads, complete GUI acceptance, and consistent final outputs.

## 3. What not to claim

- Do not call the Tower stable or analysis-ready.
- Do not call the Tower's assumed pinned restraints source-confirmed.
- Do not present A0, group ratios, E, density or D/t as as-built/verified Tower properties.
- Do not claim B1–B3 passed before numerical comparisons against the unchanged references.
- Do not equate 197 passing tests with full rubric completion.
- Do not claim NSCP code compliance, wind/seismic design, capacity checks or D/C ratios.
- Do not describe the D8 reruns as independent implementations; the packages share an investigation script.
