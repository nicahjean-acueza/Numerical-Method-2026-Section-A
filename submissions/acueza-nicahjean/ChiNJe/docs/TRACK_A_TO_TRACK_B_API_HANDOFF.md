# Track A → Track B API Handoff

**Purpose:** Integration contract for Nicah's PyQt6 application.  
**Status:** Current tested backend contract; confirm against the current branch before integrating.

## Ownership

- **Track A:** model-analysis logic, solver, loading, stability diagnostics, public API, shared result definitions and numerical validation.
- **Track B:** PyQt6 GUI, model viewport, input controls, result presentation, export/report workflow and user interaction.
- **Shared:** model data structure, API contract, results contract, assumptions, warning presentation and integration tests.

The temporary GUI in the Track A checkout is an integration harness. It is not a replacement for Nicah's application.

## Public API

```python
from core.api import analyze, analyze_mock

results = analyze(model, case_id="LC1", options=None)
demo_results = analyze_mock(model, case_id="LC1", options=None)
```

The real analysis signature is frozen as:

```python
analyze(model, case_id="LC1", options=None)
```

`analyze()` must never return mock values. If a model is not eligible or the solver fails, it raises `core.errors.AnalysisError` (or a meaningful analysis exception handled by the caller).

`analyze_mock()` is strictly for demonstration / UI testing. Its result carries `MOCK RESULTS, NOT A REAL ANALYSIS`, `is_mock == True`, and `solver_used == "MOCK"`.

**GUI rule:** Never fall back from `analyze()` to `analyze_mock()` automatically. A real-analysis failure must clear or mark stale any previous results and display the error. The demo action must be explicit and visibly labeled MOCK.

## Current real-analysis scope

The current tested real API path is limited to **LC1 — self-weight in global -Z**, using:

- the mixed `core.structure_solver.solve_structure()` solver;
- provisional group-based section areas from `core.loading.build_self_weight_loads()`;
- explicitly configured support DOFs;
- explicit readiness metadata;
- no currently assigned section/material records.

The API does not yet translate `Model.sections` and `Model.materials` into per-member properties. It rejects assigned section/material IDs rather than silently ignoring them. The current frame solver accepts uniform `G`, `Iy`, `Iz`, and `J`; per-member frame stiffness-property support is not yet established.

## Readiness metadata expected by current real API

For a controlled benchmark model, the metadata shape is:

```python
model.metadata = {
    "classification": "CONTROLLED_BENCHMARK_MODEL",
    "analysis_readiness": "READY_FOR_LINEAR_STATIC",
    "analysis_config": {
        "section_area_source": "PROVISIONAL_GROUP_RATIOS",
        "E": 200e9,
        "density": 7850.0,
        "gravity": 9.815,
        "poisson_ratio": 0.30,
        "fixed_dofs": {
            1: ["ux", "uy", "uz"],
            2: ["ux", "uy", "uz"],
            3: ["ux", "uy", "uz"],
        },
    },
}
```

Optional `member_types` maps member IDs to `truss3d` or `frame3d`. For frame members, positive uniform `G`, `Iy`, `Iz`, and `J` are also required. Do not add a readiness flag to the actual Tokyo Tower source model to bypass its classification or D8 hold.

The current real API also checks that configured support node IDs match the model support node IDs and that restraint labels are not `TBD`, empty or `UNASSIGNED`.

## AnalysisResults contract

Internal units: **N, m, Pa, radians** (`units == "N,m,Pa"`).

| Field | Meaning |
|---|---|
| `run_id`, `case_id` | Run identification and load case |
| `nodes` | Map of node ID to `NodeResult`: `ux`, `uy`, `uz` in m; `rx`, `ry`, `rz` in rad |
| `reactions` | Map of restrained node ID to `ReactionResult`: `fx`, `fy`, `fz` in N; `mx`, `my`, `mz` in N·m |
| `members` | Map of member ID to `MemberResult`: `axial_i`, `axial_j` in N, using the solver's tension-positive convention for the scalar axial-force result |
| `member_types` | Member ID → `truss3d` or `frame3d` |
| `member_end_actions` | Frame member local end actions at `i` and `j`, each a six-component vector `[N, Vy, Vz, T, My, Mz]` in the element's local convention; consult the frame element documentation before labeling directions in the UI |
| `max_displacement`, `max_node_id` | Largest translational displacement magnitude in m and its node |
| `equilibrium_error` | Relative global force/moment resultant error calculated by the adapter |
| `auto_restrained_dofs` | Rotations automatically restrained at truss-only nodes; not physical user supports |
| `total_member_weight`, `total_applied_gravity`, `load_check_error` | LC1 weight accounting, N and relative error |
| `warnings` | Assumptions, provisional inputs and solver warnings |
| `stale` | Whether displayed results are stale relative to current model inputs |
| `solver_used` | Actual solver label; mock results use `MOCK` |
| `options_used` | Resolved group-area options |

Not every field is meaningful for every model or solver type. A missing value must not be invented or represented as a verified zero.

## GUI integration recommendations

1. Build/edit a `core.model.Model` (or convert the GUI state to that model).
2. Call `analyze(model, case_id, options)` on an explicit user action.
3. Catch analysis exceptions and show a clear error; do not show prior results as current.
4. On success, present units, solver identity, warnings and all applicable results.
5. Make automatically restrained rotations visibly distinct from user-defined supports.
6. Display frame end actions only with the correct local-axis/sign convention.
7. Keep `analyze_mock()` behind a separate demo/test action; use a prominent mock warning.
8. Notify Track A before requiring shared result-contract changes. Add optional fields only; do not rename or repurpose current fields without agreement.

## Current known limitations

- Real API supports LC1 only.
- Group-ratio member areas are provisional.
- `Model.sections` and `Model.materials` are not yet consumed by the API.
- Full Tokyo Tower is not analysis-ready and remains blocked.
- D8 remains INTERIM HOLD.
- No wind/seismic cases, combinations, code checks or capacity checks are exposed by this API yet.
