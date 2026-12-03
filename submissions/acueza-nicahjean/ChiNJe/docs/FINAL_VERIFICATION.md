# Tokyo Tower Solver — Stage 5 Final Verification

**Report date:** December 3, 2026
**Verification stage:** Stage 5 — Final Verification and Documentation

## 1. Executive Summary

This report summarizes the current GUI implementation, available test
evidence, and remaining engineering and submission limitations. Test
counts reported by the operator are distinguished from results
independently observed in this review.

The GUI supports model viewing, analysis workflows, result tables,
exports, and six independently controlled visualization layers. This
does not establish that the conceptual Tokyo Tower model is suitable for
trusted structural analysis. The D8 decision remains **INTERIM HOLD —
AGREED IN PRINCIPLE; technical investigation remains open**, and the
current conceptual Tower model's stability diagnostic remains
**UNSTABLE** under its documented assumptions.

## 2. Repository and Verification Scope

Repository metadata in the previous version of this document (branch,
commit, and working-tree statements dated November 22, 2026) is a
historical snapshot and has not been rechecked for this report.

No Git operations were performed as part of this verification report.
The current report does not make claims about branch state, commit
contents, or whether the working tree is clean.

## 3. Automated Test Results

### Results previously reported by the operator

The operator previously reported the following results. They were not
independently verified in the current review:

| Test run | Previously reported result | Verification status |
|---|---:|---|
| Focused GUI tests (`tests/test_gui.py`, `tests/test_gui_viewport.py`) | 135 passed | Operator-reported; not independently verified in this review |
| Full regression suite | 432 passed in 41.06 seconds | Operator-reported; not independently verified in this review |

### Results independently observed in an earlier session

- Full suite: **430 passed in 55.47 seconds**, exit code 0. This run
  preceded the later portal stale-result tests, so it does not verify
  the final 432-test suite.
- A focused GUI invocation previously terminated with Windows native
  exit code `-1073740791` (`0xC0000409`) and did not produce a pytest
  summary. It is not counted as a pass.
- A later focused invocation was interrupted and did not provide a
  complete result.

The operator-reported 135/432 results and the earlier independently
observed 430-pass result are separate evidence. The earlier full-suite
run does not substitute for verification of later test changes.

The project has previously documented that setting
`QT_QPA_PLATFORM=offscreen` can avoid pytest-qt Windows event-processing
crashes. The native crash cause has not been conclusively diagnosed.

## 4. GUI Features and Visualization

The GUI provides model selection and loading, analysis and demo
workflows, results tables, export controls, camera controls, and a
resizable dark engineering workspace.

The viewport has six persistent visibility controls:

1. **Nodes**
2. **Members**
3. **Node Displacements**
4. **Support Reactions**
5. **Member Axial Forces**
6. **Loads**

Each layer can be toggled independently; Show All and Hide All operate
on all six controls. PyVistaQt and PyQtGraph rendering paths provide
layer-specific geometry and visibility. Contextual legends and
unavailable-data messages indicate what is shown and which data is not
available. Node markers use a larger, high-contrast color in both
rendering backends.

Visualization safeguards exclude MOCK, stale, mismatched, or incomplete
result data from engineering-result overlays. Axial-force coloring uses
the existing signed result convention (positive tension, negative
compression, exact zero neutral); the GUI does not infer a varying
along-member force diagram from unequal end values. Displacement and
vector glyph sizes are display-scaled and identified as visual scaling.

The Loads layer uses only the configured portal benchmark nodal input
available to the GUI. Distributed member-load and self-weight vectors
are not presented as available visualization data where those details
are not retained.

## 5. Portal Load Changes and Stale Results

After portal analysis results exist, changing the portal lateral-load
input marks the matching result stale, updates the result status, and
displays the existing stale-results warning. Stale displacement,
reaction, and axial-force overlays are withheld. Existing stale-export
confirmation remains in effect.

Rerunning the portal analysis produces a fresh result and clears the
stale state. The original Tower analysis and result workflows are
separate from this controlled portal benchmark.

## 6. MOCK Results and Result Safeguards

MOCK results remain explicitly identified as **MOCK RESULTS, NOT A REAL
ANALYSIS**. Their warning banner is red with white text, and the existing
disclaimer wording is preserved. MOCK values must not be represented as
verified structural results or used for design, verification, or
certification.

Stale results retain their warning and export confirmation. Failed or
mismatched viewport synchronization clears result presentation and
marks model-dependent visualization unavailable. These safeguards
describe application behavior; they do not validate structural
engineering results.

## 7. Manual GUI Verification and Stability

The previous November 22, 2026 report recorded operator-reported checks
for startup, camera controls, reload, window resizing, and shutdown.
Those historical observations do not verify the current implementation.
No recorded evidence in this review establishes completion of manual
checks after the latest GUI changes.

Current manual verification remains outstanding for:

- Launching the application with the installed PyVistaQt backend.
- Confirming PyQtGraph fallback behavior where applicable.
- Checking all six layer controls, simultaneous visibility, and
  Show All/Hide All in the rendered viewport.
- Changing portal load after analysis, confirming the stale warning and
  hidden result overlays, then rerunning and confirming fresh results.
- Confirming MOCK warning visibility and disclaimer wording.
- Checking model switching, viewport synchronization failure display,
  exports, resize behavior, and normal shutdown.

The recurring focused-test native Windows crash remains an unresolved
stability issue. No claim is made here that it has been fixed.

## 8. Engineering Limitations and D8 Decision

The D8 decision status is **INTERIM HOLD — AGREED IN PRINCIPLE;
technical investigation remains open.** It requires preserving the
original conceptual Tower baseline, retaining the current `UNSTABLE`
diagnostic conclusion, and blocking trusted real Tower LC1 results
while the model representation and required engineering inputs remain
unresolved.

The model is conceptual and visually inferred, **not as-built**. The
existing project status records unassigned Tower member sections and
materials, unresolved source support restraints, and an unapproved load
basis. D8 member-level investigation and joint review remain pending.

No real Tokyo Tower structural analysis is claimed to have passed.
Visualization, mock results, controlled benchmark output, and a passing
software test suite do not establish the safety or adequacy of the
actual Tower.

Outstanding technical validation includes:

1. Approved member properties and cross-sectional areas.
2. Verified material properties.
3. Verified support conditions and restraints.
4. Approved applied loads and load combinations.
5. Completion of required frame benchmarks B1–B3 and open B0 comparison
   work, using unchanged reference values and tolerances.
6. Equilibrium, stability, and validation evidence appropriate to the
   declared model and analysis scope.
7. Joint closure of D8 before any trusted Tower LC1 results are
   considered.

## 9. Final Submission Checklist

- [ ] Attach the focused GUI and full-suite logs supporting the
  operator-reported 135-pass and 432-pass results.
- [ ] Resolve or document the recurring Windows native Qt/pytest crash.
- [ ] Complete manual GUI verification after the latest GUI changes and
  retain reviewable evidence.
- [ ] Verify all six visualization layers and portal stale/rerun
  behavior in the actual application.
- [ ] Preserve the red MOCK warning and its explicit disclaimer in any
  screenshots, demos, or reports containing mock results.
- [ ] Keep stale-result export confirmation and identify stale exports.
- [ ] Complete B1–B3 benchmark validation and open B0 work without
  changing references or tolerances.
- [ ] Complete D8 investigations and joint review; maintain the
  **INTERIM HOLD — AGREED IN PRINCIPLE; technical investigation remains
  open** until formally closed.
- [ ] Obtain approved Tower properties, support conditions, and load
  basis before claiming trusted Tower analysis.
- [ ] Complete installation/user documentation, contribution record,
  fresh-install verification, and the demo/rehearsal checks.
- [ ] Ensure reports and exports come from one identified, valid run and
  disclose any mock, synthetic, diagnostic, or provisional content.

## 10. Final Assessment

The GUI includes the six visualization layers, portal load stale-result
handling, and explicit MOCK/stale safeguards. Focused GUI results
(135 passed) and full regression results (432 passed in 41.06 seconds)
were previously reported by the operator but were not independently
verified in this review. An earlier full-suite run independently
observed 430 passes before the later stale-result tests; a focused GUI
run has also encountered a native Windows crash.

The software verification status does not establish real Tokyo Tower
structural analysis validity. The Tower remains conceptual and subject
to the D8 interim hold and unresolved engineering inputs. Final
submission should wait for the checklist items above to be completed
and reviewed.

---

End of Stage 5 verification report.
