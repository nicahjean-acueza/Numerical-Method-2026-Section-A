# Benchmarks and Validation Checks

Reference values are **hand-calculated, independent of the solver**.
Cline must **never edit these values** to make a test pass.
Verify them yourselves (see section 8) before relying on them for the defense.

## 0. Conventions used by all benchmarks

| Item | Setting |
|---|---|
| Global axes | Right-handed, X right, Y into the page, **Z up**. Gravity = -Z. |
| Material | E = 200 GPa = 200e9 Pa, G = E / (2(1 + 0.3)), steel |
| Theory | Euler-Bernoulli beams (no shear deformation). Small displacements. Linear. |
| Internal units | N, m, Pa. Tables below use kN, m, mm for readability. |
| Moment sign in tests | Compare **absolute values** unless a sign convention is stated in `ASSUMPTIONS.md`. |
| Section used (B1-B3) | I = 8.0e-5 m4 for bending in the XZ plane, so **EI = 16,000 kN.m2** |
| Extra frame properties | Iy = Iz = 8.0e-5 m4, J = 1.0e-4 m4, A = 0.05 m2 (needed by the 3D element, not part of the hand result) |

## 1. Tolerances

| Quantity | Relative tolerance | Absolute tolerance (when reference is near 0) |
|---|---|---|
| B0 linear algebra | 1e-10 | 1e-12 |
| B1, B2, B4 (exact closed form) | 1e-6 | displacement 1e-9 m, force 1e-6 kN |
| B3 portal frame | 1e-3 | displacement 1e-7 m, force 1e-4 kN |
| Equilibrium (sum of forces/moments) | 1e-9 of total applied | 1e-6 kN |

**Why:** B1, B2 and B4 are exact for the stiffness method, so only round-off remains (about 1e-12). B3 uses a hand solution that neglects axial deformation. The solver includes it, but with A = 0.05 m2 the effect is about 0.04%, so 0.1% is a safe, justified limit. **Instructor approval of these tolerances is required** (requirement V3). Status: agreed by the pair, instructor approval pending.

## 2. B0: Linear algebra self-test (`core/linalg.py`)

- Solve a random symmetric positive-definite system (n = 50, fixed seed) with our LU and Cholesky.
- Compare with `numpy.linalg.solve`: relative difference < 1e-10.
- Residual: ||K u - F|| / ||F|| < 1e-10.
- Singular matrix (two equal rows) must raise a clear error, not return numbers.
- Performance: 3000 x 3000 SPD system solves in a few seconds.

## 3. B1: Simply supported beam, uniform load

| Input | Value |
|---|---|
| Span L | 6.0 m, along X |
| Load w | 10 kN/m, downward (-Z), over the full span |
| EI | 16,000 kN.m2 |
| Supports | Left: ux, uy, uz, rx fixed. Right: uy, uz fixed. (rx at left stops torsion mechanism.) |
| Mesh | Run with 1, 2, 4, 8 and 16 elements. Results must be the same. |

| Result | Hand formula | Value |
|---|---|---|
| Reactions (each end) | wL/2 | **30.000 kN** upward |
| Max moment (midspan) | wL^2/8 | **45.000 kN.m** |
| Shear at left / right end | +/- wL/2 | **30.000 / -30.000 kN** |
| Shear at x | 30 - 10x | zero at x = 3.0 m |
| Max deflection (midspan) | 5wL^4 / (384 EI) | **10.547 mm** downward (0.0105469 m) |
| End rotation | wL^3 / (24 EI) | **0.005625 rad** |

Notes:
- Distributed load must create **fixed-end actions**. If the solver only lumps loads to nodes, the moments will be wrong. This test catches that.
- Moment at midspan must be read from member forces and station values, not only from nodes.

## 4. B2: Cantilever

| Input | Value |
|---|---|
| Length L | 4.0 m, along X |
| Support | Fully fixed at x = 0 (all 6 DOF) |
| EI | 16,000 kN.m2 |

**B2a: Tip point load P = 20 kN downward (-Z) at x = 4**

| Result | Hand formula | Value |
|---|---|---|
| Vertical reaction | P | **20.000 kN** upward |
| Fixed-end moment | PL | **80.000 kN.m** |
| Tip deflection | PL^3 / (3 EI) | **26.667 mm** downward |
| Tip rotation | PL^2 / (2 EI) | **0.010000 rad** |

**B2b: Uniform load w = 10 kN/m downward over full length**

| Result | Hand formula | Value |
|---|---|---|
| Vertical reaction | wL | **40.000 kN** |
| Fixed-end moment | wL^2/2 | **80.000 kN.m** |
| Tip deflection | wL^4 / (8 EI) | **20.000 mm** downward |

## 5. B3: Portal frame, lateral load

| Input | Value |
|---|---|
| Column height h | 4.0 m (columns along Z) |
| Beam span L | 6.0 m (along X) |
| Nodes | A (0,0,0), B (0,0,4), C (6,0,4), D (6,0,0) |
| Members | Columns A-B and D-C, beam B-C. All same E and I, EI = 16,000 kN.m2 |
| Supports | A and D fully fixed (all 6 DOF) |
| Load | H = 20 kN in +X at joint B |

Hand method: slope-deflection, antisymmetric sway (theta_B = theta_C), axial and shear deformation neglected.

Equations (psi = sway / h):
- Joint B: M_BA + M_BC = 0 gives theta = 0.75 psi
- Shear: M_AB + M_BA = H h / 2 = 40 kN.m (sign per convention)

| Result | Value |
|---|---|
| Sway of beam level (ux at B and C) | **5.333 mm** in +X |
| Joint rotation at B and C | **0.001000 rad** (magnitude, same direction at both) |
| Column base moment (A and D) | **24.000 kN.m** |
| Column top moment (at B and C) | **16.000 kN.m** |
| Beam end moments (both ends) | **16.000 kN.m** (same sense at both ends, double curvature) |
| Beam shear | **5.333 kN** |
| Horizontal reaction at each base | **10.000 kN** (opposing H) |
| Vertical reactions | **+/- 5.333 kN** (left base pulled down, right base pushed up) |

Independent checks that must hold:
- Joint B: column top moment equals beam end moment (16 = 16).
- Beam shear = (16 + 16) / 6 = 5.333 kN = vertical reaction.
- Global moment about A: H h = 80 = 2(24) + 5.333 x 6.

## 6. B4: 3D tripod truss (tests 3D transformations and truss-only nodes)

| Input | Value |
|---|---|
| Nodes | A (3, 0, 0), B (-1.5, 2.598076, 0), C (-1.5, -2.598076, 0), D apex (0, 0, 4) |
| Members | D-A, D-B, D-C, each 5.000 m long |
| Section | `truss3d`, A = 0.002 m2, E = 200 GPa, so EA = 400,000 kN |
| Supports | A, B, C: ux, uy, uz fixed (pinned) |
| Load | P = 60 kN downward (-Z) at D |

| Result | Value |
|---|---|
| Axial force in each member | **25.000 kN compression** |
| Vertical reaction at A, B, C | **20.000 kN** upward each |
| Horizontal reaction at A | **15.000 kN** toward the axis: (-15.000, 0, 0) |
| Horizontal reaction at B | (+7.500, -12.990, 0) kN |
| Horizontal reaction at C | (+7.500, +12.990, 0) kN |
| Apex displacement uz | **-0.390625 mm** (1/153,600 m x 60: stiffness 3EA/L x (h/L)^2 = 153,600 kN/m) |
| Apex ux, uy | **0** (absolute tolerance 1e-9 m) |

Must also show: rotational DOFs at nodes D, A, B, C were **auto-restrained** and reported.

## 7. N: Model checks and invariance tests (no hand number needed)

| ID | Test | Pass condition |
|---|---|---|
| N1 | Global equilibrium, every load case | Sum of loads + reactions = 0 within tolerance |
| N2 | No supports | Clear "unstable model" error, no results |
| N3 | Mechanism (for example beam with only 2 restraints) | Warning or error naming the unrestrained DOF |
| N4 | Duplicate node, disconnected node, zero-length member, E/A/I <= 0 | Each detected with a specific message |
| N5 | Edit any node, member or load | Results flagged stale until rerun |
| N6 | Refinement: B1 with 1, 2, 4, 8, 16 elements | Same node results and moments within 1e-6 |
| N7 | Superposition: result(A + B) vs result(A) + result(B) | Equal within 1e-9 relative |
| N8 | Unit invariance: B2a in N-mm and in kN-m inputs | Identical results after conversion |
| N9 | Rotation invariance: rotate B4 by 37 degrees about Z | Same member forces and reaction magnitudes; displacements rotate with it |
| N10 | Tower: apply 1 kN horizontal at the top | Sum of reactions equals 1 kN, equilibrium error < 1e-9 |
| N11 | Tower: gravity only | Total vertical reaction equals total weight (self-weight + added loads) |
| N12 | Tower, if the model is symmetric about X and Y | Sway under +X and +Y loads equal within 1e-6 |
| N13 | Mechanism diagnostic on a known mechanism (planar square truss with no diagonal) | Zero-energy mode found and the involved nodes listed |
| N14 | Tower with pinned supports at all 16 base nodes | Diagnostic result reported: stable, or list of mechanism nodes |

## 8. How to verify these references independently

- Redo B1, B2 and B4 on paper. They take under 10 minutes each.
- For B3, check with moment distribution or slope-deflection by hand, or with a free tool such as a second structural program, if your instructor allows it.
- Compare the solver's table (computed vs reference, absolute and relative error) in the validation report.
- Any mismatch beyond tolerance is a **solver bug first**, a reference error second. Recheck both.
- If you change a benchmark input (L, w, EI), recompute every value above.
