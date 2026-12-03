# Requirements Checklist

Source: instructor's PPT "Structural Software Final Project".
Project: **Tokyo Tower** (listed structure, +20 bonus if completed with all requirements met).
Tick the box only when the item works **and** is tested.

**Phase key:** D1 to D7 = day in `PLAN.md`.

## 0. Bonus and rubric

| Item | Detail |
|---|---|
| Bonus | +20 points for completing a structure from the 12 listed. All requirements still apply. |
| Rubric (proposed) | Numerical correctness and validation 30%, Loads and code 20%, Modeling and usability 15%, Results and interpretation 15%, Reports and drawings 10%, Poster, documentation and defense 10% |

## 1. Structural model definition

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | M1 | Declare 2D/3D and frame/truss scope. A 3D render does not establish a 3D solver. | D1 |
| ☐ | M2 | Nodes, coordinates, connectivity, materials, section properties, member IDs | D1 |
| ☐ | M3 | Supports, releases, axes, sign conventions, diaphragm and stiffness assumptions | D1-D2 |
| ☐ | M4 | Save, reopen, edit and reanalyze the model | D1, D5 |
| ☐ | M5 | Declare idealization, load basis and limitations for Tokyo Tower | D1, D7 |

## 2. Supports and model checks

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | C1 | Restraints match explicitly supported degrees of freedom | D2 |
| ☐ | C2 | Member releases and connection idealizations match the model | D2 |
| ☐ | C3 | Detect duplicate or disconnected nodes, zero-length members, invalid properties | D3 |
| ☐ | C4 | Detect instability, singularity, poor conditioning, with useful warnings | D2-D3 |
| ☐ | C5 | Mark previous results stale after any model or load change | D3, D5 |

## 3. Gravity loads and load transfer

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | L1 | Self-weight from density and modeled volume, no double counting | D3 |
| ☐ | L2 | Superimposed dead loads and documented live loads (decks) | D3 |
| ☐ | L3 | Point, line and area loads with magnitude, units and direction | D3 |
| ☐ | L4 | Show tributary areas and how loads transfer to members and joints | D3, D5 |
| ☐ | L5 | Other loads where applicable to the project | D3-D4 |

## 4. Wind and seismic loading

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | W1 | Verify procedure applicability and record project/site inputs | D4 |
| ☐ | W2 | Wind: exposure/enclosure, coefficients, pressures, loaded areas, resultant forces | D4 |
| ☐ | W3 | Seismic: system, seismic weight, period assumptions, base shear, distribution with height | D4 |
| ☐ | W4 | Directional and torsional effects where the adopted procedure requires them | D4 |
| ☐ | W5 | Use instructor-approved NSCP 2015 copy. Flag unverified code items. | D4 |

## 5. Cases, combinations and envelopes

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | K1 | Separate basic load cases from factored combinations | D3 |
| ☐ | K2 | Verified strength and service combinations with explicit factors and directions | D3 |
| ☐ | K3 | Selected-case results plus maximum/minimum envelopes | D3 |
| ☐ | K4 | Keep governing combination ID, member/level and result location | D3 |
| ☐ | K5 | Linear superposition only within supported linear-analysis assumptions | D3 |

## 6. Member forces and diagrams

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | F1 | Axial, shear and bending components supported by the formulation | D2, D5 |
| ☐ | F2 | Torsion where applicable, member-end forces and section forces at stations | D2, D5 |
| ☐ | F3 | Numerical values, peak locations, units, local axes, sign conventions | D5 |
| ☐ | F4 | Joint force balance distinguishes loads, member actions and reactions | D3, D5 |

## 7. Displacement, deflection and drift

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | U1 | Joint translations and rotations where supported | D2 |
| ☐ | U2 | Member deflection and level displacement/sidesway | D4-D5 |
| ☐ | U3 | Inter-level displacement (relative motion of adjacent levels) | D4 |
| ☐ | U4 | Drift ratio = relative displacement / level height | D4 |
| ☐ | U5 | State code-required displacement adjustments and serviceability basis | D4 |

## 8. Response and equilibrium

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | E1 | Level forces, level shear, base shear, overturning moment | D4 |
| ☐ | E2 | Support reactions (forces/moments), axes and load-case IDs | D3 |
| ☐ | E3 | Global force/moment balance about a declared reference point | D3 |
| ☐ | E4 | Consistent local/global transformations in joint and member checks | D2-D3 |
| ☐ | E5 | Define level locations for drift/torsion. Equilibrium alone does not prove accuracy. | D4 |

## 9. Independent solver validation

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | V1 | Three benchmarks: simply supported beam, cantilever, portal frame (`BENCHMARKS.md` B1-B3) | D2 |
| ☐ | V2 | Compare reactions, internal forces, displacement with independent reference values | D2 |
| ☐ | V3 | Report absolute/relative errors with justified, instructor-approved tolerances | D4, D7 |
| ☐ | V4 | Use absolute criteria near zero, and match reference assumptions | D2 |
| ☐ | V5 | Include equilibrium, invalid-model tests and refinement checks | D3 |

## 10. Automatic calculation report (PDF)

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | P1 | Project/model/run identity, units, assumptions, model properties | D6 |
| ☐ | P2 | Load calculations, verified references, cases/combinations, solution method | D6 |
| ☐ | P3 | Reactions, forces, displacement/deflection/drift, governing checks | D6 |
| ☐ | P4 | Validation evidence, warnings, limits, engineering interpretation | D6 |
| ☐ | P5 | Capacity and D/C ratios **only** with a verified member-design module (we have none, so none shown) | D6 |

## 11. Coordinated drawing sheets (vector PDF)

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | G1 | Distinct plans (level/roof), principal elevations, representative section | D6 |
| ☐ | G2 | Grid bubbles, levels, dimensions, member IDs, section-size references | D6 |
| ☐ | G3 | Legends, title blocks, sheet numbering, stated drawing scale | D6 |
| ☐ | G4 | Vector PDFs from the actual model and current analysis run | D6 |
| ☐ | G5 | No construction-ready claims without designed detailing | D6 |

## 12. Architectural and structural views

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | A1 | Show the same project geometry in both presentations | D5 |
| ☐ | A2 | Structural view uses actual section shapes and model members | D5 |
| ☐ | A3 | Rotate, pan, zoom and control element visibility | D5 |
| ☐ | A4 | Identify decorative elements vs analytical stiffness, mass and loading | D5 |

## 13. A1 landscape final poster

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | S1 | A1 landscape PDF and high-resolution PNG | D6 |
| ☐ | S2 | Architectural/structural renders and annotated plan/elevation | D6 |
| ☐ | S3 | Workflow, numerical method, loads, force diagram, deformed shape | D6 |
| ☐ | S4 | Benchmark evidence, findings, supported features, limitations | D6 |
| ☐ | S5 | Title, team members and consistent final-model results | D6 |

## 14. Final submission package

| Done | ID | Requirement | Phase |
|---|---|---|---|
| ☐ | X1 | Runnable software, source, dependencies, saved demonstration model | D7 |
| ☐ | X2 | Calculation PDF, vector drawing-set PDF, A1 poster PDF/PNG, CSV exports | D6-D7 |
| ☐ | X3 | Validation report, manual/install guide, contribution statement | D7 |
| ☐ | X4 | Live demo: open model, change a parameter/load, rerun, show updated results | D5, D7 |
| ☐ | X5 | Regenerate consistent exports, reproduce one benchmark | D7 |
| ☐ | X6 | Each member can explain their own work (defense) | D7 |

## 15. If time runs short (cut order)

Never cut: items in sections 1, 2, 5, 9, and X1 to X5.
Cut first: optional eigenvalue period, extra drawing sheets, poster polish, area loads beyond what the tower needs.
