# Benchmark Error Report

> Benchmark error report. Tolerances are the ones used in `tests/test_frame3d_benchmarks.py` and are PROPOSED, not instructor-approved. These benchmarks validate the solver on idealized structures only. They do not validate the Tokyo Tower model.

**Generated:** 2026-11-29 16:08 by `scripts/benchmark_report.py`
**Rows:** 80  |  **PASS:** 80  |  **FAIL:** 0

Units: SI (m, N, N m, rad). E = 200 GPa, I = 8.0e-5 m4, A = 0.05 m2, J = 1.0e-4 m4.

Pass rule (same as `pytest.approx`): the absolute error must not exceed the larger of (relative tolerance x |reference|) and the absolute tolerance. Where the reference is zero, only the absolute tolerance applies. Where marked, magnitudes are compared because the sign convention differs.

| Benchmark | Case | Quantity | Reference | Computed | Abs error | Rel error | Tolerance | Criterion | Result |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| B1 | 1 element(s) | Left vertical reaction (N) | 30000 | 30000 | 0.000e+00 | 0.000e+00 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 1 element(s) | Right vertical reaction (N) | 30000 | 30000 | 0.000e+00 | 0.000e+00 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 1 element(s) | Midspan deflection (m) | -0.010546875 | -0.010546875 | 0.000e+00 | 0.000e+00 | 1.055e-08 | larger of rel 1e-06 and abs 1e-09 | PASS |
| B1 | 1 element(s) | Midspan bending moment (N m) | 45000 | 45000 | 0.000e+00 | 0.000e+00 | 4.500e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 1 element(s) | Midspan shear (N) | 0 | 0 | 0.000e+00 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 1 element(s) | Left end rotation (rad) | 0.005625 | 0.005625 | 0.000e+00 | 0.000e+00 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 1 element(s) | Right end rotation (rad) | 0.005625 | -0.005625 | 0.000e+00 | 0.000e+00 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 1 element(s) | Total applied vertical load (N) | -60000 | -60000 | 0.000e+00 | 0.000e+00 | 6.000e-08 | rel 1e-12 or abs 1e-12 (pytest default) | PASS |
| B1 | 1 element(s) | Vertical equilibrium residual (N) | 0 | 0 | 0.000e+00 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 2 element(s) | Left vertical reaction (N) | 30000 | 30000 | 3.638e-12 | 1.213e-16 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 2 element(s) | Right vertical reaction (N) | 30000 | 30000 | 7.276e-12 | 2.425e-16 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 2 element(s) | Midspan deflection (m) | -0.010546875 | -0.010546875 | 1.735e-18 | 1.645e-16 | 1.055e-08 | larger of rel 1e-06 and abs 1e-09 | PASS |
| B1 | 2 element(s) | Midspan bending moment (N m) | 45000 | 45000 | 1.455e-11 | 3.234e-16 | 4.500e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 2 element(s) | Midspan shear (N) | 0 | -3.637978807e-12 | 3.638e-12 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 2 element(s) | Left end rotation (rad) | 0.005625 | 0.005625 | 0.000e+00 | 0.000e+00 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 2 element(s) | Right end rotation (rad) | 0.005625 | -0.005625 | 0.000e+00 | 0.000e+00 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 2 element(s) | Total applied vertical load (N) | -60000 | -60000 | 0.000e+00 | 0.000e+00 | 6.000e-08 | rel 1e-12 or abs 1e-12 (pytest default) | PASS |
| B1 | 2 element(s) | Vertical equilibrium residual (N) | 0 | -1.455191523e-11 | 1.455e-11 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 4 element(s) | Left vertical reaction (N) | 30000 | 30000 | 5.821e-11 | 1.940e-15 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 4 element(s) | Right vertical reaction (N) | 30000 | 30000 | 8.731e-11 | 2.910e-15 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 4 element(s) | Midspan deflection (m) | -0.010546875 | -0.010546875 | 4.337e-17 | 4.112e-15 | 1.055e-08 | larger of rel 1e-06 and abs 1e-09 | PASS |
| B1 | 4 element(s) | Midspan bending moment (N m) | 45000 | 45000 | 1.455e-10 | 3.234e-15 | 4.500e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 4 element(s) | Midspan shear (N) | 0 | -5.820766091e-11 | 5.821e-11 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 4 element(s) | Left end rotation (rad) | 0.005625 | 0.005625 | 2.082e-17 | 3.701e-15 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 4 element(s) | Right end rotation (rad) | 0.005625 | -0.005625 | 2.082e-17 | 3.701e-15 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 4 element(s) | Total applied vertical load (N) | -60000 | -60000 | 0.000e+00 | 0.000e+00 | 6.000e-08 | rel 1e-12 or abs 1e-12 (pytest default) | PASS |
| B1 | 4 element(s) | Vertical equilibrium residual (N) | 0 | -1.455191523e-10 | 1.455e-10 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 8 element(s) | Left vertical reaction (N) | 30000 | 30000 | 6.985e-10 | 2.328e-14 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 8 element(s) | Right vertical reaction (N) | 30000 | 30000 | 4.657e-10 | 1.552e-14 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 8 element(s) | Midspan deflection (m) | -0.010546875 | -0.010546875 | 2.585e-16 | 2.451e-14 | 1.055e-08 | larger of rel 1e-06 and abs 1e-09 | PASS |
| B1 | 8 element(s) | Midspan bending moment (N m) | 45000 | 45000 | 1.397e-09 | 3.104e-14 | 4.500e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 8 element(s) | Midspan shear (N) | 0 | 0 | 0.000e+00 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 8 element(s) | Left end rotation (rad) | 0.005625 | 0.005625 | 1.440e-16 | 2.560e-14 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 8 element(s) | Right end rotation (rad) | 0.005625 | -0.005625 | 1.188e-16 | 2.113e-14 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 8 element(s) | Total applied vertical load (N) | -60000 | -60000 | 0.000e+00 | 0.000e+00 | 6.000e-08 | rel 1e-12 or abs 1e-12 (pytest default) | PASS |
| B1 | 8 element(s) | Vertical equilibrium residual (N) | 0 | 1.164153218e-09 | 1.164e-09 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 16 element(s) | Left vertical reaction (N) | 30000 | 30000 | 4.657e-09 | 1.552e-13 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 16 element(s) | Right vertical reaction (N) | 30000 | 30000 | 2.794e-09 | 9.313e-14 | 3.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B1 | 16 element(s) | Midspan deflection (m) | -0.010546875 | -0.010546875 | 8.899e-16 | 8.438e-14 | 1.055e-08 | larger of rel 1e-06 and abs 1e-09 | PASS |
| B1 | 16 element(s) | Midspan bending moment (N m) | 45000 | 45000 | 2.794e-09 | 6.209e-14 | 4.500e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 16 element(s) | Midspan shear (N) | 0 | 0 | 0.000e+00 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B1 | 16 element(s) | Left end rotation (rad) | 0.005625 | 0.005625 | 5.404e-16 | 9.607e-14 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 16 element(s) | Right end rotation (rad) | 0.005625 | -0.005625 | 5.386e-16 | 9.576e-14 | 5.625e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B1 | 16 element(s) | Total applied vertical load (N) | -60000 | -60000 | 0.000e+00 | 0.000e+00 | 6.000e-08 | rel 1e-12 or abs 1e-12 (pytest default) | PASS |
| B1 | 16 element(s) | Vertical equilibrium residual (N) | 0 | -1.862645149e-09 | 1.863e-09 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B2a | tip load 20 kN | Vertical reaction (N) | 20000 | 20000 | 7.276e-12 | 3.638e-16 | 2.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B2a | tip load 20 kN | Fixed-root moment (N m) | 80000 | -80000 | 1.455e-11 | 1.819e-16 | 8.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B2a | tip load 20 kN | Tip deflection (m) | -0.02666666667 | -0.02666666667 | 6.939e-18 | 2.602e-16 | 2.667e-08 | larger of rel 1e-06 and abs 1e-09 | PASS |
| B2a | tip load 20 kN | Tip rotation (rad) | 0.01 | 0.01 | 1.735e-18 | 1.735e-16 | 1.000e-08 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B2a | tip load 20 kN | Vertical equilibrium residual (N) | 0 | 7.275957614e-12 | 7.276e-12 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B2a | tip load 20 kN | Root member end moment (N m) | 80000 | -80000 | 1.455e-11 | 1.819e-16 | 8.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B2b | UDL 10 kN/m | Vertical reaction (N) | 40000 | 40000 | 0.000e+00 | 0.000e+00 | 4.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) | PASS |
| B2b | UDL 10 kN/m | Fixed-root moment (N m) | 80000 | -80000 | 1.455e-11 | 1.819e-16 | 8.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B2b | UDL 10 kN/m | Tip deflection (m) | -0.02 | -0.02 | 0.000e+00 | 0.000e+00 | 2.000e-08 | larger of rel 1e-06 and abs 1e-09 | PASS |
| B2b | UDL 10 kN/m | Tip rotation (rad) | 0.006666666667 | 0.006666666667 | 8.674e-19 | 1.301e-16 | 6.667e-09 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B2b | UDL 10 kN/m | Total applied vertical load (N) | -40000 | -40000 | 0.000e+00 | 0.000e+00 | 4.000e-08 | rel 1e-12 or abs 1e-12 (pytest default) | PASS |
| B2b | UDL 10 kN/m | Vertical equilibrium residual (N) | 0 | 0 | 0.000e+00 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B2b | UDL 10 kN/m | Root member end moment (N m) | 80000 | -80000 | 1.455e-11 | 1.819e-16 | 8.000e-02 | rel 1e-06 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B3 | 20 kN at joint B | Joint B ux (m) | 0.005337469769 | 0.005337469769 | 1.756e-15 | 3.291e-13 | 5.337e-12 | larger of rel 1e-09 and abs 1e-12 | PASS |
| B3 | 20 kN at joint B | Joint B uz (m) | 2.133029969e-06 | 2.133029969e-06 | 1.060e-18 | 4.968e-13 | 1.000e-12 | larger of rel 1e-09 and abs 1e-12 | PASS |
| B3 | 20 kN at joint B | Joint B ry (rad) | 0.001001412226 | 0.001001412226 | 4.050e-15 | 4.045e-12 | 1.001e-12 | larger of rel 1e-09 and abs 1e-12 | PASS |
| B3 | 20 kN at joint B | Joint C ux (m) | 0.00533147213 | 0.00533147213 | 1.889e-15 | 3.543e-13 | 5.331e-12 | larger of rel 1e-09 and abs 1e-12 | PASS |
| B3 | 20 kN at joint B | Joint C uz (m) | -2.133029969e-06 | -2.133029969e-06 | 1.060e-18 | 4.970e-13 | 1.000e-12 | larger of rel 1e-09 and abs 1e-12 | PASS |
| B3 | 20 kN at joint B | Joint C ry (rad) | 0.0009997253901 | 0.0009997253901 | 4.508e-16 | 4.509e-13 | 1.000e-12 | larger of rel 1e-09 and abs 1e-12 | PASS |
| B3 | 20 kN at joint B | Support A Fx (N) | -10003.93595 | -10003.93595 | 4.275e-10 | 4.273e-14 | 1.000e-05 | rel 1e-09 or abs 1e-12 (pytest default) | PASS |
| B3 | 20 kN at joint B | Support A Fz (N) | -5332.574923 | -5332.574923 | 3.511e-10 | 6.583e-14 | 5.333e-06 | rel 1e-09 or abs 1e-12 (pytest default) | PASS |
| B3 | 20 kN at joint B | Support A My (N m) | -24013.5208 | -24013.5208 | 5.093e-11 | 2.121e-15 | 2.401e-05 | rel 1e-09 or abs 1e-12 (pytest default) | PASS |
| B3 | 20 kN at joint B | Support D Fx (N) | -9996.06405 | -9996.06405 | 3.729e-10 | 3.730e-14 | 9.996e-06 | rel 1e-09 or abs 1e-12 (pytest default) | PASS |
| B3 | 20 kN at joint B | Support D Fz (N) | 5332.574923 | 5332.574923 | 3.502e-10 | 6.566e-14 | 5.333e-06 | rel 1e-09 or abs 1e-12 (pytest default) | PASS |
| B3 | 20 kN at joint B | Support D My (N m) | -23991.02966 | -23991.02966 | 5.821e-11 | 2.426e-15 | 2.399e-05 | rel 1e-09 or abs 1e-12 (pytest default) | PASS |
| B3 | 20 kN at joint B | Column A-B base moment (N m) | 24000 | -24013.5208 | 1.352e+01 | 5.634e-04 | 2.400e+01 | rel 0.001 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B3 | 20 kN at joint B | Column D-C base moment (N m) | 24000 | -23991.02966 | 8.970e+00 | 3.738e-04 | 2.400e+01 | rel 0.001 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B3 | 20 kN at joint B | Column A-B top moment (N m) | 16000 | -16002.223 | 2.223e+00 | 1.389e-04 | 1.600e+01 | rel 0.001 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B3 | 20 kN at joint B | Column D-C top moment (N m) | 16000 | -15993.22654 | 6.773e+00 | 4.233e-04 | 1.600e+01 | rel 0.001 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B3 | 20 kN at joint B | Beam B-C end moment at B (N m) | 16000 | 16002.223 | 2.223e+00 | 1.389e-04 | 1.600e+01 | rel 0.001 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B3 | 20 kN at joint B | Beam B-C end moment at C (N m) | 16000 | 15993.22654 | 6.773e+00 | 4.233e-04 | 1.600e+01 | rel 0.001 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B3 | 20 kN at joint B | Beam B-C shear (N) | 5333 | -5332.574923 | 4.251e-01 | 7.971e-05 | 5.333e+00 | rel 0.001 or abs 1e-12 (pytest default) (magnitude compared) | PASS |
| B3 | 20 kN at joint B | Horizontal equilibrium residual (N) | 0 | 5.456968211e-11 | 5.457e-11 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B3 | 20 kN at joint B | Vertical equilibrium residual (N) | 0 | 9.094947018e-13 | 9.095e-13 | n/a | 1.000e-06 | abs 1e-06 | PASS |
| B3 | 20 kN at joint B | Moment equilibrium residual about Y (N m) | 0 | 2.182787284e-10 | 2.183e-10 | n/a | 1.000e-06 | abs 1e-06 | PASS |

## Reference basis

- B1: closed-form simply supported beam with UDL (5wL^4/384EI, wL^2/8, wL^3/24EI, wL/2).
- B2a and B2b: closed-form cantilever results (PL^3/3EI, PL, PL^2/2EI, and wL^4/8EI, wL^2/2, wL^3/6EI).
- B3: separate 2D finite-axial reference (`tests/verify_b3_2d_reference.py`), plus hand moment values with a 1e-3 tolerance. Both models share the same idealized assumptions.

## Limitations

- Passing these benchmarks does not establish that the Tokyo Tower model is valid.
- Tolerances are proposed and still need instructor approval.
- Euler-Bernoulli frame elements; no shear deformation.

## Reproduce

```powershell
.\.venv312\Scripts\python.exe -m scripts.benchmark_report
```
