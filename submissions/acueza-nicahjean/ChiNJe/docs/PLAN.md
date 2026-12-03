# 7-Day Build Plan

Project: Tokyo Tower solver, Python + PyQt6, built by Cline, checked by the pair.
The instructor's PPT shows a 6-week plan. This plan compresses it to about 7 days.

## 1. How we work

| Role | Person A | Person B |
|---|---|---|
| Main job | Runs Cline phases, reviews code | Tests by hand, GUI checks, docs |
| Also | Commits, keeps `memory-bank/` current | NSCP extraction, `ASSUMPTIONS.md`, `CONTRIBUTIONS.md` |

Both members must understand every phase (defense rule X6).

**Loop for every phase**

1. Paste the phase prompt into Cline (Plan mode).
2. Read Cline's plan. Fix it before approving.
3. Act mode. Cline writes tests first, then code.
4. Run `pytest` yourself. Check the gate.
5. Test the GUI by hand (from Day 1 on).
6. Cross-check any numeric result with a second AI or hand calculation.
7. Commit. Update `memory-bank/progress.md`.

**Do not start the next phase until the gate is passed.**

## 2. Overview

| Day | Phase | Gate (must be true) |
|---|---|---|
| D1 | Scaffold, data import, data audit, empty window | App opens, tower loads, `DATA_AUDIT.md` written, JSON round-trip works |
| D2 | Core solver + benchmarks B1-B4 | All B1-B4 tests pass within tolerance |
| D3 | Model checks, loads, cases, combinations, envelopes | Equilibrium test passes for every case, invalid-model tests pass |
| D4 | Wind, seismic, tower analysis, drift, base shear | Tower runs end to end, `CODE_BASIS.md` has no unflagged guesses |
| D5 | PyQt6 GUI: editor, loads, run, results, views | Edit a load, rerun, results update, stale banner works |
| D6 | Exports: calc PDF, drawings, CSV, poster | All exports come from one run and agree with the GUI |
| D7 | Verification, manuals, rehearsal | Fresh install works, benchmark reproduced, demo rehearsed |

## 3. Phase prompts for Cline

Paste each one at the start of a new Cline task. Replace nothing unless it says so.

### D1: Scaffold, import, audit

```
Read .clinerules/rules.md, docs/REQUIREMENTS.md, docs/PLAN.md and docs/ASSUMPTIONS.md.
Goal for this task (Phase D1): project scaffold, data import and data audit. NO solver yet.

1. Plan first. List steps and files. Wait for my approval.
2. Create the folder structure from rules.md, requirements.txt (pinned versions),
   .gitignore, and a README with install steps.
3. Read data/raw/tokyo_tower/README first, then model_metadata.json, then inspect
   nodes, members, supports, visual_context, validation.json and model_3d.dxf.
   The tables may be .csv or .xlsx: support both. Known so far: 505 nodes, 1941 members,
   16 support nodes, units m, Z up, section_id and material_id are UNASSIGNED,
   support restraint is TBD, geometry is conceptual (not as-built, not analysis ready).
4. Write docs/DATA_AUDIT.md: counts of nodes/members/supports, units, coordinate
   ranges, sections and materials found (or missing), duplicate or disconnected nodes,
   zero-length members, support nodes and their Z, decorative items. Also list:
   - every distinct member `group` with its member count and total length
   - every distinct node `geometry_status`
   - every distinct node Z value (level candidates) with node counts, and which
     Z values match the 150 m main deck, 250 m top deck and 333 m top
   - which nodes/members belong to the antenna mast and the deck boxes
   - Maxwell count: 3 x nodes vs members + support restraints (pinned baseline)
   - whether visual_context items share node IDs with the FEM nodes
   Do NOT invent missing values. List them as "MISSING".
5. Write core/model.py (dataclasses: Node, Member, Section, Material, Support, Model)
   with save/load to JSON, and core/importer.py to build a Model from data/raw.
6. Write tests: import works, counts match the audit, JSON round-trip is identical.
7. Create a minimal PyQt6 main window that loads the imported model and shows
   node and member counts. Verify the pyvistaqt install; if it fails, report it
   and propose the fallback.
8. Update memory-bank/, commit.
Report: audit summary, test output, what I must check by hand.
```

### D2: Core solver and benchmarks

```
Phase D2: core solver. Read docs/BENCHMARKS.md carefully first.

1. Plan first. Wait for approval.
2. Write the tests FIRST for benchmarks B0 (linear algebra), B1 (simply supported beam),
   B2 (cantilever), B3 (portal frame), B4 (3D tripod truss). Use the exact values and
   tolerances in BENCHMARKS.md. Do not change expected values.
3. Implement core/linalg.py: our own LU with partial pivoting (vectorized numpy,
   no triple Python loops), forward/back substitution, pivot and condition warnings.
4. Implement core/elements.py: truss3d (6x6 local, 3D transformation) and frame3d
   (12x12 Euler-Bernoulli, with end releases by static condensation), local axes
   from a reference vector.
5. Implement core/solver.py: assemble global K (6 DOF/node), auto-restrain rotations of
   truss-only nodes, partition free/fixed DOFs, solve, compute reactions and
   member-end forces. Report singular/unstable models with a clear error.
5b. Implement core/stability.py: a mechanism diagnostic for the reduced stiffness matrix
   (tiny pivots, and for diagnostics only a numpy eigenvalue check of the smallest
   eigenvalues). It must list the nodes involved in each zero-energy mode.
   Run it on the Tokyo Tower model with pinned supports at all 16 base nodes and
   report the result. Do NOT add members, springs or fudge stiffness to fix a
   mechanism. Report it to me and wait for my decision.
6. Run all tests. Show the output with computed vs reference values and errors.
7. Update memory-bank/, commit.
```

### D3: Checks, loads, combinations

```
Phase D3: model checks, loads, cases, combinations, envelopes, equilibrium.

1. Plan first. Wait for approval.
2. core/checks.py: duplicate nodes, disconnected nodes, zero-length members, invalid
   properties (E, A, I, J <= 0), unsupported/under-restrained models, stale-results flag.
   Tests for each (see BENCHMARKS.md section N).
3. core/loads.py: self-weight (from density x modeled volume, no double counting),
   superimposed dead, live, point/line/area loads with units and direction, tributary
   area transfer to nodes and members, member loads with fixed-end actions.
4. core/combos.py: separate basic load cases from combinations. Load the combination
   list from a data file I will fill from NSCP (docs/code/). If the file is missing,
   stop and ask. Envelopes (max/min) with governing combination ID, member and location.
5. Global equilibrium check for every case about a declared reference point, with
   a relative error report.
6. Tests: equilibrium, superposition, unit invariance, rotation invariance (BENCHMARKS N).
7. Update memory-bank/, commit.
```

### D4: Wind, seismic, tower analysis

```
Phase D4: NSCP wind and seismic, tower analysis, drift.
Use ONLY formulas and tables found in docs/code/. Never use values from memory.

1. Plan first. List every NSCP formula you will implement, with its source section.
   Wait for my approval.
2. codes/wind.py: site inputs, exposure, coefficients for open/trussed structures,
   pressures by height zone, loaded areas, resultant force, applied to nodes.
3. codes/seismic.py: seismic weight from the model, period, base shear, distribution
   with height, directional/torsional effects where the code requires them.
4. Define the tower "levels" from docs/ASSUMPTIONS.md. Compute level displacement,
   inter-level displacement, drift ratio, level shear, base shear, overturning moment.
5. Run the full tower model for all cases and combinations. Show reactions, equilibrium
   error, max displacement, governing combination.
6. Anything unverified: mark TODO: VERIFY AGAINST NSCP 2015, list in docs/CODE_BASIS.md.
7. Tests for the code modules, using the hand checks in docs/CODE_BASIS.md section 7.
   Do not implement wind until docs/code/ has readable wind pages and CODE_BASIS.md
   section 8 is filled in. Do not guess load combination factors.
8. Update memory-bank/, commit.
```

### D5: PyQt6 GUI

```
Phase D5: complete the PyQt6 GUI. GUI code stays in gui/. No solver logic in gui/.

1. Plan first. Wait for approval.
2. Tabs or docks: Model editor (QTableView for nodes, members, sections, materials,
   supports), Loads (cases, loads, combinations), Analysis (run button, warnings),
   Results (reactions, member forces, displacements, drift, envelopes), Views.
3. Views: pyvistaqt 3D view (rotate, pan, zoom), architectural vs structural toggle,
   visibility controls, deformed shape, member-force coloring. matplotlib embedded
   for axial/shear/moment diagrams.
4. Stale-results banner after any edit. Edit a load, rerun, results update.
5. Save/open model buttons. Units shown in all headers.
6. pytest-qt smoke tests (offscreen) and screenshots saved to output/screens/.
7. Update memory-bank/, commit. List the exact manual checks I must do.
```

### D6: Exports

```
Phase D6: exports. All exports must read the same current run, never cached data.

1. Plan first. Wait for approval.
2. reports/calc_report.py: calculation PDF following REQUIREMENTS.md section 10 (P1-P5).
   Include warnings, limits, validation evidence, unverified code items.
3. reports/drawings.py: vector PDF drawing set (plans, elevations, a section, grid
   bubbles, levels, dimensions, member IDs, title block, sheet numbers, scale).
4. reports/csv_export.py: nodes, members, reactions, displacements, member forces, envelopes.
5. reports/poster.py: A1 landscape PDF and high-resolution PNG (see section 13).
6. GUI buttons for each export. File names include project, run ID and date.
7. Tests: files exist, PDFs are vector (no embedded raster for drawings), values in the
   PDF equal values in the CSV.
8. Update memory-bank/, commit.
```

### D7: Verification and submission

```
Phase D7: verification and packaging.

1. Plan first. Wait for approval.
2. Run all tests on a fresh virtual environment from requirements.txt. Fix install problems.
3. Write the validation report (benchmarks B1-B4 and checks N): computed vs reference,
   absolute and relative errors, tolerances, justification.
4. Finish README (install, run), docs/MANUAL.md (user manual with screenshots),
   and check docs/CONTRIBUTIONS.md exists.
5. Add a one-command script to regenerate all exports and rerun one benchmark.
6. Walk through REQUIREMENTS.md and report which boxes are NOT ticked and why.
7. Commit and tag v1.0.
```

## 4. Manual checks (you, every phase)

| Phase | Check by hand |
|---|---|
| D2 | Re-derive one benchmark on paper. Compare with the test output. |
| D3 | Apply a simple load, confirm reactions add up. |
| D4 | Check one wind pressure and the base shear against a hand calculation. |
| D5 | Click through every tab. Edit, rerun, look for stale banner. |
| D6 | Open each PDF. Check units, scale, title block, numbers match the GUI. |
| D7 | Install on a clean machine. Run the demo as if defending. |

## 5. Risks

| Risk | What to do |
|---|---|
| pyvistaqt will not install or crashes | Use the `pyqtgraph.opengl` or matplotlib 3D fallback |
| Dataset has no sections, materials or loads | Fill in `ASSUMPTIONS.md` yourselves. Do not let Cline guess. |
| NSCP does not cover lattice towers directly | Flag it, state the assumption, mark VERIFY |
| Cline changes tests to pass | Reject the change. Reread rule 5 in `rules.md`. |
| Falling behind | Use the cut order in `REQUIREMENTS.md` section 15 |
| Solver too slow | Check that LU is vectorized and only free DOFs are solved |
