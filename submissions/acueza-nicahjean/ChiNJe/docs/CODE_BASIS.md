# Code Basis (NSCP 2015, Volume I, 7th Edition)

Cline: implement **only** what is written here and in `docs/code/`. Never use values from memory.
Anything marked **VERIFY** must stay flagged in the code (`TODO: VERIFY AGAINST NSCP 2015`) and in the report.

Note: the seismic values below were read from page scans. **Check every coefficient against your own copy** before the defense.

## 1. Status of the extracted pages

| Topic | Section | Status |
|---|---|---|
| Load combinations | 203 | **INCOMPLETE.** Only page 2-10 received (203.1 general, 203.2 symbols). The combination formulas (203.3 strength, 203.4 allowable stress, 203.5 special seismic) are missing. |
| Wind loads | 207 | **NOT READABLE.** `nscp_wind.pdf` did not come through. Re-extract or re-upload. |
| Seismic loads | 208 | **Received** (pages 2-184 to 2-236). Used below. |
| Dead and live loads | 204, 205 | Not received. Needed for the deck live load. |
| Occupancy categories | Table 103-1 | Not received. Needed to choose the importance factor. |

## 2. Seismic: structure classification

| Item | Value | Source |
|---|---|---|
| Structure type | Non-building structure, trussed tower | 208.8.1.1, Table 208-12 item 4 |
| R | 2.9 | Table 208-12 |
| Omega_0 | 2.0 | Table 208-12 |
| Method | Equivalent static (Section 208.5.2) with the non-building minimums | 208.8.5 |
| Redundancy rho | 1.0 | 208.8.1.2 (non-building), 208.6.1 (drift) |

**VERIFY (applicability):** 208.4.8.3 item 1 requires the dynamic procedure for structures 75 m or more in height. 208.8.5 item 2 requires the dynamic procedure for irregular Category I and II structures that cannot be modeled as a single mass. Our tower is 333 m. We use the static procedure as a teaching exercise and state this in the report. Ask the instructor to confirm.

## 3. Seismic: site inputs

| Input | Value | Source |
|---|---|---|
| Site | Generic Philippine Zone 4 site (teaching exercise) | 208.4.4.1, Figure 208-1 |
| Zone factor Z | 0.40 | Table 208-3 |
| Soil profile | S_D (soil properties unknown) | 208.4.3 exception, 208.5.1.1 |
| Ca | 0.44 Na | Table 208-7 (S_D, Zone 4) |
| Cv | 0.64 Nv | Table 208-8 (S_D, Zone 4) |
| Near-source baseline | Na = 1.0, Nv = 1.0 (site 10 km or more from a Type A source for Na, 15 km or more for Nv, or a Type B/C source) | Tables 208-5, 208-6 |
| Near-source sensitivity run | Type A source within 2 km: Na = 1.5, Nv = 2.0 | Tables 208-5, 208-6 |
| Importance I | **1.00 provisional.** Choose the category from Table 103-1, then read I from Table 208-1 (1.50, 1.25 or 1.00). | Table 208-1 |

**VERIFY:** which fault is near the site and its source type (A, B or C) needs the PHIVOLCS mapping. The Philippine maps in the extracted pages do not label source types. Run both the baseline and the sensitivity case and report both.

## 4. Seismic: equations to implement

| Item | Equation | Section |
|---|---|---|
| Base shear | V = Cv I W / (R T) | 208-8 |
| Upper limit | V need not exceed 2.5 Ca I W / R | 208-9 |
| Minimum | V not less than 0.11 Ca I W | 208-10 |
| Zone 4 minimum | V not less than 0.8 Z Nv I W / R | 208-11 |
| Non-building minimum | V not less than 0.56 Ca I W | 208-25 (208.8.5 item 1) |
| Non-building Zone 4 minimum | V not less than 1.6 Z Nv I W / R | 208-26 |
| Total force | V = Ft + sum(Fi) | 208-15 |
| Top force | Ft = 0.07 T V. Not more than 0.25 V. Zero if T is 0.7 s or less. | 208-16 |
| Level force | Fx = (V - Ft) wx hx / sum(wi hi) | 208-17 |
| Period, Method A | T = Ct (hn)^(3/4). Ct = 0.0488 for "all other buildings". hn in m. | 208-12 |
| Period, Method B | T = 2 pi sqrt( sum(wi di^2) / (g sum(fi di)) ), g = 9.815 m/s2 | 208-14 |
| Earthquake load | E = rho Eh + Ev. Eh = V. Ev = 0.5 Ca I D. Em = Omega_0 Eh. | 208-18, 208-19, 208.6.1 |
| Drift amplification | Delta_M = 0.7 R Delta_S | 208-21 |

Rules:
- The period for a non-building structure is found by rational methods such as Method B (208.8.1.4). Our solver computes it from elastic deflections under the applied level forces.
- **VERIFY:** the 30 percent cap on Method B versus Method A (208.5.2.2) may apply. Report both values and the ratio.
- For drift only, 208.6.5.2 lets us skip the limits of Eq. 208-10 and 208-11 and the 30 percent cap on T.
- The two limits (208-10, 208-11) and the non-building minimums (208-25, 208-26) are all checked. The largest minimum governs.

## 5. Seismic weight and load direction

| Item | Rule | Source |
|---|---|---|
| Seismic weight W | Total dead load, plus the weight of permanent equipment, plus normal operating contents for non-building structures. No live load for the observation decks (the 25 percent rule applies to storage occupancies only). | 208.6.1, 208.8.1.3 |
| Direction | Apply 100 percent in one direction plus 30 percent in the perpendicular direction (both ways), because each tower leg is part of two intersecting lateral-force-resisting systems. Alternative: SRSS. | 208.7.1 |
| Accidental torsion | Not applied, because the tower has no rigid diaphragms. **VERIFY** with the instructor. | 208.5.1.3, 208.5.1.4 |
| Vertical component | Ev = 0.5 Ca I D added to dead load effect | 208.6.1 |

## 6. Seismic: displacement and drift

| Item | Rule | Source |
|---|---|---|
| Elastic drift | Delta_S from the static analysis with the design seismic forces | 208.6.4.1 |
| Maximum inelastic drift | Delta_M = 0.7 R Delta_S = 2.03 Delta_S | 208-21 |
| Drift limits (0.025 or 0.020 of storey height) | **Do not apply** to non-building structures. Report Delta_M / level height for information only. | 208.8.1.5 |
| P-delta check | Not required if the drift ratio is 0.02 / R or less (Zone 4). With R = 2.9 this is 0.00690. | 208.6.3, 208.8.1.5 |

## 7. Seismic hand checks (use as test values)

Inputs: Z = 0.40, I = 1.00, R = 2.9, S_D, Zone 4. These are hand-calculated from the formulas above. Re-do them on paper.

**Baseline (Na = Nv = 1.0): Ca = 0.44, Cv = 0.64**

| Equation | Value (fraction of W) |
|---|---|
| 208-8 | 0.22069 / T (T = 3.804 s gives 0.05802) |
| 208-9 upper limit | 0.37931 |
| 208-10 minimum | 0.04840 |
| 208-11 minimum | 0.11034 |
| 208-25 minimum | **0.24640** |
| 208-26 minimum | 0.22069 |
| **Governing V** | **0.2464 W** (208-25) |
| Ev | 0.22 D |
| P-delta threshold | 0.006897 |
| Method A period for hn = 333 m | T = 0.0488 x 333^0.75 = 3.80 s |
| Ft at T = 3.80 s | 0.07 T = 0.266, so capped at **0.25 V** |

**Sensitivity (Type A source within 2 km: Na = 1.5, Nv = 2.0): Ca = 0.66, Cv = 1.28**

| Equation | Value (fraction of W) |
|---|---|
| 208-8 at T = 3.804 s | 0.11603 |
| 208-9 upper limit | 0.56897 |
| 208-25 minimum | 0.36960 |
| 208-26 minimum | **0.44138** |
| **Governing V** | **0.4414 W** (208-26) |

Insight: for this tower the non-building minimums govern, so the base shear is almost independent of the computed period. The period still controls Ft and the report must say this.

## 8. Wind (pending)

The wind pages are missing, so **nothing is decided yet**. Cline must not implement wind until `docs/code/nscp_wind` is readable and the items below are filled in from it.

Find these in Section 207 and record the section or table number for each:

- Basic wind speed and the map or table for the chosen site
- Exposure categories and the one chosen (with the reason)
- Importance factor and occupancy category
- Directionality, topographic and gust-effect factors
- Velocity pressure equation
- Force coefficient for trussed towers or open lattice frameworks, and how solidity is defined
- Wind direction and load case rules for towers (square tower, diagonal wind)

## 9. Load combinations (pending)

Only page 2-10 was received. Section 203.1 says buildings, towers and other vertical structures shall resist the combinations of 203.3, 203.4 and 203.5, and that all applicable loads including both earthquake and wind must be considered. The symbols are D, E, Em, F, H, L, Lr, P, R, T and W.

Extract the pages that follow (203.3 strength design, 203.4 allowable stress design, 203.5 special seismic load). Cline must not guess the factors.

## 10. VERIFY list (keep in the report)

1. Static procedure for a 333 m tower (208.4.8.3 item 1, 208.8.5 item 2).
2. Importance factor, from Table 103-1.
3. Near-source factors: fault distance and source type for the chosen site.
4. 30 percent cap on Method B period for a non-building structure.
5. No accidental torsion (no rigid diaphragms).
6. Every table value read from the page scans, against your own copy.
7. NSCP applied to a Japanese structure as a teaching exercise.
