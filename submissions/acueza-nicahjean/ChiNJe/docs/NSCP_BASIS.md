# NSCP 2015 Basis for the Tokyo Tower Solver

**Created:** 28 November 2026
**Source:** Christine's copy of NSCP 2015, Volume I, 7th Edition (page screenshots), transcribed and organised with Claude.
**Purpose:** Track every NSCP value used by the load generators, show where it came from, and keep assumptions visibly separate from code values.

> **Scope statement.** NSCP 2015 is used here as an *educational framework*. Tokyo Tower is located in Japan, so site parameters (zone, wind speed, soil, source type) are placeholders and do **not** represent the real hazard at the actual site. Nothing in this project is a code-compliance check, a design check or a safety assessment.

**Status legend:** `CONFIRMED` = read from our own NSCP pages. `ASSUMPTION` = our choice, documented. `PLACEHOLDER` = user-entered input with no verified basis. `NOT IMPLEMENTED` = listed as a limitation.

---

## 1. Loads and load combinations

| Item | Value | Section / table | Status |
|---|---|---|---|
| Strength combinations | 203-1: 1.4(D+F); 203-2: 1.2(D+F+T)+1.6(L+H)+0.5(Lr or R); 203-3: 1.2D+1.6(Lr or R)+(f1·L or 0.5W); 203-4: 1.2D+1.0W+f1·L+0.5(Lr or R); 203-5: 1.2D+1.0E+f1·L; 203-6: 0.9D+1.0W+1.6H; 203-7: 0.9D+1.0E+1.6H | 203.3.1 | CONFIRMED |
| Terms not used for the Tower | F, T, H set to zero | n/a | ASSUMPTION |
| f1 | 1.0 for places of public assembly, live loads over 4.8 kPa and garages; 0.5 otherwise. Use 1.0 for the decks. | 203.3.1 | CONFIRMED |
| Deck live load | 4.8 kPa (lobbies and platforms, assembly areas, exit facilities, dining rooms) | Table 205-1 | CONFIRMED |
| Where live load is applied | Deck and platform areas only | n/a | ASSUMPTION |
| Steel unit weight | Full table read: steel, cold-drawn 77.3 kN/m3 (wrought iron 75.4, cast iron 70.7). No separate hot-rolled structural steel line. Project uses 7850 kg/m3 x 9.815 m/s2 = 77.05 kN/m3 (0.3% below 77.3). | Table 204-1 | CONFIRMED (value differs slightly) |
| Occupancy categories | Category I includes structures and equipment in communication centers required for emergency response. Categories III, IV, V as listed. Assign the highest applicable category. | 103.1, Table 103-1 | CONFIRMED |

---

## 2. Seismic (Section 208)

### 2.1 Site and structure parameters

| Item | Value | Section / table | Status |
|---|---|---|---|
| Importance factor I | 1.50 (Cat I), 1.25 (Cat II), 1.00 (Cat III, IV, V) | Table 208-1 | CONFIRMED |
| **Occupancy used** | **Category I, I = 1.50** (conservative; Tower's emergency role not verified; Cat III/IV/V would give I = 1.00) | n/a | ASSUMPTION |
| Zone factor Z | 0.20 (Zone 2), 0.40 (Zone 4) | 208.4.4.1, Table 208-3 | CONFIRMED |
| **Zone used** | **Zone 4, Z = 0.40** | n/a | PLACEHOLDER |
| Soil profile SD | Stiff soil, Vs 180 to 360 m/s | Table 208-2 | CONFIRMED |
| **Soil used** | **SD** | n/a | ASSUMPTION |
| Seismic source types | A, B, C | Table 208-4 | CONFIRMED |
| Near-source factors Na, Nv | 1.0 for source type C, or at the larger distances | Tables 208-5, 208-6 | CONFIRMED |
| **Na, Nv used** | **1.0** | n/a | PLACEHOLDER |
| Ca (soil SD) | 0.28 at Z = 0.2; 0.44·Na at Z = 0.4 | Table 208-7 | CONFIRMED |
| Cv (soil SD) | 0.40 at Z = 0.2; 0.64·Nv at Z = 0.4 | Table 208-8 | CONFIRMED |
| R and Omega_o | R = 2.9, Omega_o = 2.0 (trussed towers, freestanding or guyed) | Table 208-12, row 4 | CONFIRMED |
| Seismic dead load W | Total dead load plus permanent equipment. The 25% live load rule applies only to storage and warehouses. | 208.5 | CONFIRMED |
| **W used** | Self-weight from the model plus any user-entered superimposed dead load | n/a | ASSUMPTION |

### 2.2 Base shear

| Equation | Expression | Section | Status |
|---|---|---|---|
| 208-8 | V = Cv·I·W / (R·T) | 208.5.2.1 | CONFIRMED |
| 208-9 (upper limit) | V <= 2.5·Ca·I·W / R | 208.5.2.1 | CONFIRMED |
| 208-10 (building minimum) | V >= 0.11·Ca·I·W | 208.5.2.1 | CONFIRMED |
| 208-11 (building, Zone 4) | V >= 0.8·Z·Nv·I·W / R | 208.5.2.1 | CONFIRMED |
| **208-25 (non-building minimum)** | **V >= 0.56·Ca·I·W** | 208.8.5 | CONFIRMED, governs |
| **208-26 (non-building, Zone 4)** | **V >= 1.6·Z·Nv·I·W / R** | 208.8.5 | CONFIRMED |

Section 208.8.5 says the total design base shear from 208.5.2 shall not be less than 208-25 and, for Zone 4, 208-26. The Tower is a non-building structure, so these govern.

### 2.3 Period, vertical distribution, earthquake load, drift

| Item | Value | Section | Status |
|---|---|---|---|
| Period T | T = Ct·(hn)^(3/4), Ct = 0.0488 for "all other buildings" (Eq. 208-12) | 208.5.2.2 | CONFIRMED (a building formula) |
| **T used** | 3.25 s at hn = 270 m; 3.81 s at hn = 333 m | n/a | ASSUMPTION |
| Top force Ft | Ft = 0.07·T·V (208-16); not more than 0.25V; may be zero if T <= 0.7 s | 208.5.2.3 | CONFIRMED |
| Distribution | Fx = (V - Ft)·wx·hx / sum(wi·hi) (208-17); V = Ft + sum(Fi) (208-15) | 208.5.2.3 | CONFIRMED |
| Earthquake load | E = rho·Eh + Ev (208-18); Em = Omega_o·Eh (208-19) | 208.6.1 | CONFIRMED |
| Eh | Base shear V | 208.6.1 | CONFIRMED |
| Vertical component Ev | Ev = 0.5·Ca·I·D (strength design) | 208.6.1 | CONFIRMED |
| rho | Between 1.0 and 1.5; equal to 1.0 when calculating drift | Eq. 208-20 | CONFIRMED |
| **rho used** | **1.0** | n/a | ASSUMPTION |
| Drift, elastic | Delta_s from a static elastic analysis under the design forces | 208.6.4.1 | CONFIRMED |
| Drift, maximum inelastic | Delta_M = 0.7·R·Delta_s (208-21), i.e. 2.03·Delta_s for R = 2.9 | 208.6.4.2 | CONFIRMED |
| Storey drift limit | 0.020 x storey height for T >= 0.7 s (0.025 for T < 0.7 s) | 208.6.5.1 | CONFIRMED |

### 2.4 Hand-check results (placeholders as above)

Zone 4, soil SD, Na = Nv = 1.0, R = 2.9, T = 3.25 s.

| Check | I = 1.50 | I = 1.00 |
|---|---|---|
| 208-8: Cv·I/(R·T) | 0.102 W | 0.068 W |
| 208-9 cap: 2.5·Ca·I/R | 0.569 W | 0.379 W |
| 208-25: 0.56·Ca·I | **0.370 W** | **0.246 W** |
| 208-26: 1.6·Z·Nv·I/R | 0.331 W | 0.221 W |
| **Governing V** | **0.370 W** (208-25) | **0.246 W** (208-25) |
| Ev = 0.5·Ca·I·D | 0.33 D | 0.22 D |
| Ft | 0.23 V at T = 3.25 s; 0.25 V (capped) at T = 3.81 s | same |

> **Correction note.** Earlier drafts used the *building* minimums (0.110 W and 0.166 W). These are wrong for a non-building structure and must not be used anywhere.

---

## 3. Wind (Section 207)

| Item | Value | Section / table | Status |
|---|---|---|---|
| Wind force on trussed towers | F = qz·G·Cf·Af (N) (Eq. 207D.5-1) | 207D.5 | CONFIRMED |
| Velocity pressure | qz = 0.613·Kz·Kzt·Kd·V^2 (N/m2, V in m/s) (Eq. 207D.3-1), evaluated at the centroid of Af | 207D.3.2 | CONFIRMED |
| Kd | 0.85 for trussed towers (triangular, square, rectangular) | Table 207A.6-1 | CONFIRMED |
| Terrain constants | B: alpha 7.0, zg 365.76 m. C: alpha 9.5, zg 274.32 m. D: alpha 11.5, zg 213.36 m. | Table 207A.9-1 | CONFIRMED |
| Kz | Kz = 2.01·(z/zg)^(2/alpha) for 4.5 m <= z <= zg. Table value check: Exposure C at 150 m gives 1.77. | Table 207B.3-1 notes | CONFIRMED |
| Exposure | Exposure C applies for all cases where B and D do not | 207A.7.3 | CONFIRMED |
| Exposure B requirement | For h > 18 m, roughness B must prevail upwind for the greater of 790 m or 20h (about 6.7 km at h = 333 m) | 207A.7.3, Fig. C207A.7-1 | CONFIRMED |
| Exposure D requirement | Roughness D upwind for the greater of 1500 m or 20h | 207A.7.3, Fig. C207A.7-2 | CONFIRMED |
| **Exposure used** | **C**, because B and D cannot be demonstrated for a site-less, 333 m structure | n/a | ASSUMPTION |
| Kzt | 1.0 if site conditions do not meet the speed-up conditions | 207A.8.2 | CONFIRMED |
| **Kzt used** | **1.0** | n/a | ASSUMPTION |
| Basic wind speed | Map in km/h, 3-second gust at 10 m, Exposure C, Category I. Speeds correspond to about 3% probability of exceedance in 50 years (MRI about 1700 years), PAGASA results. Linear interpolation between contours is permitted. This is a strength-level wind, consistent with W having a factor of 1.0 in Eq. 203-4 and 203-6. | Figure 207A.5-1C and notes | CONFIRMED (map) |
| **V used** | **Base case 270 km/h (75.0 m/s); sensitivity case 290 km/h (80.6 m/s)**, read from Figure 207A.5-1C near Manila. Labels were hard to read at the available resolution. The Tower is in Tokyo, not the Philippines, so these are placeholders. | n/a | PLACEHOLDER |
| Velocity pressure check (Exposure C, Kzt = 1, Kd = 0.85) | At 150 m (Kz = 1.77): 5.19 kPa (270 km/h), 5.99 kPa (290 km/h). At 270 m (Kz = 2.00): 5.87 kPa (270 km/h), 6.77 kPa (290 km/h). Pressure ratio 290/270 = 1.15. Formula check only, not a Tower result. | Eq. 207D.3-1 | Calculated |
| **Cf, square tower** | **Cf = 4.0·e^2 - 5.9·e + 4.0** | Figure 207D.5-2 | CONFIRMED |
| Cf, triangular tower | Cf = 3.4·e^2 - 4.7·e + 3.4 | Figure 207D.5-2 | CONFIRMED |
| Area Af | Solid area of one tower face projected on the plane of that face, for the segment considered | Figure 207D.5-2, note 1 | CONFIRMED |
| Solidity ratio e | Solid area / gross area of one tower face for the segment | Figure 207D.5-2, note 6 | CONFIRMED (definition) |
| **e used** | User-entered per height band (member sizes are unassigned) | n/a | PLACEHOLDER |
| Round members | Multiply Cf by 0.51·e^2 + 0.57, not more than 1.0 | Figure 207D.5-2, note 3 | CONFIRMED |
| Wind along a diagonal | Square tower: multiply by 1 + 0.75·e, not more than 1.2 | Figure 207D.5-2, note 4 | CONFIRMED |
| Gust factor | G = 0.85 is permitted for rigid structures (207A.9.1, 207A.9.4). Flexible or dynamically sensitive structures use Gf (Eq. 207A.9-10), which needs the natural frequency n1, damping and the resonant response factor R. | 207A.9 | CONFIRMED |
| Rigid / flexible definition | Rigid: fundamental frequency >= 1.0 Hz. Flexible: slender structure with fundamental frequency < 1.0 Hz. | Definitions (Chapter 2) | CONFIRMED |
| Tower classification | With our assumed T = 3.25 to 3.81 s (f = 0.26 to 0.31 Hz), the Tower is FLEXIBLE, so G = 0.85 is not the code value. Our T is a building-formula estimate, not a computed mode. | n/a | ASSUMPTION |
| **G used** | User-entered, default **0.85**, labelled "rigid-structure value, not valid for a flexible tower; Gf would be larger". Optional user-entered sensitivity value. Gf is not implemented (needs a computed natural frequency). | n/a | PLACEHOLDER, limitation |
| Kz above zg | Formula range ends at zg = 274.32 m; Tower top is about 333 m | n/a | ASSUMPTION: cap Kz at Kz(zg), flag as unverified |

**Cross-reference inconsistency in our copy:** the steps table (Table 207D.1-1) points to "Figure 207D.4-3" for trussed towers, but the actual figure is **Figure 207D.5-2**. Cite it by title: "Trussed Towers of All Heights".

**Example check of the formulas (not a Tower result):** e = 0.25 gives Cf = 2.78 for flat-sided members, 1.67 with the round-member factor, and a diagonal factor of 1.19. With V = 250 km/h (69.4 m/s), Exposure C, Kzt = 1, Kd = 0.85, qz at 150 m is about 4.45 kPa.

---

## 4. Limitations to state in the report

- The static force procedure is **not permitted by Section 208.4.8.2** for a Zone 4, Category I structure of this height (the static procedure is limited to regular structures under 75 m and the other listed cases). It is used here only as an educational simplification. The dynamic procedure (208.5.3) is **not implemented**.
- The gust-effect factor for a flexible structure (Gf, Eq. 207A.9-10) is not implemented. By the code's own definition (fundamental frequency below 1.0 Hz) the Tower is flexible, so the default G = 0.85 is a rigid-structure value and understates the wind force. Gf needs a computed natural frequency, which the solver does not produce.
- Accidental torsion, near-source site-specific studies and PDelta effects are not implemented.
- Interaction effects of non-structural elements (208.8.1.6) are not considered.
- Wind on ladders, lifts, lights and other appurtenances is not included (Figure 207D.5-2, note 5).
- Member design, capacity and demand/capacity ratios are not implemented.
- Tokyo Tower is not in the Philippines; Z, V, soil and source type are placeholders.

## 5. Still missing or optional

- Nothing blocking. Optional: re-read Figure 207A.5-1C at higher resolution near Manila Bay and replace the 270 km/h base case if a clearer value is found.
- Rest of Eq. 207A.9-12 to 207A.9-14 (Rh, RB, RL, N1), only needed if Gf is ever implemented.
