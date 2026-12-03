# Assumptions (v0.2)

Status tags: **GIVEN** (from the dataset), **DECIDED** (agreed by the pair), **PROPOSED** (our baseline, change if you disagree), **OPEN** (decision needed before it is used).
Cline must not invent values. Anything tagged OPEN stops the task that needs it.

## 1. Purpose and honesty statement (print on every report page and the poster)

- The dataset is **conceptual geometry, NOT as-built, NOT analysis ready** (model_metadata.json).
- Widths, arches, platform thicknesses and bracing are visually inferred. No member survey.
- Results demonstrate our solver on a Tokyo Tower-like model. They are **not the real structure's response**.
- Connectivity PASS does not prove stability or adequacy (dataset README).

## 2. Model scope

| Item | Value | Tag |
|---|---|---|
| Analysis | 3D, linear static, small displacements | PROPOSED |
| Element type | `truss3d` (pin-jointed) for all structural members | DECIDED |
| Fallback | `frame3d` for specific groups only if the stability diagnostic shows mechanisms and we decide so | OPEN |
| Nodes / members | 505 nodes, 1941 members, 1 connected component | GIVEN |
| DOF | 505 x 6 = 3030 total. Truss-only nodes auto-restrain rotations, leaving 1515 active. | derived |
| Height | 333 m. Main deck 150 m. Top deck 250 m. | GIVEN |
| Footprint | X, Y from -40 m to +40 m at Z = 0 | GIVEN |
| Units | Coordinates in m, Z above ground (matches our Z-up axes) | GIVEN |

## 3. Supports

| Item | Value | Tag |
|---|---|---|
| Support nodes | 16 nodes at Z = 0 (four per leg) | GIVEN |
| Restraint in data | `TBD` for every support | GIVEN |
| Baseline | **Pinned**: ux, uy, uz restrained at all 16, rotations auto-restrained | DECIDED |
| Foundation flexibility | None (rigid footings) | DECIDED |

## 4. Stability

- Maxwell count (pinned baseline): 3 x 505 = 1515 vs members + restraints = 1941 + 48 = 1989. The necessary condition holds. It does **not** prove stability.
- Crossed X-braces are connected only where they share a node ID. A crossing without a shared node is not a joint.
- A mechanism diagnostic must run before any result is trusted (D2, tests N13 and N14).
- If mechanisms are found, we decide together: add frame stiffness to chosen groups, or remove the unstable part from the structural model. Cline must not patch it silently.

## 5. Material

| Property | Value | Tag |
|---|---|---|
| Material | Structural steel | DECIDED |
| E | 200 GPa | DECIDED |
| Poisson's ratio | 0.30 | DECIDED |
| G | E / (2(1 + 0.30)) = 76.9 GPa | derived |
| Density | 7850 kg/m3 | DECIDED |
| Yield or design strengths | Not used (no member design, no D/C ratios) | GIVEN by scope |

## 6. Sections

| Item | Value | Tag |
|---|---|---|
| Data | `section_id` = UNASSIGNED for all members | GIVEN |
| Baseline shape | Circular hollow section (CHS) per member group (sizes still OPEN, see table below) | DECIDED |
| Why CHS | One diameter D gives area A and the projected width for wind | rationale |

Fill this table **after the D1 audit** lists the member groups.

| Member group | Count | Total length (m) | D (mm) | t (mm) | A (m2) | Tag |
|---|---|---|---|---|---|---|
| LEG_RING | from audit | from audit | TBD | TBD | TBD | OPEN |
| (other groups from audit) | | | TBD | TBD | TBD | OPEN |

Rules for choosing sizes:
- Legs largest, horizontal tiers medium, bracing smallest.
- Check the total modeled steel weight against the tower's published structural steel weight. Get that number from the source the dataset cites (Tokyo Tower official site), not from memory.
- Document the reason for every size here.

## 7. Loads

| Load | Basis | Tag |
|---|---|---|
| Self-weight | density x A x L per member, gravity -Z, no double counting | PROPOSED |
| Platform and deck weight | Decks and boxed observatory are outlines only. Add as lumped superimposed dead loads at deck nodes. Values needed. | OPEN |
| Antenna mast | In FEM or visual only: from audit. If visual only, add its weight as a lump at the top node. | OPEN |
| Live load (observation decks) | From NSCP occupancy table in `docs/code/`, over the deck outline area, as area loads transferred to deck nodes | OPEN |
| Wind and seismic | NSCP 2015 from `docs/code/` only, details in `docs/CODE_BASIS.md`. Seismic inputs proposed there. Wind is OPEN until the wind pages are readable. Tokyo is in Japan, so state clearly that NSCP is applied as a teaching exercise. | Seismic PROPOSED, wind OPEN |
| Wind projected area | Member D x length per height tier, solidity ratio per tier | PROPOSED |
| Seismic weight | Total self-weight plus lumped dead loads, lumped at nodes by tributary length | PROPOSED |

## 8. Levels, displacement and drift

| Item | Value | Tag |
|---|---|---|
| Levels | Base (0 m), main deck (150 m), top deck (250 m), top (333 m), plus intermediate tiers from the audit's distinct Z values | PROPOSED |
| Diaphragms | None. Tower tiers are not rigid floors. | PROPOSED |
| Level displacement | Average of node displacements at that Z (also report the maximum) | PROPOSED |
| Drift ratio | Relative displacement of adjacent levels / vertical distance between them | per PPT |
| Code displacement adjustments and serviceability basis | Delta_M = 0.7 R Delta_S (Eq. 208-21). NSCP drift limits do not apply to non-building structures (208.8.1.5), so drift is reported for information. P-delta check at 0.02 / R. See `docs/CODE_BASIS.md` section 6. | PROPOSED |

## 9. Visual-only items

- Items marked `VISUAL_ONLY_NOT_FEM` (for example the ring at Z = 254 m) and the VISUAL_ONLY DXF layer are used **only** for the architectural view and drawings.
- They carry no stiffness, mass or load, except the lumps defined in section 7.
- The architectural view and structural view must show the same geometry (requirement A1).

## 10. Sign conventions

| Item | Convention |
|---|---|
| Global axes | Right-handed, X, Y horizontal, Z up |
| Gravity | -Z |
| Axial force | Tension positive, compression negative |
| Reactions | Positive along +X, +Y, +Z |
| Displacements | Positive along +X, +Y, +Z |
| Units | Input in m. Internal N, m, Pa. Display kN, m, mm. |

## 11. Known limitations (copy into the report and poster)

- Conceptual geometry, assumed sections and material.
- Pin-jointed idealization. No joint stiffness, no connection design.
- Linear static analysis. No P-delta, no dynamics beyond the code's static procedures.
- No member design. No capacity or D/C ratios.
- NSCP 2015 applied to a Japanese structure as a teaching exercise.
- Rigid supports. No soil-structure interaction.

## 12. Decisions for you and your partner (and the instructor)

| # | Decision | Needed by | Status |
|---|---|---|---|
| 1 | Pinned supports at all 16 base nodes | before D2 | DECIDED |
| 2 | All-truss idealization | before D2 | DECIDED |
| 3 | Member group to CHS size table (section 6) | before D2 | OPEN (needs D1 audit) |
| 4 | Deck weights, antenna weight, deck live load | before D3 | OPEN |
| 5 | NSCP site inputs: seismic proposed in `CODE_BASIS.md` (confirm site, I from Table 103-1). Wind needs the wind pages. | before D4 | PARTLY PROPOSED |
| 6 | Tolerances in `BENCHMARKS.md` section 1 | before D2 | DECIDED by the pair, instructor approval pending |
| 7 | Is a conceptual model acceptable for the +20 bonus? | now | OPEN (ask instructor) |
