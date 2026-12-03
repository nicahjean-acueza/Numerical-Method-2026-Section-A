# 3D FRAME MATRIX SOLVER
## Structural Analysis Calculation Report
### Controlled Portal Frame Benchmark

**Project:** 3D Structural Solver – Tokyo Tower Solver Project  
**Analysis case:** B3 – Controlled Portal Frame Demo  
**Software:** 3D Frame Matrix Solver  
**Analysis type:** Linear static structural analysis  
**Prepared by:** Acueza, Nicah Jean & Dacillo, Christine
**Date:** December 03, 2026

---

## 1. PURPOSE AND SCOPE

This report documents the structural analysis procedure, calculation assumptions, benchmark verification, and sample numerical results produced by the 3D Frame Matrix Solver.

The primary calculation example is a controlled three-dimensional portal frame. It is used to demonstrate the solver's ability to assemble structural stiffness, apply external loads, solve nodal displacements, recover support reactions and member forces, and check global equilibrium.

The report also documents the status of the Tokyo Tower model. The Tower geometry is available in the software, but its structural properties and source-verified support conditions remain incomplete. Therefore, the Tower is not treated as an analysis-ready structural model in this report.

### 1.1 Scope of calculations

The report covers:

- Three-dimensional frame element modeling
- Linear static stiffness analysis
- Nodal displacement calculations
- Support reaction recovery
- Member force recovery
- Structural equilibrium checks
- Comparison against benchmark reference results
- Model limitations and analysis readiness

The calculations are intended for academic demonstration and verification. They are not a certified structural design or construction assessment.

---

## 2. SOLVER FORMULATION

### 2.1 Structural analysis method

The solver uses the direct stiffness method for linear static structural analysis.

The structure is represented as interconnected nodes and structural members. Each node has six degrees of freedom:

- Translation in global X: \(u_x\)
- Translation in global Y: \(u_y\)
- Translation in global Z: \(u_z\)
- Rotation about global X: \(r_x\)
- Rotation about global Y: \(r_y\)
- Rotation about global Z: \(r_z\)

The resulting structural system is expressed as:

\[
[K]\{D\}=\{F\}
\]

Where:

- \([K]\) = assembled global structural stiffness matrix
- \(\{D\}\) = global nodal displacement vector
- \(\{F\}\) = global applied load vector

The system is solved after applying the specified boundary conditions.

### 2.2 Element formulation

The solver includes three-dimensional truss and Euler-Bernoulli frame elements.

For the portal frame benchmark, the members are modeled using 3D frame elements. The element stiffness contributions are transformed into the global coordinate system and assembled into the global stiffness matrix.

The analysis uses linear-elastic material behavior and small-displacement assumptions.

### 2.3 Numerical solution

The project implements its own LU-based linear equation solver.

After solving for the nodal displacements, the program recovers support reactions and member end actions. Results are checked through global force and moment equilibrium.

### 2.4 Units

The solver uses SI units internally:

| Quantity | Unit |
|---|---|
| Length | m |
| Force | N |
| Moment | N·m |
| Stress / Elastic modulus | Pa |
| Area | m² |
| Second moment of area | m⁴ |
| Rotation | rad |

---

## 3. MATERIAL AND SECTION PROPERTIES

The controlled portal frame uses the following benchmark properties:

| Property | Symbol | Value |
|---|---:|---:|
| Young's modulus | \(E\) | 200 GPa |
| Poisson's ratio | \(\nu\) | 0.30 |
| Shear modulus | \(G\) | 76.923 GPa |
| Cross-sectional area | \(A\) | 0.05 m² |
| Second moment of area | \(I_y,I_z\) | \(8.0\times10^{-5}\) m⁴ |
| Torsional constant | \(J\) | \(1.0\times10^{-4}\) m⁴ |

The shear modulus is calculated using:

\[
G=\frac{E}{2(1+\nu)}
\]

Substituting the specified values:

\[
G=\frac{200\times10^9}{2(1+0.30)}
\]

\[
G=76.923\times10^9\text{ Pa}
\]

These are benchmark assumptions and are not verified properties of the actual Tokyo Tower members.

---

## 4. PORTAL FRAME MODEL

### 4.1 Geometry

The controlled portal frame consists of four nodes and three frame members.

| Node | X (m) | Y (m) | Z (m) |
|---|---:|---:|---:|
| A | 0 | 0 | 0 |
| B | 0 | 0 | 4 |
| C | 6 | 0 | 4 |
| D | 6 | 0 | 0 |

| Named node | Solver node ID |
|---|---:|
| A | 1 |
| B | 2 |
| C | 3 |
| D | 4 |

The members are:

| Member | Start node | End node | Description |
|---|---|---|---|
| 1 | A | B | Left column |
| 2 | B | C | Top beam |
| 3 | D | C | Right column |

The portal frame has a 6 m span and a 4 m column height.

### 4.2 Boundary conditions

Nodes A and D are fully fixed.

All six degrees of freedom are restrained at both supports:

\[
u_x=u_y=u_z=r_x=r_y=r_z=0
\]

### 4.3 Applied load

A horizontal point load is applied at Node B in the positive global X direction.

The benchmark reference load is:

\[
P=20,000\text{ N}=20\text{ kN}
\]

A separate GUI demonstration was also performed using:

\[
P=25,000\text{ N}=25\text{ kN}
\]

The 25 kN run demonstrates the response to a changed load magnitude. It is not a separate benchmark reference case.

---

## 5. BENCHMARK REFERENCE CALCULATIONS

The 20 kN portal frame benchmark is evaluated against a separate two-dimensional finite-axial reference calculation and supplementary hand-check values based on slope-deflection behavior.

The reference includes axial and flexural stiffness. The supplementary hand-check values are approximate and use idealized assumptions.

The finite-axial reference provides the numerical comparison values listed in Sections 5.1 and 5.2. The simplified slope-deflection calculations in Appendix C are supplementary approximate checks and are not expected to match the finite-axial results exactly.

### 5.1 Reference displacement results

| Quantity | Reference value |
|---|---:|
| Node B horizontal displacement, \(u_x\) | 0.005337470 m |
| Node B vertical displacement, \(u_z\) | 0.00000213303 m |
| Node B rotation, \(r_y\) | 0.001001412 rad |
| Node C horizontal displacement, \(u_x\) | 0.005331472 m |
| Node C vertical displacement, \(u_z\) | -0.00000213303 m |
| Node C rotation, \(r_y\) | 0.000999725 rad |

### 5.2 Reference support reactions

| Reaction component | Support A | Support D |
|---|---:|---:|
| Horizontal force, \(F_x\) | -10,003.936 N | -9,996.064 N |
| Vertical force, \(F_z\) | -5,332.575 N | 5,332.575 N |
| Moment about Y, \(M_y\) | -24,013.521 N·m | -23,991.030 N·m |

The horizontal reactions together balance the applied 20 kN load.

The vertical reactions are equal in magnitude and opposite in direction.

### 5.3 Supplementary member-action checks

The benchmark documentation specifies approximate hand-check values:

| Quantity | Approximate reference |
|---|---:|
| Column base moment magnitude | 24 kN·m |
| Column top moment magnitude | 16 kN·m |
| Beam end moment magnitude | 16 kN·m |
| Beam shear magnitude | 5.333 kN |

These approximate values are supplementary checks and should not be confused with the more precise finite-axial reference values.

---

## 6. GUI DEMONSTRATION: 25 kN LOAD CASE

A real linear static analysis was performed through the desktop GUI using the controlled Portal Frame Demo.

The applied horizontal load was changed from 20,000 N to 25,000 N and the analysis was rerun.

### 6.1 Analysis configuration

| Item | Value |
|---|---|
| Analysis case | B3_DEMO_LATERAL |
| Solver | own_lu |
| Applied lateral load | 25,000 N |
| Units | N, m, Pa |
| Results status | Not stale |
| Model | Controlled Portal Frame Demo |

The GUI reported that the loads were supplied explicitly and that self-weight was not automatically generated or included.

### 6.2 Nodal displacement results

| Node | \(u_x\) (m) | \(u_z\) (m) | \(r_y\) (rad) |
|---|---:|---:|---:|
| 1 | 0 | 0 | 0 |
| 2 | 0.00667184 | 0.00000266629 | 0.00125177 |
| 3 | 0.00666434 | -0.00000266629 | 0.00124966 |
| 4 | 0 | 0 | 0 |

The remaining reported degrees of freedom were zero for this demonstration.

### 6.3 Support reactions

| Support | \(F_x\) (N) | \(F_z\) (N) | \(M_y\) (N·m) |
|---|---:|---:|---:|
| Node 1 | -12,504.9 | -6,665.72 | -30,016.9 |
| Node 4 | -12,495.1 | 6,665.72 | -29,988.8 |

### 6.4 Member axial forces

| Member | Axial force at I (N) | Axial force at J (N) |
|---|---:|---:|
| 1 | 6,665.72 | 6,665.72 |
| 2 | -12,495.1 | -12,495.1 |
| 3 | -6,665.72 | -6,665.72 |

Positive and negative values follow the solver's reported member axial-force sign convention. The table is a result extract, not a member capacity check.

---

## 7. BENCHMARK COMPARISON

The 25 kN GUI demonstration can be compared against the 20 kN benchmark reference by multiplying the reference values by the load ratio:

\[
\frac{25}{20}=1.25
\]

This comparison is appropriate for the same linear-elastic model, geometry, properties, boundary conditions, and load direction.

| Quantity | 20 kN reference × 1.25 | 25 kN GUI result |
|---|---:|---:|
| Node B \(u_x\) (m) | 0.006671837 | 0.00667184 |
| Node B \(u_z\) (m) | 0.00000266629 | 0.00000266629 |
| Node B \(r_y\) (rad) | 0.001251765 | 0.00125177 |
| Node C \(u_x\) (m) | 0.006664340 | 0.00666434 |
| Support A \(F_x\) (N) | -12,504.920 | -12,504.9 |
| Support D \(F_x\) (N) | -12,495.080 | -12,495.1 |
| Support A \(F_z\) (N) | -6,665.719 | -6,665.72 |
| Support D \(F_z\) (N) | 6,665.719 | 6,665.72 |
| Support A \(M_y\) (N·m) | -30,016.901 | -30,016.9 |
| Support D \(M_y\) (N·m) | -29,988.787 | -29,988.8 |

The displayed values agree to the shown precision.

This is evidence that the GUI demonstration produces results consistent with the project's existing B3 reference under the same linear scaling assumption. It is not an independent engineering certification of the complete solver or a validation of the Tokyo Tower model.

---

## 8. EQUILIBRIUM CHECKS

For the 25 kN GUI demonstration, the horizontal support reactions are:

\[
\sum R_x=-12,504.9-12,495.1
\]

\[
\sum R_x=-25,000\text{ N}
\]

The applied horizontal load is:

\[
P_x=25,000\text{ N}
\]

Therefore:

\[
\sum R_x+P_x=0
\]

The vertical reactions are:

\[
\sum R_z=-6,665.72+6,665.72=0
\]

There is no externally applied vertical load in this demonstration.

The combined support moments and the moment contribution of the vertical reaction at Node 4 are approximately equal and opposite to the moment produced by the applied horizontal load. The small difference is attributable to the rounding of the displayed reaction values. This confirms moment equilibrium about the global Y axis for the 25 kN demonstration, using the stated coordinate system and sign convention.

The benchmark report also records very small equilibrium residuals for the 20 kN reference case:

- Horizontal force residual: approximately \(5.46\times10^{-11}\) N
- Vertical force residual: approximately \(9.10\times10^{-13}\) N
- Moment residual about global Y: approximately \(2.18\times10^{-10}\) N·m

These results indicate numerical equilibrium for the tested benchmark configuration.

---

## 9. BENCHMARK SUITE AND VERIFICATION STATUS

The project benchmark documentation covers the following idealized structures:

| Benchmark | Structural case | Reference basis |
|---|---|---|
| B1 | Simply supported beam with uniform load | Closed-form beam equations |
| B2a | Cantilever with tip point load | Closed-form beam equations |
| B2b | Cantilever with uniform load | Closed-form beam equations |
| B3 | Three-member portal frame | Separate 2D finite-axial reference and supplementary hand checks |
| B4 | Three-leg tripod truss | Closed-form truss solution |

The generated benchmark report currently documents B1, B2a, B2b, and B3. It reports 80 passing comparison rows and zero failing rows.

The benchmark tolerances are proposed project tolerances. Instructor approval is still pending.

The benchmark suite demonstrates selected idealized solver behaviors. It does not establish that every structural configuration or the Tokyo Tower model is correct.

---

## 10. TOKYO TOWER MODEL STATUS

### 10.1 Available model information

The current Tokyo Tower geometry package contains:

- 505 conceptual nodes
- 1,941 conceptual members
- 16 conceptual support locations
- 197 visual-only entities excluded from FEM member incidence

The model is based on interpreted and interpolated geometry. It is not an as-built structural model.

### 10.2 Missing structural information

The current model does not have verified member section assignments or material assignments.

The member records still identify their section and material as unassigned. The 16 support locations have restraint status recorded as TBD.

Additional unresolved information includes:

- Actual member cross-sections and dimensions
- Verified material grades and properties
- Member connection and release conditions
- Foundation and support behavior
- Platform and observatory structural load paths
- Verified gravity, wind, and seismic input data
- Appropriate structural analysis idealization

### 10.3 Stability diagnostic

The current diagnostic result is classified as UNSTABLE.

The 48 base translational restraints at Nodes 1–16 are a diagnostic pinned-support assumption. They are not source-verified support conditions.

The diagnostic must not be interpreted as proof that the actual Tokyo Tower is unstable. It indicates unresolved mechanisms or insufficient constraints in the current idealized computational model.

### 10.4 Analysis decision

The Tokyo Tower model remains on interim HOLD.

Trusted Tower self-weight results and structural force results are withheld until the missing properties, support conditions, and modeling assumptions are resolved and reviewed.

No Tower member forces, displacements, or design capacities are claimed in this report.

---

## 11. LIMITATIONS AND CONCLUSION

The controlled portal frame demonstrates that the software can perform a linear static analysis using a 3D frame model, recover nodal displacements and reactions, and produce results consistent with the project's B3 benchmark reference.

The 25 kN GUI run also demonstrates that changing the applied lateral load changes the calculated structural response consistently with linear scaling.

However, the benchmark suite uses idealized models and does not establish full engineering validation for arbitrary structures. The solver uses Euler-Bernoulli frame elements and does not currently establish member design adequacy, code compliance, or all advanced structural effects.

The Tokyo Tower model remains conceptual and is not analysis-ready. Its D8 stability diagnostic remains unresolved, and trusted Tower analysis results are withheld.

**Conclusion:** The project demonstrates a working linear static structural analysis workflow on controlled benchmark models. The Tokyo Tower geometry and analysis-readiness audit are available as separate project components, but the Tower is not presented as a validated structural analysis result.

# APPENDIX A – B1 SIMPLY SUPPORTED BEAM CALCULATIONS

## A.1 Given Data

| Parameter | Symbol | Value |
|---|---|---:|
| Beam span | \(L\) | 6 m |
| Uniformly distributed load | \(w\) | 10 kN/m |
| Young's modulus | \(E\) | 200 GPa |
| Second moment of area | \(I\) | \(8.0\times10^{-5}\) m⁴ |

The uniformly distributed load acts downward in the global Z direction.

## A.2 Flexural Rigidity

The flexural rigidity is:

\[
EI=E\times I
\]

Substituting:

\[
EI=(200\times10^6)(8.0\times10^{-5})
\]

\[
\boxed{EI=16,000\text{ kN}\cdot\text{m}^2}
\]

## A.3 Support Reactions

For a simply supported beam subjected to a uniformly distributed load over its entire span, the total applied load is:

\[
W=wL
\]

\[
W=(10)(6)=60\text{ kN}
\]

By symmetry, the two vertical support reactions are equal:

\[
R_A=R_B=\frac{W}{2}
\]

\[
R_A=R_B=\frac{60}{2}
\]

\[
\boxed{R_A=R_B=30\text{ kN}}
\]

Both reactions act upward.

## A.4 Shear Force

The shear force at a distance \(x\) from the left support is:

\[
V(x)=R_A-wx
\]

Substituting:

\[
\boxed{V(x)=30-10x\text{ kN}}
\]

At the left support:

\[
V(0)=30\text{ kN}
\]

At midspan:

\[
V(3)=30-10(3)=0
\]

At the right support, immediately before the reaction:

\[
V(6)=30-10(6)=-30\text{ kN}
\]

Therefore, the maximum absolute shear force is:

\[
\boxed{|V|_{\max}=30\text{ kN}}
\]

## A.5 Bending Moment

The bending moment equation is:

\[
M(x)=R_Ax-\frac{wx^2}{2}
\]

Substituting:

\[
M(x)=30x-\frac{10x^2}{2}
\]

\[
\boxed{M(x)=30x-5x^2\text{ kN}\cdot\text{m}}
\]

The maximum bending moment occurs where the shear force is zero:

\[
V(x)=0
\]

\[
30-10x=0
\]

\[
x=3\text{ m}
\]

At midspan:

\[
M(3)=30(3)-5(3)^2
\]

\[
M(3)=90-45
\]

\[
\boxed{M_{\max}=45\text{ kN}\cdot\text{m}}
\]

## A.6 Maximum Vertical Deflection

For a simply supported beam with a uniformly distributed load over the full span, the maximum deflection occurs at midspan.

The maximum deflection magnitude is:

\[
\delta_{\max}=\frac{5wL^4}{384EI}
\]

Substituting:

\[
\delta_{\max}=
\frac{5(10)(6^4)}
{384(16,000)}
\]

\[
\delta_{\max}=
\frac{64,800}{6,144,000}
\]

\[
\boxed{\delta_{\max}=0.010546875\text{ m}}
\]

Converting to millimeters:

\[
\boxed{\delta_{\max}=10.546875\text{ mm}}
\]

The deflection acts downward.

## A.7 End Rotations

The magnitude of the end rotation for this loading condition is:

\[
\theta=\frac{wL^3}{24EI}
\]

Substituting:

\[
\theta=
\frac{10(6^3)}
{24(16,000)}
\]

\[
\theta=\frac{2,160}{384,000}
\]

\[
\boxed{\theta=0.005625\text{ rad}}
\]

The two end rotations have opposite signs under the usual beam sign convention and equal magnitudes.

## A.8 Summary of Theoretical Results

| Quantity | Theoretical result |
|---|---:|
| Total applied load | 60 kN |
| Left support reaction | 30 kN |
| Right support reaction | 30 kN |
| Maximum absolute shear | 30 kN |
| Maximum bending moment | 45 kN·m |
| Maximum downward deflection | 10.546875 mm |
| Left end rotation magnitude | 0.005625 rad |
| Right end rotation magnitude | 0.005625 rad |

## A.9 Verification Notes

The B1 benchmark tests compare the solver results against these closed-form beam equations using meshes containing 1, 2, 4, 8, and 16 elements.

The documented proposed relative tolerance is \(10^{-6}\) for the principal closed-form displacement and force comparisons. Instructor approval of the benchmark tolerances remains pending.

The results verify the tested simply supported beam configuration. They do not independently establish the accuracy of every possible frame or tower model.

# APPENDIX B – B2 CANTILEVER BEAM CALCULATIONS

## B.1 Purpose

This appendix presents the theoretical calculations for Benchmark B2, a cantilever beam subjected to two loading conditions:

- **B2a:** A concentrated point load applied downward at the free end.
- **B2b:** A uniformly distributed load (UDL) applied along the beam.

The calculated support reactions, maximum bending moments, rotations, and deflections serve as reference values for checking the solver's 3D frame-element implementation.

## B.2 Given Properties

| Parameter | Value |
|---|---:|
| Beam length, \(L\) | 4.0 m |
| Young's modulus, \(E\) | 200 GPa |
| Second moment of area, \(I\) | \(8.0 \times 10^{-5}\) m⁴ |
| Flexural rigidity, \(EI\) | 16,000 kN·m² |
| Support condition | Fixed at one end |
| Free-end condition | Unrestrained |

Flexural rigidity:

\[
EI=(200\times10^6)(8.0\times10^{-5})
\]

\[
\boxed{EI=16,000\text{ kN}\cdot\text{m}^2}
\]

The beam is assumed to behave elastically under small deflections, using Euler–Bernoulli beam theory.

---

## B.3 Benchmark B2a – Cantilever Beam with a Point Load

### B.3.1 Given Data

| Parameter | Value |
|---|---:|
| Beam length, \(L\) | 4.0 m |
| Point load, \(P\) | 20 kN downward |
| Flexural rigidity, \(EI\) | 16,000 kN·m² |

The point load is applied vertically downward at the free end of the cantilever beam.

### B.3.2 Support Reaction

For vertical force equilibrium:

\[
\sum F_z=0
\]

\[
R_A-P=0
\]

\[
R_A=P
\]

\[
\boxed{R_A=20\text{ kN upward}}
\]

### B.3.3 Fixed-End Bending Moment

Taking moments about the fixed support:

\[
\sum M_A=0
\]

\[
M_A-PL=0
\]

\[
M_A=PL
\]

\[
M_A=20(4)
\]

\[
\boxed{M_A=80\text{ kN}\cdot\text{m}}
\]

The maximum bending moment occurs at the fixed support.

### B.3.4 Maximum Deflection

For a cantilever beam with a point load at its free end:

\[
\delta_{\max}=\frac{PL^3}{3EI}
\]

Substituting:

\[
\delta_{\max}=
\frac{20(4)^3}{3(16,000)}
\]

\[
\delta_{\max}=\frac{1,280}{48,000}
\]

\[
\delta_{\max}=0.026667\text{ m}
\]

\[
\boxed{\delta_{\max}=26.667\text{ mm downward}}
\]

### B.3.5 Free-End Rotation

The free-end rotation is:

\[
\theta_{\max}=\frac{PL^2}{2EI}
\]

Substituting:

\[
\theta_{\max}=
\frac{20(4)^2}{2(16,000)}
\]

\[
\theta_{\max}=\frac{320}{32,000}
\]

\[
\boxed{\theta_{\max}=0.010000\text{ rad}}
\]

### B.3.6 B2a Theoretical Results

| Quantity | Theoretical Value |
|---|---:|
| Vertical support reaction | 20.000 kN upward |
| Fixed-end bending moment | 80.000 kN·m |
| Maximum deflection | 26.667 mm downward |
| Free-end rotation magnitude | 0.010000 rad |

---

## B.4 Benchmark B2b – Cantilever Beam with a Uniformly Distributed Load

### B.4.1 Given Data

| Parameter | Value |
|---|---:|
| Beam length, \(L\) | 4.0 m |
| Uniform load, \(w\) | 10 kN/m downward |
| Flexural rigidity, \(EI\) | 16,000 kN·m² |

The uniformly distributed load acts downward over the entire beam length.

### B.4.2 Equivalent Resultant Load

The equivalent concentrated load of a uniformly distributed load is:

\[
W=wL
\]

Substituting:

\[
W=10(4)
\]

\[
\boxed{W=40\text{ kN downward}}
\]

The resultant acts at the midpoint of the beam, 2.0 m from the fixed support.

### B.4.3 Support Reaction

From vertical force equilibrium:

\[
\sum F_z=0
\]

\[
R_A-W=0
\]

\[
R_A=40
\]

\[
\boxed{R_A=40\text{ kN upward}}
\]

### B.4.4 Fixed-End Bending Moment

Taking moments about the fixed support:

\[
\sum M_A=0
\]

\[
M_A-W\left(\frac{L}{2}\right)=0
\]

\[
M_A=\frac{wL^2}{2}
\]

Substituting:

\[
M_A=\frac{10(4)^2}{2}
\]

\[
\boxed{M_A=80\text{ kN}\cdot\text{m}}
\]

The maximum bending moment occurs at the fixed support.

### B.4.5 Maximum Deflection

For a cantilever beam subjected to a uniformly distributed load over its entire length:

\[
\delta_{\max}=\frac{wL^4}{8EI}
\]

Substituting:

\[
\delta_{\max}=
\frac{10(4)^4}{8(16,000)}
\]

\[
\delta_{\max}=\frac{2,560}{128,000}
\]

\[
\delta_{\max}=0.020000\text{ m}
\]

\[
\boxed{\delta_{\max}=20.000\text{ mm downward}}
\]

### B.4.6 Free-End Rotation

The free-end rotation is:

\[
\theta_{\max}=\frac{wL^3}{6EI}
\]

Substituting:

\[
\theta_{\max}=
\frac{10(4)^3}{6(16,000)}
\]

\[
\theta_{\max}=\frac{640}{96,000}
\]

\[
\boxed{\theta_{\max}=0.006667\text{ rad}}
\]

### B.4.7 B2b Theoretical Results

| Quantity | Theoretical Value |
|---|---:|
| Vertical support reaction | 40.000 kN upward |
| Fixed-end bending moment | 80.000 kN·m |
| Maximum deflection | 20.000 mm downward |
| Free-end rotation magnitude | 0.006667 rad |

---

## B.5 Benchmark Verification Summary

The theoretical results for both cantilever loading cases are summarized below.

| Quantity | B2a: Point Load | B2b: Uniform Load |
|---|---:|---:|
| Beam length | 4.0 m | 4.0 m |
| Applied load | 20 kN | 10 kN/m |
| Vertical support reaction | 20 kN | 40 kN |
| Fixed-end moment | 80 kN·m | 80 kN·m |
| Maximum deflection | 26.667 mm | 20.000 mm |
| Free-end rotation magnitude | 0.010000 rad | 0.006667 rad |

Both cases are included in the solver's B2 benchmark checks. The benchmark suite evaluates the beam using multiple element subdivisions and compares the numerical results against the theoretical reference values.

The documented proposed tolerances are a relative tolerance of \(1\times10^{-6}\) for the exact closed-form benchmark quantities, with an absolute displacement tolerance of \(1\times10^{-9}\) m. These are project test settings and have not yet been approved by the instructor.

## B.6 Interpretation

The B2a and B2b cases verify the solver's response to two common cantilever loading conditions.

For B2a, the concentrated load produces a maximum deflection of 26.667 mm and a fixed-end bending moment of 80 kN·m.

For B2b, the distributed load produces a maximum deflection of 20.000 mm and the same fixed-end bending moment of 80 kN·m.

Although the two loading conditions produce the same maximum bending moment, their deflections and rotations differ because the load distributions are different.

These benchmark results provide analytical reference values for numerical verification. They do not independently establish the accuracy of the solver for every possible frame configuration or real structural model.

# APPENDIX C – B3 PORTAL FRAME CALCULATIONS

## C.1 Purpose

This appendix presents the reference calculations for Benchmark B3, a two-column, one-beam portal frame subjected to a horizontal lateral load.

The benchmark evaluates the solver's ability to analyze a two-dimensional portal frame using its three-dimensional frame-element formulation.

The theoretical reference is based on a simplified slope-deflection solution. Axial and shear deformations are neglected in the hand calculation.

## C.2 Geometry and Structural Configuration

The portal frame consists of two vertical columns connected by a horizontal beam.

| Parameter | Value |
|---|---:|
| Column height | 4.0 m |
| Beam span | 6.0 m |
| Total number of nodes | 4 |
| Total number of members | 3 |
| Applied lateral load | 20 kN |
| Support condition | Both column bases fixed |
| Joint condition | Rigid connections |

### C.2.1 Node Coordinates

| Node | X (m) | Y (m) | Z (m) |
|---|---:|---:|---:|
| A | 0 | 0 | 0 |
| B | 0 | 0 | 4 |
| C | 6 | 0 | 4 |
| D | 6 | 0 | 0 |

### C.2.2 Member Connectivity

| Member | Start Node | End Node | Description |
|---|---|---|---|
| AB | A | B | Left column |
| BC | B | C | Top beam |
| DC | D | C | Right column |

Both column bases, A and D, are fully fixed.

The 20 kN horizontal load is applied in the positive X direction at node B.

## C.3 Material and Section Properties

| Parameter | Value |
|---|---:|
| Young's modulus, \(E\) | 200 GPa |
| Second moment of area, \(I\) | \(8.0\times10^{-5}\) m⁴ |
| Cross-sectional area, \(A\) | 0.05 m² |
| Flexural rigidity, \(EI\) | 16,000 kN·m² |

The flexural rigidity is:

\[
EI=(200\times10^6)(8.0\times10^{-5})
\]

\[
\boxed{EI=16,000\text{ kN}\cdot\text{m}^2}
\]

The same material and section properties are assigned to the three frame members for this benchmark.

## C.4 Applied Loading

A horizontal point load is applied at node B:

\[
\boxed{H=20\text{ kN}}
\]

The load acts in the positive global X direction.

The load is treated as a lateral force acting on the upper-left beam-column joint. The benchmark does not include automatically generated self-weight or additional gravity loading.

## C.5 Theoretical Reference Results

The simplified portal-frame reference uses slope-deflection analysis with axial and shear deformations neglected.

The resulting theoretical reference values are:

### C.5.1 Lateral Sway

The horizontal displacement of the upper frame is:

\[
\boxed{\Delta=0.005333\text{ m}}
\]

Converting to millimetres:

\[
\Delta=0.005333(1000)
\]

\[
\boxed{\Delta\approx5.333\text{ mm}}
\]

The frame sways in the direction of the applied horizontal load.

### C.5.2 Joint Rotations

The reference joint rotations about the global Y axis are approximately:

| Node | Rotation about Y |
|---|---:|
| B | 0.001 rad |
| C | 0.001 rad |

These are approximate reference magnitudes. The solver's signed rotation values depend on its global and local axis conventions.

### C.5.3 Column End Moments

The reference bending moments at the column ends are:

| Location | Reference Moment |
|---|---:|
| Left column base, A | 24 kN·m |
| Left column top, B | 16 kN·m |
| Right column base, D | 24 kN·m |
| Right column top, C | 16 kN·m |

The column base moments are larger than the column top moments.

### C.5.4 Beam End Moments

The reference beam end moments are:

| Location | Reference Moment |
|---|---:|
| Beam end at B | 16 kN·m |
| Beam end at C | 16 kN·m |

The magnitudes correspond to the beam-column joint moments in the simplified reference solution. Sign conventions must be considered when comparing the individual member end actions.

### C.5.5 Column Shear

The reference horizontal shear in each column is:

\[
V=\frac{M_{\text{base}}+M_{\text{top}}}{h}
\]

Using the reference moment magnitudes:

\[
V=\frac{24+16}{4}
\]

\[
\boxed{V=10\text{ kN per column}}
\]

The total horizontal support reaction is therefore:

\[
\sum R_x=10+10
\]

\[
\boxed{\sum R_x=20\text{ kN}}
\]

This satisfies horizontal force equilibrium.

## C.6 Theoretical Results Summary

| Quantity | Theoretical Reference |
|---|---:|
| Applied horizontal load | 20.000 kN |
| Lateral sway | 5.333 mm |
| Joint rotation magnitude | Approximately 0.001 rad |
| Column base moment magnitude | 24.000 kN·m |
| Column top moment magnitude | 16.000 kN·m |
| Beam end moment magnitude | 16.000 kN·m |
| Horizontal shear per column | 10.000 kN |
| Total horizontal support reaction | 20.000 kN |

## C.7 Numerical Solver Comparison

The solver's B3 benchmark uses the same frame geometry, material properties, section properties, support conditions, and 20 kN lateral load.

The benchmark also uses a separate two-dimensional finite-axial reference implementation for comparison. The simplified hand calculations above neglect axial and shear deformations, so small differences between the numerical solver and the hand reference are expected.

The following are the recorded numerical results for the 20 kN benchmark:

| Quantity | Solver Result |
|---|---:|
| Node B horizontal displacement | 5.33747 mm |
| Node C horizontal displacement | 5.33147 mm |
| Node B rotation about Y | 0.00100141 rad |
| Node C rotation about Y | 0.00099973 rad |
| Node A horizontal reaction | -10.00394 kN |
| Node D horizontal reaction | -9.99606 kN |

The numerical solver's support reactions sum to approximately -20 kN, balancing the applied +20 kN lateral load.

The small differences between the simplified hand reference and the numerical solution are associated with the difference in modeling assumptions, particularly the inclusion of axial deformation in the numerical frame model.

## C.8 GUI Demonstration – 25 kN Lateral Load

The portal-frame model was also used to demonstrate the GUI's ability to modify an applied load and rerun the analysis.

The original 20 kN lateral load was increased to:

\[
H=25\text{ kN}
\]

For a linear elastic analysis, with the same model, material properties, section properties, and support conditions, the response is expected to scale proportionally with the applied load.

The load scale factor is:

\[
\lambda=\frac{25}{20}=1.25
\]

Therefore, the expected displacement and internal-force responses are approximately 1.25 times the corresponding 20 kN results.

### C.8.1 Recorded GUI Results

| Quantity | 25 kN GUI Result |
|---|---:|
| Node B horizontal displacement | 6.67184 mm |
| Node C horizontal displacement | 6.66434 mm |
| Node B rotation about Y | 0.00125177 rad |
| Node C rotation about Y | 0.00124966 rad |
| Node A horizontal reaction | -12.5049 kN |
| Node D horizontal reaction | -12.4951 kN |

### C.8.2 Load Scaling Check

The horizontal reaction magnitudes are:

\[
|R_{Ax}|+|R_{Dx}|=12.5049+12.4951
\]

\[
\boxed{\sum |R_x|=25.0000\text{ kN}}
\]

This balances the applied 25 kN horizontal load.

The GUI results also show the expected approximately proportional increase in displacement and rotation when the lateral load is increased from 20 kN to 25 kN.

## C.9 Interpretation

The B3 portal-frame benchmark demonstrates the solver's ability to analyze a rigidly connected frame subjected to lateral loading.

The benchmark evaluates:

1. Horizontal displacement and frame sway.
2. Joint rotations.
3. Column and beam end moments.
4. Column shear forces.
5. Support reactions and horizontal equilibrium.
6. Proportional response under a changed lateral load.

The 25 kN GUI demonstration additionally shows that the user can change an input load and rerun the numerical analysis without changing the original portal-frame geometry.

The benchmark is a controlled educational verification case. It does not establish the accuracy of the solver for all three-dimensional structural systems or certify the analysis of the Tokyo Tower model.

# APPENDIX D – B4 THREE-DIMENSIONAL TRIPOD TRUSS CALCULATIONS

## D.1 Purpose

This appendix presents the theoretical reference calculations for Benchmark B4, a three-dimensional tripod truss subjected to a vertical concentrated load at its apex.

The benchmark evaluates the solver's ability to analyze a spatial truss structure, determine axial member forces, calculate support reactions, and obtain the apex displacement.

The benchmark also checks the solver's handling of rotational degrees of freedom that are not active in idealized truss elements.

## D.2 Geometry and Structural Configuration

The tripod truss consists of three inclined members connected at a common apex and supported at three base nodes.

### D.2.1 Node Coordinates

| Node | X (m) | Y (m) | Z (m) |
|---|---:|---:|---:|
| A | 3.000000 | 0.000000 | 0 |
| B | -1.500000 | 2.598076 | 0 |
| C | -1.500000 | -2.598076 | 0 |
| D (Apex) | 0 | 0 | 4.000000 |

### D.2.2 Member Connectivity

| Member | Start Node | End Node | Length |
|---|---|---|---:|
| DA | D | A | 5.0 m |
| DB | D | B | 5.0 m |
| DC | D | C | 5.0 m |

All three members have equal lengths and form a symmetric tripod configuration.

The three base nodes A, B, and C are restrained against translation.

## D.3 Material and Section Properties

| Parameter | Value |
|---|---:|
| Young's modulus, \(E\) | 200 GPa |
| Cross-sectional area, \(A\) | 0.002 m² |
| Member length, \(L\) | 5.0 m |
| Axial rigidity, \(EA\) | 400,000 kN |
| Element type | 3D truss |

Axial rigidity:

\[
EA=(200\times10^6)(0.002)
\]

\[
\boxed{EA=400,000\text{ kN}}
\]

The three members use the same material and cross-sectional area.

## D.4 Applied Loading

A vertical concentrated load is applied at the apex, node D.

\[
\boxed{P=60\text{ kN downward}}
\]

The load acts in the negative global Z direction.

No additional self-weight or other external loading is included in this benchmark.

## D.5 Theoretical Member Force Calculation

Because the tripod has three identical members arranged symmetrically around the vertical axis, the vertical load is shared equally by the three members.

Let \(N\) represent the axial force magnitude in each member.

Each member has a vertical direction cosine of:

\[
\frac{4}{5}=0.8
\]

From vertical equilibrium at the apex:

\[
\sum F_z=0
\]

\[
3(0.8N)-60=0
\]

\[
2.4N=60
\]

\[
N=\frac{60}{2.4}
\]

\[
\boxed{N=25\text{ kN}}
\]

The members are in compression because they push against the loaded apex.

Therefore:

| Member | Axial Force | Condition |
|---|---:|---|
| DA | 25 kN | Compression |
| DB | 25 kN | Compression |
| DC | 25 kN | Compression |

Using the conventional tension-positive sign convention, the corresponding axial force is:

\[
\boxed{N=-25\text{ kN per member}}
\]

## D.6 Support Reaction Calculations

Each base support must resist the force transferred through its inclined member.

The member direction has horizontal direction-cosine magnitude:

\[
\frac{3}{5}=0.6
\]

The horizontal component of the member force is:

\[
F_h=25(0.6)
\]

\[
\boxed{F_h=15\text{ kN}}
\]

The vertical component is:

\[
F_v=25(0.8)
\]

\[
\boxed{F_v=20\text{ kN}}
\]

Each support therefore provides a vertical reaction of 20 kN upward and a horizontal reaction of 15 kN directed toward the structure's center.

### D.6.1 Support A

At node A, the support reaction components are:

\[
\boxed{R_{Ax}=-15\text{ kN}}
\]

\[
\boxed{R_{Ay}=0}
\]

\[
\boxed{R_{Az}=20\text{ kN}}
\]

### D.6.2 Support B

At node B:

\[
\boxed{R_{Bx}=7.5\text{ kN}}
\]

\[
\boxed{R_{By}=-12.9904\text{ kN}}
\]

\[
\boxed{R_{Bz}=20\text{ kN}}
\]

### D.6.3 Support C

At node C:

\[
\boxed{R_{Cx}=7.5\text{ kN}}
\]

\[
\boxed{R_{Cy}=12.9904\text{ kN}}
\]

\[
\boxed{R_{Cz}=20\text{ kN}}
\]

### D.6.4 Support Reaction Summary

| Support | \(R_x\) (kN) | \(R_y\) (kN) | \(R_z\) (kN) |
|---|---:|---:|---:|
| A | -15.0000 | 0 | 20.0000 |
| B | 7.5000 | -12.9904 | 20.0000 |
| C | 7.5000 | 12.9904 | 20.0000 |
| **Total** | **0** | **0** | **60.0000** |

The horizontal reactions cancel due to the symmetric geometry.

The sum of vertical support reactions equals the applied 60 kN downward load.

## D.7 Apex Displacement Calculation

The axial deformation of one member under a 25 kN compressive force is:

\[
\delta=\frac{NL}{EA}
\]

Substituting:

\[
\delta=\frac{25(5)}{400,000}
\]

\[
\delta=0.0003125\text{ m}
\]

\[
\delta=0.3125\text{ mm}
\]

The vertical displacement of the apex is obtained from the axial deformation projected onto the vertical direction.

Since the vertical direction cosine is \(4/5\):

\[
u_z=-\frac{\delta}{4/5}
\]

\[
u_z=-\frac{0.0003125}{0.8}
\]

\[
u_z=-0.000390625\text{ m}
\]

\[
\boxed{u_z=-0.390625\text{ mm}}
\]

The negative sign indicates downward displacement.

Due to symmetry, the horizontal apex displacements are zero:

\[
\boxed{u_x=0,\qquad u_y=0}
\]

### D.7.1 Apex Displacement Summary

| Displacement Component | Theoretical Value |
|---|---:|
| \(u_x\) | 0 |
| \(u_y\) | 0 |
| \(u_z\) | -0.390625 mm |

## D.8 Rotational Degrees of Freedom

The benchmark uses idealized three-dimensional truss elements.

Truss elements transfer axial forces but do not provide bending or torsional stiffness. Therefore, rotational degrees of freedom are not active structural degrees of freedom for these elements.

The solver automatically restrains the rotational degrees of freedom for numerical stability and reports these automatic restraints.

These numerical restraints must not be interpreted as physical rotational fixity of the actual structure. They are part of the idealized truss formulation.

## D.9 Theoretical Results Summary

| Quantity | Theoretical Reference |
|---|---:|
| Applied vertical load | 60.000 kN downward |
| Number of truss members | 3 |
| Axial force per member | 25.000 kN compression |
| Vertical reaction per support | 20.000 kN upward |
| Horizontal reaction magnitude per support | 15.000 kN |
| Total vertical reaction | 60.000 kN |
| Apex horizontal displacement | 0 |
| Apex vertical displacement | -0.390625 mm |

## D.10 Benchmark Verification

The B4 benchmark compares the numerical solver results against the theoretical reference values for:

1. Axial force in each of the three inclined members.
2. Horizontal and vertical support reaction components.
3. Apex displacement in all three translational directions.
4. Global force equilibrium.
5. Automatic treatment of inactive rotational degrees of freedom.

The documented proposed tolerance for the exact closed-form benchmark quantities is a relative tolerance of \(1\times10^{-6}\). The absolute displacement tolerance is \(1\times10^{-9}\) m. These are project test settings and have not yet been approved by the instructor.

## D.11 Interpretation

The B4 tripod truss benchmark verifies the solver's ability to analyze a spatial arrangement of axial members under a vertical concentrated load.

The equal member forces and symmetric support reactions demonstrate the expected load distribution for this idealized geometry. The calculated apex displacement provides an additional reference for checking axial stiffness and displacement assembly.

This benchmark is particularly useful because it tests a three-dimensional truss configuration rather than relying only on planar frame examples.

However, the B4 benchmark is a controlled numerical verification case. Passing it does not independently validate every three-dimensional structural configuration or establish the accuracy of the Tokyo Tower model.

# APPENDIX E – NUMERICAL VERIFICATION AND TEST RESULTS

## E.1 Purpose

This appendix summarizes the numerical verification procedures used to evaluate the structural solver.

The verification process compares numerical results against theoretical reference solutions for selected structural benchmarks. It also records the automated test results and identifies the limitations of the verification process.

The benchmarks are intended to evaluate selected aspects of the solver's numerical implementation. They do not constitute complete certification of the software or validation of the Tokyo Tower structural model.

## E.2 Benchmark Verification Summary

The project uses four principal structural benchmark cases:

| Benchmark | Structural System | Main Verification Target |
|---|---|---|
| B1 | Simply supported beam | Reactions, shear, bending moment, deflection, and rotation |
| B2a | Cantilever with tip load | Reaction, fixed-end moment, deflection, and rotation |
| B2b | Cantilever with UDL | Reaction, fixed-end moment, deflection, and rotation |
| B3 | Portal frame | Lateral displacement, joint rotation, member forces, and support reactions |
| B4 | 3D tripod truss | Member lengths, axial forces, support reactions, apex displacement, and stability |

The generated benchmark report contains 80 numerical comparisons covering B1, B2a, B2b, and B3. B4 is covered separately by automated tests in the broader pytest suite. Therefore, B4 is not included in the 80-row generated benchmark report.

## E.3 Reference Solutions and Comparison Methods

The numerical solver results are compared against analytical reference values.

The reference methods used in the project include:

- Closed-form beam equations for B1.
- Closed-form cantilever equations for B2a and B2b.
- Simplified slope-deflection calculations and a separate two-dimensional finite-axial reference for B3.
- Static equilibrium and axial deformation calculations for B4.

The comparison considers relevant quantities such as:

1. Support reactions.
2. Member axial forces.
3. Bending moments and shear forces, where applicable.
4. Translational displacements.
5. Rotational displacements.
6. Global equilibrium.

The B3 simplified hand solution neglects axial and shear deformations, whereas the numerical frame model includes axial deformation. Small differences may therefore occur between the simplified hand reference and the numerical results.

## E.4 Numerical Tolerances

The generated benchmark report uses the tolerances implemented in the corresponding test cases.

| Benchmark | Implemented Comparison Tolerance |
|---|---|
| B1 | Relative tolerance \(1\times10^{-6}\); displacement absolute tolerance \(1\times10^{-9}\) m |
| B2a | Relative tolerance \(1\times10^{-6}\); displacement absolute tolerance \(1\times10^{-9}\) m |
| B2b | Relative tolerance \(1\times10^{-6}\); displacement absolute tolerance \(1\times10^{-9}\) m |
| B3 | Relative tolerance \(1\times10^{-9}\) for selected numerical reference quantities; \(1\times10^{-3}\) for simplified hand-reference moment and shear comparisons |

The actual comparison criteria are quantity-dependent. Some equilibrium checks use an absolute tolerance of \(1\times10^{-6}\), while other quantities use the default comparison settings implemented in the tests.

These are project test settings and have not yet been approved by the instructor.

## E.5 Automated Benchmark Test Results

The generated benchmark report was successfully regenerated on November 30, 2026, at 01:45.

**Generated benchmark report:**

| Test Status | Number of Results |
|---|---:|
| Passed | 80 |
| Failed | 0 |
| Total | 80 |

All 80 recorded numerical comparisons for B1, B2a, B2b, and B3 passed their implemented criteria.

**Separate B4-related verification:**

The following targeted test files were executed:

- `tests/test_core_solver.py`
- `tests/test_structure_solver.py`
- `tests/test_core_stability.py`

Together, these files completed 28 tests, all of which passed in 0.26 seconds. The test files include B4-related solver behavior, structural regression, and stability checks. The 28 tests are not all exclusively B4 tests and are separate from the 80 numerical comparisons in the generated benchmark report.

| Test Status | Number of Tests |
|---|---:|
| Passed | 28 |
| Failed | 0 |
| Total | 28 |

The benchmark report is generated by:

`scripts/benchmark_report.py`

The generated Markdown report is saved as:

`docs/BENCHMARK_REPORT.md`

The corresponding CSV output is:

`output/benchmark_report.csv`

The benchmark report and targeted B4 tests demonstrate numerical consistency for their respective test cases. They do not constitute independent certification of the solver or validation of the Tokyo Tower model.

## E.6 Automated Test Suite Results

The active project test directory was also executed using:

`.\.venv312\Scripts\python.exe -m pytest tests -q`

The latest recorded result was:

| Test Result | Count |
|---|---:|
| Passed | 290 |
| Failed | 0 |
| Total | 290 |

The test execution also produced a repeatable Windows fatal exception warning with code `0x8001010d` during pytest-qt event processing. Pytest continued execution and reported 290 passing tests.

The cause of this Windows exception has not yet been established and requires further investigation. Although the exception appeared during pytest-qt event processing, pytest continued execution and reported 290 passing tests. The passing test count should not be presented as proof that every GUI interaction or every software workflow has been fully validated.

## E.7 Numerical Equilibrium Checks

Global equilibrium is an important consistency check for a structural analysis.

For the controlled portal-frame benchmark, the applied horizontal load must be balanced by the horizontal support reactions.

For the 20 kN lateral load case:

\[
\sum F_x=0
\]

\[
20.000-10.00394-9.99606=0
\]

The resulting horizontal force imbalance is approximately zero within numerical precision.

For the 25 kN GUI demonstration:

\[
\sum F_x=0
\]

\[
25.000-12.5049-12.4951=0
\]

The resulting support reactions balance the applied horizontal load.

The B4 tripod benchmark also checks vertical and horizontal equilibrium through the three support reaction vectors.

Equilibrium checks establish consistency between applied loads and calculated reactions. They do not independently prove that the calculated displacements and member forces are accurate.

## E.8 Verification Limitations

The current verification results have the following limitations:

1. **Reference dependence:** The benchmark comparisons depend on the correctness and assumptions of their analytical or numerical reference solutions.

2. **Limited structural configurations:** The benchmark suite covers selected beam, frame, and truss examples. It does not cover every possible structural arrangement, boundary condition, or loading scenario.

3. **Tolerance approval:** The documented numerical tolerances are project settings and have not yet received instructor approval.

4. **B3 modeling assumptions:** The simplified hand solution neglects axial and shear deformations, while the numerical frame model includes axial deformation.

5. **Automated test environment:** The test suite reports a repeatable pytest-qt Windows exception warning even though the recorded tests pass.

6. **Performance:** The 3,000 × 3,000 linear algebra performance target was not met in the recorded test, with an execution time of approximately 30.166 seconds.

7. **Engineering validation:** Passing numerical benchmarks does not establish compliance with structural design codes or suitability for real-world construction design.

## E.9 Relationship to the Tokyo Tower Model

The benchmark results must be distinguished from the status of the Tokyo Tower model.

The controlled benchmark models have defined geometry, material properties, section properties, support conditions, and loading.

The Tokyo Tower model does not currently have sufficient verified structural information to support a trusted full structural analysis.

The Tower model retains the following status:

- 505 nodes and 1,941 members in the preserved baseline.
- Member sections and materials remain unassigned.
- Source-verified support restraints are unavailable.
- The 48 base translational restraints are diagnostic assumptions, not verified foundation conditions.
- The D8 stability diagnostic remains classified as UNSTABLE.
- Trusted real LC1 self-weight results remain withheld.

Consequently, the successful benchmark results must not be interpreted as evidence that the Tokyo Tower model is analysis-ready.

## E.10 Conclusion

The numerical verification process demonstrates that the solver can reproduce selected theoretical reference results for controlled beam, frame, and three-dimensional truss problems within the project's implemented test criteria.

The recorded benchmark report contains 80 passing checks and no failing checks. The active automated test directory also records 290 passing tests.

These results provide evidence of numerical consistency for the tested cases. However, further verification, instructor review, GUI testing, and engineering validation remain necessary before the software can be considered suitable for broader structural analysis applications.

The Tokyo Tower model remains under the documented D8 HOLD status and is not presented as a validated structural analysis model.

---

## REFERENCES AND PROJECT RECORDS

1. Project documentation, `docs/BENCHMARKS.md`.
2. Generated benchmark results, `docs/BENCHMARK_REPORT.md`.
3. Project validation record, `docs/VALIDATION.md`.
4. Benchmark implementation, `tests/test_frame3d_benchmarks.py`.
5. Independent B3 reference implementation, `tests/verify_b3_2d_reference.py`.
6. Solver implementation, `core/frame3d.py` and related core analysis modules.
7. Tokyo Tower model source package and project D8 evidence records.

**Report status:** Draft for technical review.  
**Pending:** Final team-member details, instructor review of benchmark tolerances, final GUI export verification, and attachment of the final generated calculation outputs.

## Published reference figures (Tokyo Tower)

| Item | Value | Source |
|---|---|---|
| Height | 333 m | Structurae; Japan Atlas |
| Main deck height | 150 m | Structurae; japan-guide.com |
| Top deck height | about 250 m (249.6 m) | Wikipedia |
| Steel mass | about 4,000 tons | Great Towers; Wikipedia |

Note: The model steel mass is calibrated to the published total of about
4,000 tons. This is an assumption, not a validation. The published total is
for the whole tower, while the model contains only the main lattice. The
sources are secondary, not official.

References:
- Structurae: https://structurae.net/en/structures/tokyo-tower
- Great Towers: https://www.great-towers.com/tower/tokyo-tower
- Wikipedia: https://en.wikipedia.org/wiki/Tokyo_Tower
- japan-guide.com: https://www.japan-guide.com/e/e3009.html
- Japan Atlas: https://web-japan.org/atlas/architecture/arc08.html

Educational idealization, assumed properties, not a verified analysis of the actual structure.

## B3 note: joint rotation

At A = 0.05 m2 the solver's joint rotation is 0.0010014 rad against the hand
value of 0.001000 rad (0.14% difference). The hand solution neglects axial
deformation. With A = 50 m2 (axial deformation negligible) the solver matches
the hand value within 1e-3. Sway, reactions, moments and shears match the
hand values within 1e-3 at the real area. The 1e-3 tolerance for rotation at
the real area is pending instructor approval.
