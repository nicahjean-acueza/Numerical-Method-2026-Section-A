# DATA AUDIT — Tokyo Tower Solver (Phase D1)

**Data source:** `data/raw/tokyo_tower/` (read-only; this audit does not modify source data)

## 1. Overview

| Item | Verified value |
|---|---:|
| Dataset classification | Conceptual geometry; **NOT AS-BUILT** and **NOT ANALYSIS-READY** |
| Nodes | **505** |
| Members | **1,941** |
| Support locations | **16** |
| Connected components | **1** |
| Isolated nodes | **0** |
| Duplicate node pairs | **0** |
| Zero-length members | **0** |
| Coordinate units | metres (m) |
| Global axes | Right-handed; X and Y horizontal, Z vertical/up |
| Origin | Ground level, Z = 0 m |
| Coordinate bounds | X: -40 to 40 m; Y: -40 to 40 m; Z: 0 to 333 m |

**Source files reviewed:** `README.md`, `model_metadata.json`, `validation.json`, `nodes.csv`, `members.csv`, `supports.csv`, and `visual_context.csv`, located in `data/raw/tokyo_tower/`.

The model represents a conceptual interpretation of Tokyo Tower. Some dimensions, bracing, platform details, and transitions were visually inferred. It is not a surveyed or as-built structural model.

## 2. Node geometry status

| Geometry status | Node count |
|---|---:|
| `CONCEPTUAL_INTERPOLATION` | **505** |
| **Total** | **505** |

All 505 nodes in the FEM node set are classified as `CONCEPTUAL_INTERPOLATION`. No `VISUAL_ONLY` nodes or other geometry-status values occur in `nodes.csv`.

## 3. Node elevations

The node data contains **54 distinct Z elevations**, accounting for all 505 nodes.

| Z (m) | Node count | Notes |
|---:|---:|---|
| 0.000 | 16 | Support locations |
| 7.500 | 16 | |
| 15.000 | 16 | |
| 22.500 | 16 | |
| 30.000 | 16 | |
| 37.500 | 16 | |
| 41.250 | 4 | |
| 45.000 | 16 | |
| 52.500 | 16 | |
| 60.000 | 16 | |
| 62.917 | 4 | |
| 66.667 | 16 | |
| 73.333 | 16 | |
| 80.000 | 16 | |
| 83.333 | 4 | |
| 86.667 | 16 | |
| 93.333 | 16 | |
| 100.000 | 16 | |
| 103.333 | 4 | |
| 106.667 | 16 | |
| 113.333 | 16 | |
| 120.000 | 16 | |
| 123.333 | 4 | |
| 126.667 | 16 | |
| 133.333 | 16 | |
| 140.000 | 16 | |
| 141.167 | 4 | |
| 145.000 | 24 | Platform footprint |
| 149.000 | 8 | |
| 149.500 | 4 | |
| **150.000** | **24** | **Reference main deck elevation** |
| 154.000 | 4 | |
| 157.500 | 4 | |
| 165.000 | 4 | |
| 172.500 | 4 | |
| 180.000 | 4 | |
| 187.500 | 4 | |
| 195.000 | 4 | |
| 202.500 | 4 | |
| 210.000 | 4 | |
| 216.667 | 4 | |
| 223.333 | 4 | |
| 230.000 | 4 | |
| 236.667 | 4 | |
| 243.333 | 4 | |
| **250.000** | **8** | **Reference top deck elevation** |
| 254.000 | 4 | |
| 256.667 | 4 | |
| 263.333 | 4 | |
| **270.000** | **5** | Top structure / antenna transition level |
| 286.000 | 1 | |
| 306.000 | 1 | |
| 324.000 | 1 | |
| **333.000** | **1** | **Tower top** |
| **Total** | **505** | **54 distinct elevations** |

The reference metadata gives a main deck elevation of 150 m, a top deck elevation of 250 m, and an overall tower height of 333 m. The matching node elevations are shown above. Elevation matches do not independently validate the detailed geometry.

## 4. Member groups and lengths

Member lengths were recomputed as straight-line Euclidean distances between each member's start-node and end-node coordinates. Percentages are calculated against the final totals: 1,941 members and 20,254.22616 m.

| Member group | Count | Count (%) | Total length (m) | Length (%) |
|---|---:|---:|---:|---:|
| `ANTENNA_MAST` | 4 | 0.21% | 63.000 | 0.31% |
| `ANTENNA_TRANSITION` | 4 | 0.21% | 16.971 | 0.08% |
| `FACE_FRAME_CONNECTION` | 4 | 0.21% | 4.040 | 0.02% |
| `FACE_HORIZONTAL` | 28 | 1.44% | 1,192.800 | 5.89% |
| `LEG_LATTICE` | 704 | 36.27% | 6,918.272 | 34.16% |
| `LEG_RING` | 368 | 18.96% | 2,541.867 | 12.55% |
| `MAIN_FACE_BRACE` | 112 | 5.77% | 2,441.918 | 12.06% |
| `MAIN_LEG` | 352 | 18.13% | 2,474.718 | 12.22% |
| `PLATFORM` | 88 | 4.53% | 1,033.994 | 5.11% |
| `SHAFT_LATTICE` | 136 | 7.01% | 2,096.728 | 10.35% |
| `SHAFT_LEG` | 68 | 3.50% | 482.848 | 2.38% |
| `SHAFT_RING` | 72 | 3.71% | 980.000 | 4.84% |
| `SHAFT_TRANSITION` | 1 | 0.05% | 7.071 | 0.03% |
| **Total** | **1,941** | **100.00%** | **20,254.226** | **100.00%** |

**Interpretation and limitations:**
- Group counts sum to 1,941 members.
- The unrounded total straight-line length is approximately 20,254.22616 m.
- Lengths are geometric endpoint distances. They are **not fabrication lengths**, cut lengths, or steel quantities.
- Percentages are rounded for display and are based on the same verified totals.

## 5. Section and material assignments

| Property | Source-data status |
|---|---|
| `section_id` | All 1,941 members: `UNASSIGNED` |
| `material_id` | All 1,941 members: `UNASSIGNED` |

The source dataset does not define member section properties or material properties. These must be assigned separately before a physically meaningful structural analysis can be performed.

**Possible future baseline (proposal only; not source data):**
- Material: structural steel, with a proposed elastic modulus E = 200 GPa, shear modulus G = 76.9 GPa, and density = 7,850 kg/m³.
- Sections: a proposed CHS (circular hollow section) assignment by member group, with sizes still to be determined and verified.

These proposed values are engineering inputs to be reviewed, not facts extracted from the Tokyo Tower CSV files. The source members remain `UNASSIGNED`.

## 6. Support locations and restraints

The 16 support locations in `supports.csv` were checked against the node coordinates. All are at Z = 0 m.

| Support node ID | X (m) | Y (m) | Z (m) | Source restraint | Source status |
|---:|---:|---:|---:|---|---|
| 1 | -40.0 | -40.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 2 | -31.0 | -40.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 3 | -31.0 | -31.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 4 | -40.0 | -31.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 5 | 31.0 | -40.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 6 | 40.0 | -40.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 7 | 40.0 | -31.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 8 | 31.0 | -31.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 9 | 31.0 | 31.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 10 | 40.0 | 31.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 11 | 40.0 | 40.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 12 | 31.0 | 40.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 13 | -40.0 | 31.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 14 | -31.0 | 31.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 15 | -31.0 | 40.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |
| 16 | -40.0 | 40.0 | 0.0 | `TBD` | `CONCEPTUAL_SUPPORT_LOCATION_ONLY` |

**Important distinction:** The source restraints are `TBD`. A pinned baseline restraining the three translations (ux, uy, uz) at all 16 locations is a proposed analysis assumption only. It is not supplied by the source dataset and must be recorded as an explicit model configuration if adopted.

## 7. Duplicate and disconnected-node checks

| Check | Result |
|---|---|
| Duplicate node-coordinate pairs | None reported |
| Connected components | 1 |
| Isolated nodes | 0 |
| All nodes included in the connected component | Yes |

These are geometric/connectivity checks based on the supplied node and member incidence data. They do not establish stiffness, structural stability, or engineering adequacy.

## 8. Zero-length member check

| Check | Result |
|---|---|
| Zero-length members | 0 |

No zero-length members were reported by the supplied geometry validation. Member length calculations use the coordinates of the referenced start and end nodes.

## 9. Simple Maxwell count — limited interpretation

For a proposed 3D pin-jointed/truss-style count using three translational degrees of freedom per node and assuming three translational restraints at each of the 16 support locations:

| Quantity | Calculation | Value |
|---|---:|---:|
| Translational degrees of freedom | 3 × 505 | 1,515 |
| Members | | 1,941 |
| Assumed translational support restraints | 3 × 16 | 48 |
| Members plus assumed restraints | 1,941 + 48 | 1,989 |
| Simple count surplus | 1,989 − 1,515 | **474** |

This is only a simple count-based necessary-condition check under the stated truss-style assumptions. A surplus of 474 does **not** prove that the structure is stable, free of mechanisms, or correctly restrained. Conversely, this count alone does not identify the location or nature of any instability. Actual stability assessment requires the appropriate element formulation, boundary conditions, and analysis of the assembled structural system (including rank/mechanism checks as appropriate). The source support restraints are `TBD`; the 48-restraint figure is an assumption for this illustrative count, not source data.

Do not report this count as a stability pass.

## 10. Antenna mast and platform membership

**Antenna mast (`ANTENNA_MAST`):**
- 4 members, IDs 1938–1941.
- Connects nodes 501–505.
- Node elevations: 270, 286, 306, 324, and 333 m.
- Total straight-line length: 63.000 m.

**Antenna transition (`ANTENNA_TRANSITION`):**
- 4 members, IDs 1934–1937.
- Connects nodes 441–444 to node 501.
- All five referenced nodes are at Z = 270 m.
- Total straight-line length: approximately 16.971 m.

**Platform (`PLATFORM`):**
- 88 members.
- 68 connected node IDs: 337–376 and 429–468.
- Spans multiple elevations, including 145–154 m and 250–254 m.
- The platform node membership described here is inferred from members carrying the `PLATFORM` group value; a separate node-membership field is not stored in the source data.

**Shaft transition (`SHAFT_TRANSITION`):**
- 1 member.
- Connects node 365 at (7, 7, 150) m to node 367 at (12, 12, 150) m.
- Straight-line length: approximately 7.071 m.

Group-based membership is a classification inferred from the `group` field in `members.csv`; it should not be mistaken for an independently stored node classification.

## 11. Visual context — excluded from FEM incidence

| Property | Verified value |
|---|---|
| Source file | `visual_context.csv` |
| Entity count | **197** |
| Columns | `x1_m, y1_m, z1_m, x2_m, y2_m, z2_m, status` |
| Status | `VISUAL_ONLY_NOT_FEM` |
| Coordinate bounds | X: -17 to 17 m; Y: -17 to 17 m; Z: 145 to 333 m |
| Unique endpoint coordinates | **128** |
| Endpoint coordinates coinciding with FEM node coordinates | **4** |
| Visual entities with at least one matching endpoint | **8** |

The four coincident endpoint coordinates are:
- (-17, -17, 145) m — FEM node 445
- (-17, 17, 145) m — FEM node 448
- (17, -17, 145) m — FEM node 446
- (17, 17, 145) m — FEM node 447

The eight visual entities with at least one matching endpoint comprise four horizontal outline segments at Z = 145 m and four vertical outline segments extending from Z = 145 m to Z = 153 m at X/Y = ±17 m.

These coordinate overlaps do not establish shared FEM node IDs or member connectivity. The visual-context entities remain classified `VISUAL_ONLY_NOT_FEM` and are excluded from the FEM member-incidence model.

## 12. Missing information and audit conclusion

| Item | Source-data status / implication |
|---|---|
| Material definitions (E, G, density, etc.) | Missing; all member `material_id` values are `UNASSIGNED` |
| Section properties (A, I, dimensions, etc.) | Missing; all member `section_id` values are `UNASSIGNED` |
| Support restraints | `TBD`; support entries identify conceptual locations only |
| Loads (self-weight, live, wind, seismic, etc.) | Not supplied in the audited geometry dataset |
| Separate node-level platform/deck membership | Not stored; group membership is inferred from member groups |
| As-built geometry confirmation | Not supplied; model is conceptual and visually inferred |
| Structural stiffness/stability/mechanism assessment | Not established by the geometric validation |
| Engineering adequacy or code compliance | Not established by this data audit |

**Audit conclusion:** The supplied Tokyo Tower dataset passes the reported basic geometry and incidence checks: 505 nodes, 1,941 members, 16 conceptual support locations, one connected component, no isolated nodes, no duplicate node pairs, and no zero-length members. The independent data recomputation also confirms 54 elevation levels and a total straight-line member length of approximately 20,254.226 m.

The dataset remains **geometry-only, conceptual, and not analysis-ready**. Materials, sections, loads, and actual support restraints must be defined explicitly before structural analysis. Any proposed baseline values or support assumptions must be identified as analysis inputs rather than source-data facts. Geometric connectivity PASS does not prove structural stability or engineering adequacy.

---

## 13. Follow-up readiness audit update — 24 November 2026

A separate run of `audit_model_readiness.py` on 24 November completed successfully (the earlier NameError was no longer present in the inspected source). The readiness audit reconfirmed:

- 505 nodes, 1,941 members and 16 support records;
- no duplicate IDs, invalid coordinates, unknown endpoints, invalid member lengths, or invalid support references were reported;
- all 13 member groups have the current provisional group-ratio definitions;
- 1,941 section assignments and 1,941 material assignments remain unassigned;
- no unknown section/material references were reported (because assignments are unassigned rather than unknown);
- all 1,941 members have incomplete basic assigned properties (area, elastic modulus and density);
- all 16 source restraint labels remain unresolved and are marked `CONCEPTUAL_SUPPORT_LOCATION_ONLY`;
- readiness metadata is not set and `analysis_config` is absent;
- final disposition: **BLOCKED — NOT A TRUSTED ANALYSIS MODEL**.

The audit wrote `output/member_property_assignment_audit.csv`. This follow-up did not modify source model files or run structural analysis.

**Interpretation:** the geometry/connectivity audit passes its stated checks, while the material/section/support/readiness audit still blocks trusted analysis. A passing geometry audit is not a stability or structural adequacy pass.
