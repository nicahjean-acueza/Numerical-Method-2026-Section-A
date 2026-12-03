# D8 Antenna Investigation Summary

**Date:** 22 November 2026

**Status: INVESTIGATION ONLY - NOT APPROVED FOR DESIGN OR TRUSTED LC1**

## 1. Purpose

Record the verified connectivity and conceptual geometry extracted from the authoritative source datasets for the D8 investigation.

This document does not approve structural modifications or establish the stability or adequacy of the actual Tokyo Tower.

## 2. Source and verification

- Authoritative member records: 1941
- Extracted evidence records: 8
- Member IDs and endpoint pairs: source comparison passed
- Section and material assignments: source comparison passed
- Antenna endpoint coordinate verification: 16/16 endpoint checks passed; complete D8 evidence dataset: 96/96 checks passed
- Geometry validation: passed

## 3. Verified member connectivity

| ID | Start | End | Group | Length (m) |
|---:|---:|---:|---|---:|
| 1934 | 441 | 501 | ANTENNA_TRANSITION | 4.242641 |
| 1935 | 442 | 501 | ANTENNA_TRANSITION | 4.242641 |
| 1936 | 443 | 501 | ANTENNA_TRANSITION | 4.242641 |
| 1937 | 444 | 501 | ANTENNA_TRANSITION | 4.242641 |
| 1938 | 501 | 502 | ANTENNA_MAST | 16.000000 |
| 1939 | 502 | 503 | ANTENNA_MAST | 20.000000 |
| 1940 | 503 | 504 | ANTENNA_MAST | 18.000000 |
| 1941 | 504 | 505 | ANTENNA_MAST | 9.000000 |

## 4. Endpoint geometry and orientation

| ID | Start XYZ (m) | End XYZ (m) | Direction cosines (x, y, z) |
|---:|---|---|---|
| 1934 | (-3.0, -3.0, 270.0) | (0.0, 0.0, 270.0) | (0.7071067811865476, 0.7071067811865476, 0.0) |
| 1935 | (3.0, -3.0, 270.0) | (0.0, 0.0, 270.0) | (-0.7071067811865476, 0.7071067811865476, 0.0) |
| 1936 | (3.0, 3.0, 270.0) | (0.0, 0.0, 270.0) | (-0.7071067811865476, -0.7071067811865476, 0.0) |
| 1937 | (-3.0, 3.0, 270.0) | (0.0, 0.0, 270.0) | (0.7071067811865476, -0.7071067811865476, 0.0) |
| 1938 | (0.0, 0.0, 270.0) | (0.0, 0.0, 286.0) | (0.0, 0.0, 1.0) |
| 1939 | (0.0, 0.0, 286.0) | (0.0, 0.0, 306.0) | (0.0, 0.0, 1.0) |
| 1940 | (0.0, 0.0, 306.0) | (0.0, 0.0, 324.0) | (0.0, 0.0, 1.0) |
| 1941 | (0.0, 0.0, 324.0) | (0.0, 0.0, 333.0) | (0.0, 0.0, 1.0) |

## 5. Node incidence within the extracted ANTENNA members

| Node | Incident members | Count |
|---:|---|---:|
| 441 | 1934 | 1 |
| 442 | 1935 | 1 |
| 443 | 1936 | 1 |
| 444 | 1937 | 1 |
| 501 | 1934, 1935, 1936, 1937, 1938 | 5 |
| 502 | 1938, 1939 | 2 |
| 503 | 1939, 1940 | 2 |
| 504 | 1940, 1941 | 2 |
| 505 | 1941 | 1 |

## 6. Supplementary Numerical Investigation — Antenna Residual Mode

**Investigation date:** 22 November 2026  
**Evidence source:** Current idealized truss model diagnostic; production element and assembly implementation.

### 6.1 Residual mode isolation

The remaining one-dimensional antenna residual zero-mode subspace was isolated using the active reduced stiffness system.

The investigation identified seven active translational DOFs across nodes 501–505:

- Node 501: ux, uy, uz
- Nodes 502–505: uz only

The antenna subspace numerical rank was 1, with the following verification results:

| Verification | Result |
|---|---:|
| Outside-antenna leakage | 3.982721 × 10⁻¹⁶ |
| Platform orthogonality error | 5.100127 × 10⁻¹⁶ |
| Residual reconstruction error | 3.360106 × 10⁻¹⁶ |

The normalized mode coefficients show equal vertical translation at nodes 501–505, with negligible horizontal displacement.

### 6.2 Member compatibility

The member-level audit covered all eight antenna members.

**ANTENNA_TRANSITION (1934–1937)**

- All four members have effectively zero axial extension.
- All four exhibit a normalized transverse relative displacement magnitude of 1.0.
- Their direction cosine in the global vertical direction is zero.

**ANTENNA_MAST (1938–1941)**

- All four members have effectively zero axial extension.
- All four have effectively zero transverse relative movement.
- All five mast nodes translate together vertically.

### 6.3 Antenna-to-tower interface

The full-model incidence audit confirmed that nodes 441–444 each have six incident members:

- Two SHAFT_RING members
- One SHAFT_LEG member
- Two SHAFT_LATTICE members
- One ANTENNA_TRANSITION member

Node 501 connects to the four transition members and the first antenna mast member.

The antenna transition is therefore topologically connected to the surrounding shaft framing. The identified residual mode is not explained by a disconnected antenna joint.

### 6.4 Production element formulation

Inspection of `core/elements.py` and `core/solver.py` confirmed that the current production solver uses axial-only `Truss3D` elements.

The element formulation provides axial stiffness but does not provide bending or transverse shear stiffness. The global assembly inserts translational stiffness blocks only.

The mode is therefore consistent with the current idealized truss formulation: the horizontal transition members do not resist the antenna's vertical translation through axial deformation, while the vertical mast members translate together without relative axial deformation.

### 6.5 Investigation finding and limitations

**Finding:** The one-dimensional antenna residual mode is numerically explained by the horizontal transition-member geometry and the axial-only Truss3D formulation.

This is a model-level kinematic mechanism. It does not establish that the actual Tokyo Tower antenna connection lacks vertical restraint or is structurally deficient.

The investigation does not authorize artificial restraints, springs, member additions, releases, stiffness changes, or conversion to frame elements.

Supporting outputs:

- `output/D8_ANTENNA_RESIDUAL_MODE.csv`
- `output/D8_ANTENNA_MEMBER_COMPATIBILITY.csv`
- `output/D8_ANTENNA_INTERFACE_CONNECTIVITY.csv`

No production solver or baseline model changes were made. No trusted structural analysis was performed.

**Review status:** Supplementary numerical evidence for joint technical review by Nicah and Christine. D8 remains under INTERIM HOLD pending technical closure and approval.

## 7. Interpretation limits

- Coordinates are conceptual model geometry, not verified as-built survey data.
- Verified connectivity does not establish structural adequacy.
- No arbitrary members, springs, supports, releases, or stiffness changes are proposed or approved by this document.
- The original baseline remains unchanged.

## 8. Decision and review status

- Original conceptual model diagnostic remains UNSTABLE.
- Trusted real LC1 results remain blocked.
- This document is for joint review by Nicah and Christine.
- Any proposed provisional changes require separate documented structural justification and approval.

**Final status: INVESTIGATION ONLY - TECHNICAL CLOSURE PENDING.**
