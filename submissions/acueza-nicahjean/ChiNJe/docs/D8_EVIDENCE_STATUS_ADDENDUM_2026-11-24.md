# D8 Evidence Status Addendum

**Updated:** 24 November 2026  
**Disposition:** **INTERIM HOLD — NOT CLOSED**

## 1. What has advanced since the 22 November joint review

Two scoped reproducibility packages were prepared:

- `D8_ANTENNA_EVIDENCE_PACKAGE.zip`
- `D8_PLATFORM_EVIDENCE_PACKAGE.zip`

Each contains the same shared investigation source script and a scoped set of input/evidence arrays and reports. Nicah extracted and ran both packages independently in separate folders. Both runs required the expected output directories to exist; after creating them, both scripts exited successfully.

Reported verification:

- ANTENNA package: 56 archive entries; PLATFORM package: 68 archive entries.
- Each package contained 41 manifested source files; all 41 SHA-256 checks matched in each package, and the source hashes matched between the two copies.
- Both reproduced the same model counts: 505 nodes, 1,941 members, 1,467 free translations, 16 direct-zero directions, 56 active zero modes and 27D platform subspace.
- The antenna analysis reproduced a rank-1 residual antenna mode over seven active antenna DOFs; vector norm and leakage/orthogonality checks were reported near machine precision. Compatibility checks for members 1934–1941 matched the archived classification.
- The platform analysis reproduced a 27D platform subspace and three mutually orthogonal rank-9 paired subspaces. Projector-based comparisons agreed to small numerical errors.

## 2. Important reproducibility limitation

The two scoped packages use the same shared investigation script (`audit_d8_platform_relative_motion.py`). Nicah's reruns provide independent execution/reproduction of the supplied method and package contents, but they are **not independent implementations** of the mathematics. This distinction must remain explicit in the final report.

The platform reports also identify near-repeated singular values for some extracted representative modes. Consequently, some individual basis vectors and orientation-dependent rigid-motion fractions may differ between runs even when the underlying subspace/projectors agree. Compare subspaces/projectors for repeated singular values rather than treating raw basis-vector differences as evidence of different physical behavior.

## 3. Current technical interpretation

The evidence remains consistent with the documented limitations of the current conceptual truss-only representation:

- Platform horizontal members do not provide axial stiffness against vertical translation at the affected nodes under a truss-only idealization.
- The vertical antenna mast chain provides axial stiffness along global Z but not transverse axial stiffness in X/Y at the upper nodes under a truss-only idealization.
- These are findings about the current FEM idealization and diagnostic assumptions. They are not statements about the actual Tokyo Tower's structural safety or stability.

The 16 direct zero-stiffness directions remain included within the 72 total zero-energy modes. Do not count these as 88 separate modes.

## 4. Still required before D8 closure

1. Joint review of the raw platform and antenna evidence, not only the summary reports.
2. Confirm all-member incidence at platform nodes 353–356 and 373–376 against the authoritative complete `members.csv`, separating PLATFORM records from other groups.
3. Confirm all-member incidence at antenna nodes 501–505 against the full 1,941-row member table, not only ANTENNA_MAST and ANTENNA_TRANSITION records.
4. Review the full mode/basis/projector evidence, thresholds, code revision and exact run command together.
5. Document candidate hypotheses and rejected alternatives, if any, only in separately named provisional copies. No hypothesis is adopted by numerical stability alone.
6. Record both reviewers' conclusions and dates in the controlled D8 decision record.

## 5. Restrictions remain unchanged

- Preserve the original 505-node / 1,941-member Tower baseline.
- Retain the `UNSTABLE` diagnostic result under the stated assumptions.
- Do not add arbitrary members, springs, supports, releases or frame stiffness, and do not remove members to force stability.
- Do not publish trusted real Tower LC1 results while D8 and the source support/property/load gates remain open.

**Safe conclusion:** reproducibility evidence has improved materially, but D8 is still an interim HOLD. No production model change or trusted Tower analysis is authorized by this addendum.
