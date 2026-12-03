# Open Items and Decision Register

**Updated:** 24 November 2026  
**Purpose:** Single action list for finishing the project without weakening validation or changing the original Tower baseline.

## Priority 0 — preserve validity

| Item | Owner | Status | Closure evidence |
|---|---|---|---|
| Preserve the original 505-node/1,941-member model | Christine + Nicah | CONTINUOUS | Source hash/backup and no unreviewed modifications. |
| Keep D8 interim HOLD and Tower result UNSTABLE | Both | OPEN | Jointly signed D8 decision after evidence review. |
| Do not publish trusted Tower LC1 | Both | BLOCKED | D8 closure plus approved support, properties and load basis plus passing required validation. |
| Preserve branch/worktree and untracked work | Each owner | REQUIRED | `git status -sb`, branch and commit record; exact-path review only. |

## Priority 1 — core numerical acceptance (Christine / Track A)

1. B1 simply supported beam, meshes 1/2/4/8/16: UDL fixed-end actions, reactions, midspan station shear/moment, deflection and rotation.
2. B2a cantilever tip point load: reactions, fixed-end moment, tip displacement and rotation.
3. B2b cantilever full-length UDL: reactions, fixed-end moment, tip displacement and rotation.
4. B3 portal frame: sway, rotations, member end moments, shear and reactions.
5. Compare to unchanged benchmark references; record absolute and relative errors and exact tolerances. Do not tune expected references to match results.
6. B0: add/run LU-versus-Cholesky comparison for the 50 × 50 SPD case. Keep the 3,000 × 3,000 target OPEN unless run or formally scoped out. Preserve the recorded 1,467 × 1,467 result separately.
7. Confirm invalid geometry, missing supports, singular/mechanism, load checks, unit invariance, rotation invariance, superposition, and sensitivity requirements in the N1–N14 register.

## Priority 1 — GUI acceptance (Nicah / Track B)

- Analyze invokes only the public `core.api.analyze()` path and only advertises implemented cases.
- Show a persistent MOCK indicator whenever `results.is_mock` is true.
- Any model/A0/load edit marks prior results stale; stale results must not appear current.
- Only successful Analyze clears stale status.
- On `AnalysisError`, show message/details and clear/disable prior result tables/deformed shape.
- Display units and only fields actually present in `AnalysisResults`.
- Demonstrate save/reopen, edit, rerun and result refresh manually and with pytest-qt tests.
- Complete reliable CSV and PNG exports from the same identified model/run. Do not show mock/synthetic results as real Tower results.

## Priority 1 — Tower data and D8 (Nicah extracts; both review)

- Extract every `PLATFORM` member incident to nodes 353–356 and 373–376 from authoritative `members.csv`.
- Extract every member incident to nodes 501–505, including `ANTENNA_MAST` and `ANTENNA_TRANSITION`.
- Each record: member ID, group, i-node, j-node, both endpoint coordinates, member length and orientation.
- Jointly inspect exact connectivity, geometry and evidence. Record rejected alternatives and rationale.
- Do not infer members by ID ranges; do not alter the original baseline.
- A stable provisional copy alone does not close D8.

## Priority 1 — engineering basis and instructor decisions (Both)

Obtain readable authoritative source pages or explicit instructor-approved scope changes for:

- NSCP strength, allowable-stress and special-seismic load combinations;
- wind design provisions and exposure/pressure/coefficient inputs;
- dead/live/occupancy requirements including Table 103-1;
- procedure applicability for a 333 m non-building tower;
- seismic site, importance, near-source and accidental-torsion decisions;
- acceptability of the conceptual visually inferred geometry for the project bonus;
- approval of benchmark tolerances and actual submission deadline.

Do not guess code factors or borrow an unstated code edition.

## Priority 2 — documentation and submission package

- Keep `docs/VALIDATION.md` current with full test logs, benchmark table, limitations and test environment.
- Merge the supplied assumptions update into `docs/ASSUMPTIONS.md` after comparing the existing file.
- Complete `docs/DATA_AUDIT.md` with all 13 group counts/lengths, node-Z levels, support IDs/statuses, visual-only entities and connectivity checks.
- Update `docs/REQUIREMENTS.md` only where direct evidence supports PASS.
- Complete README, install/user manual, contributions record (including code reuse/revision note), demo script and a fresh-install check.
- Calculation PDF, vector drawing sheets and A1 poster must use one valid, identified run. If real Tower results remain blocked, present only clearly watermarked synthetic/mock/diagnostic material and disclose the limitation.
- Prepare defense talking points: solver scope, B4, B0, D8, assumptions, missing code basis and what is not claimed.

## Instructor message topics (record answers in project docs)

1. Current submission deadline.
2. Whether conceptual/visually inferred geometry is acceptable and how it must be qualified.
3. Whether proposed B1/B2/B4 and B3 tolerances are approved.
4. Acceptable seismic procedure/scope for the 333 m non-building tower and site assumptions.
5. Approved alternative or scope reduction if NSCP wind/dead/live/combinations source pages are unavailable.
6. Whether frame B1–B3 benchmark capability with an all-truss Tower baseline is acceptable (Revision 2 currently says yes).
