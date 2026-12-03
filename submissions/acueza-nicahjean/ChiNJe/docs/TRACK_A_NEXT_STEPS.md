# Track A — Prioritized Next Steps

## Operating rule

Preserve the existing working solver and evidence. Work in small increments, with a focused test after each code change and a full `pytest tests` regression run at each milestone. Do not use Cline. Do not change or clean Git state without explicit approval.

## Priority 0 — Protect the current baseline

- [x] Mixed truss/frame solver exists and passes its tests.
- [x] B1–B4 benchmark coverage passes in the current test suite.
- [x] Solver-to-results adapter passes tests.
- [x] Real `analyze()` passes configured B4 benchmark tests.
- [x] `analyze_mock()` is separate and labeled.
- [x] Temporary GUI verifies real-analysis blocking and explicit mock display.
- [x] Latest reported full test suite: 164 passed.
- [ ] Record the current Git status and preserve the working tree; do not commit or alter untracked evidence without explicit permission.

## Priority 1 — Model/property input audit

Create a read-only audit of the imported tower model. Report:

- source node/member/support counts and duplicate IDs;
- missing member endpoint references and zero/invalid member lengths;
- member group counts and groups not represented in `GROUP_RATIOS`;
- section/material assignment counts, including `UNASSIGNED`;
- section and material database contents;
- support restraint/status counts, especially `TBD`;
- model classification and analysis-readiness metadata.

This audit is not a stability diagnostic or an engineering approval. It must not modify source CSVs or promote the model to analysis-ready.

## Priority 2 — Material and section property resolver

Before implementation, inspect the current `_validate_member_properties()` and `_assemble()` paths in `core/structure_solver.py`, plus `core.elements.Truss3D` and `core.frame3d.Frame3D` constructors.

Then agree a mapping for:

- material: elastic modulus, Poisson ratio, density, yield strength;
- section: area, bending inertia about local y/z, torsion constant;
- member: section/material IDs and element type.

Important unresolved design point: `core.model.Section` currently exposes a single `moment_of_inertia`, whereas a general 3D frame may need distinct `Iy` and `Iz`. Do not silently assume they are equal for arbitrary sections. A circular hollow section may be symmetric, but the database/schema should explicitly encode that assumption or store both properties.

The current mixed solver accepts `per_member_E` and `per_member_A`, but its frame properties `G`, `Iy`, `Iz`, and `J` are uniform arguments. Decide whether to implement validated per-member frame arrays or explicitly restrict the first property-assignment milestone to truss members and uniform frame sections.

Acceptance tests should cover:

- complete assignment for every member;
- unknown section/material references;
- missing/non-finite/non-positive properties;
- mismatch between member array order and model member order;
- distinct material properties per member;
- frame-specific inertia/torsion requirements;
- unchanged benchmark results when equivalent properties are assigned.

## Priority 3 — B0 numerical solver closure

Review `docs/BENCHMARKS.md` against existing tests and mark each criterion as passed, pending or not applicable. In particular, check whether the agreed scope still requires:

- LU versus Cholesky comparison at n=50;
- n=3000 performance test;
- an explicit near-singular / tiny-pivot policy and documented thresholds.

Do not add a heavy benchmark to every normal unit-test run. Separate optional performance benchmarks from fast regression tests if appropriate.

## Priority 4 — D8 decision remains separate

- Preserve the original tower FEM baseline.
- Retain independent incidence and geometry verification evidence.
- Do not insert members, springs, supports or restraints to force stability.
- Wait for Nicah's response and the joint technical decision; do not send another message unless requested.
- Keep the tower blocked until geometry, support assumptions, member properties and the D8 findings are accepted.

## Priority 5 — Track B integration

Provide Nicah with `TRACK_A_TO_TRACK_B_API_HANDOFF.md`. Keep the public API signature stable. The full GUI, 3D viewport, editors, dashboard and export/report presentation stay with Track B. Track A should supply stable model-analysis behavior, validation evidence, warnings and result fields.

## Definition of a trusted tower result

A real solver result alone is insufficient. A trusted tower result requires approved geometry and connectivity, approved support conditions, defensible material/section assignments, an accepted stability assessment, validated loading and equilibrium checks, and a documented joint decision on the remaining D8 issues. Until then, results from the actual tower must not be presented as validated engineering results.
