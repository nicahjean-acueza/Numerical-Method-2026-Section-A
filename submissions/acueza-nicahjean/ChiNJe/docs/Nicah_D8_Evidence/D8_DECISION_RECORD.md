\*\*# D8 Decision Record — Tokyo Tower Conceptual Structural Model\*\*







\*\*\\\*\\\*Record date:\\\*\\\*\*\* 22 November 2026  \\

\*\*\\\*\\\*Decision status:\\\*\\\*\*\* \*\*\\\*\\\*INTERIM HOLD — AGREED IN PRINCIPLE; technical investigation remains open\\\*\\\*\*\*  \\

\*\*\\\*\\\*Applies to:\\\*\\\*\*\* Original conceptual Tokyo Tower FEM baseline (505 nodes, 1,941 members)







\*\*## 1. Purpose\*\*







Record the joint modeling decision following the tower stability diagnostic. This is a project-level decision about how to handle the current conceptual model. It is \*\*\\\*\\\*not\\\*\\\*\*\* a certification or engineering assessment of the actual Tokyo Tower.







\*\*## 2. Decision\*\*







1\\. \*\*\\\*\\\*Preserve the original baseline unchanged.\\\*\\\*\*\* Do not alter its nodes, member incidence, member types, supports, or stiffness to force a stable result.\\

2\\. \*\*\\\*\\\*Retain the current diagnostic conclusion: \\`UNSTABLE\\\\\\\\`.\\\*\\\*\*\* Report it as the result for the current conceptual model and stated diagnostic assumptions.\\

3\\. \*\*\\\*\\\*Block trusted real LC1 (self-weight) analysis/results for the original tower model\\\*\\\*\*\* while the stability issue and model representation remain unresolved. Do not present mock results as actual analysis results.\\

4\\. Investigate the \*\*\\\*\\\*platform regions\\\*\\\*\*\* and \*\*\\\*\\\*antenna mast\\\*\\\*\*\* separately using clearly named provisional copies. These copies are for investigation/sensitivity studies only and are not approved production models.\\

5\\. Do not add arbitrary members, springs, frame stiffness, supports, or releases; do not remove existing members merely to make a provisional model stable. Any proposed change must have a documented structural basis and be reviewed before it is accepted.







\*\*## 3. DOF accounting — confirmed distinction\*\*







The stability diagnostic used 6 nominal DOFs per node for 505 nodes, giving 3,030 nominal DOFs.







\\| DOF category | Count | Meaning |\\

\\|---|---:|---|\\

\\| User-imposed translational restraints | 48 | Three translations (\\`ux\\\\\\\\`, \\`uy\\\\\\\\`, \\`uz\\\\\\\\`) at each of 16 base support nodes (IDs 1–16) |\\

\\| Automatically restrained rotational DOFs | 1,515 | Three rotational DOFs (\\`rx\\\\\\\\`, \\`ry\\\\\\\\`, \\`rz\\\\\\\\`) at each of 505 truss-only nodes; removed numerically because truss elements do not provide rotational stiffness |\\

\\| Free translational DOFs | 1,467 | Translational DOFs retained for the free-system stability diagnostic |







\*\*\\\*\\\*Important qualification:\\\*\\\*\*\* The 48 translational restraints are a pinned-support \*\\\*diagnostic assumption\\\*\* applied in memory. The source dataset marks the actual support restraints as \\`TBD\\\\\\\\`. The 1,515 rotational DOFs are numerical treatment of inactive truss DOFs; they do \*\*\\\*\\\*not\\\*\\\*\*\* establish physical rotational fixity at all nodes.







\*\*## 4. Current diagnostic evidence\*\*







\\- Nodes: 505\\

\\- Members: 1,941\\

\\- Conceptual support locations: 16\\

\\- Diagnostic placeholder properties: \\`E = 200 GPa\\\\\\\\`, \\`A = 0.01 m²\\\\\\\\`, applied in memory for the stability diagnostic only\\

\\- Direct zero-stiffness directions: 16\\

\\- Total zero-energy modes: 72\\

\\- Soft modes: 0\\

\\- Unresolved modes: 0\\

\\- Negative modes: 0\\

\\- Diagnostic conclusion: \*\*\\\*\\\*UNSTABLE\\\*\\\*\*\*







The 16 direct zero-stiffness directions are included within the 72 total zero-energy modes. Do not describe them as 72 separate defective members or nodes.







\*\*## 5. Separate areas for investigation\*\*







\*\*### 5.1 Platform regions\*\*







Diagnostic observations:







\\- Nodes 353, 354, 355, 356 at approximately \\`Z = 145 m\\\\\\\\` have a direct zero-stiffness \\`uz\\\\\\\\` direction.\\

\\- Nodes 373, 374, 375, 376 at approximately \\`Z = 150 m\\\\\\\\` have a direct zero-stiffness \\`uz\\\\\\\\` direction.\\

\\- The affected nodes are associated with the \\`PLATFORM\\\\\\\\` member group in the conceptual dataset.\\

\\- The source audit identifies 88 \\`PLATFORM\\\\\\\\` members and 68 connected node IDs (337–376 and 429–468), with platform geometry spanning approximately 145–154 m and 250–254 m.







\*\*\\\*\\\*Still required:\\\*\\\*\*\* Extract every \\`PLATFORM\\\\\\\\` member incident to nodes 353–356 and 373–376 from the authoritative \\`members.csv\\\\\\\\`, including exact member IDs, both endpoint node IDs, coordinates, lengths, and member orientations. Do not infer unlisted IDs.







\*\*\\\*\\\*Interpretation limit:\\\*\\\*\*\* A horizontal-only connected truss arrangement has no axial stiffness for vertical nodal movement. This diagnoses the current idealization; it does not prove which real platform/deck elements are missing or how the actual tower transfers these forces.







\*\*### 5.2 Antenna mast and transition\*\*







Source-audit information:







\\- \\`ANTENNA\\\\\\\_MAST\\\\\\\\`: members 1938–1941, connecting nodes 501–505; node elevations are 270, 286, 306, 324, and 333 m.\\

\\- \\`ANTENNA\\\\\\\_TRANSITION\\\\\\\\`: members 1934–1937, connecting nodes 441–444 to node 501 at approximately \\`Z = 270 m\\\\\\\\`.\\

\\- Nodes 502–505 have direct zero-stiffness directions in both \\`ux\\\\\\\\` and \\`uy\\\\\\\\`.\\

\\- Nodes 502–505 have 2, 2, 2, and 1 connected members respectively in the current FEM model.







\*\*\\\*\\\*Still required:\\\*\\\*\*\* Extract exact endpoint pairs, coordinates, lengths, orientations, and all incident members for nodes 501–505 from \\`members.csv\\\\\\\\`. Review whether the existing transition and mast idealization represents the structural support/bracing system. Any external frame, horizontal connection, or damper described in reference material must be mapped to reliable source evidence before it is represented in a provisional model.







\*\*\\\*\\\*Interpretation limit:\\\*\\\*\*\* The diagnostic identifies a limitation in the current simplified antenna representation. It does not establish that the real Tokyo Tower antenna mast is unstable.







\*\*## 6. Model and result controls\*\*







\\- Keep the original baseline immutable during the investigations.\\

\\- Give every provisional copy an explicit name, revision/date, and purpose (e.g. \\`D8\\\\\\\_PLATFORM\\\\\\\_INVESTIGATION\\\\\\\_ONLY\\\\\\\\` and \\`D8\\\\\\\_ANTENNA\\\\\\\_INVESTIGATION\\\\\\\_ONLY\\\\\\\\`).\\

\\- Record every change from baseline in a change log: source/evidence, reason, affected node/member IDs, changed formulation or connectivity, expected effect, and test result.\\

\\- Never overwrite baseline files with provisional files.\\

\\- Label all provisional outputs \*\*\\\*\\\*INVESTIGATION ONLY — NOT APPROVED FOR DESIGN OR TRUSTED LC1\\\*\\\*\*\*.\\

\\- Do not claim that numerical stability alone proves structural adequacy, code compliance, or safety.







\*\*## 7. Conditions before D8 can be closed technically\*\*







D8 remains open until:







1\\. Exact incident member IDs and endpoint pairs are extracted for both areas.\\

2\\. Nicah and Christine review the incidence and available source/reference evidence together.\\

3\\. Any proposed provisional-model change has a defensible structural rationale and is explicitly documented as evidence-based or hypothetical.\\

4\\. The original baseline remains preserved and its diagnostic remains reproducible.\\

5\\. The joint record is updated with the selected representation, rejected alternatives, rationale, and approval date.







A stable provisional model is not, by itself, permission to run or report trusted real LC1 results. The model assumptions, properties, supports, solver behavior, equilibrium, and validation requirements must also be satisfied.







\*\*## 8. Immediate action owners\*\*







\\| Owner | Action | Status |\\

\\|---|---|---|\\

\\| Nicah | Extract exact \\`PLATFORM\\\\\\\\` incident member IDs and endpoint pairs for nodes 353–356 and 373–376 | Pending |\\

\\| Nicah | Extract all incident members and endpoint pairs for nodes 501–505, including mast and transition groups | Pending |\\

\\| Nicah | Preserve GUI baseline; continue targeted Analyze-workflow investigation separately | In progress |\\

\\| Christine | Compare the extracted connectivity with the diagnostic and source documentation; do not change the baseline | Pending |\\

\\| Both | Review the two investigation summaries and approve/reject any evidence-based provisional changes | Pending |







\*\*## 9. Approval record\*\*







This record captures the \*\*\\\*\\\*interim HOLD decision agreed in principle\\\*\\\*\*\*: preserve the original model, retain the \\`UNSTABLE\\\\\\\\` diagnostic result, block trusted real LC1, and investigate the platform and antenna separately.







\\| Reviewer | Acknowledgement | Date |\\

\\|---|---|---|\\

\\| Christine | To confirm in project record | \*\\\_\\\_\*\\\_\\\_\\\_\\\_\\\_\\\_\\\_\\\_ |\\

\\| Nicah | Agreed in principle in project discussion; final acknowledgement of this record pending | \*\\\_\\\_\*\\\_\\\_\\\_\\\_\\\_\\\_\\\_\\\_ |







\*\*\\\*\\\*Final technical closure:\\\*\\\*\*\* Pending the member-level investigations and joint review described in Section 7.







\*\*## 10. Project reporting wording\*\*







Recommended wording for the report/demo:







\\> The current conceptual Tokyo Tower truss model returned an \\`UNSTABLE\\\\\\\\` result in the stability diagnostic under the stated diagnostic assumptions. The original model was preserved unchanged. Trusted real tower LC1 results were withheld. Platform and antenna idealizations were identified for separate investigation. This finding describes the behavior and limitations of the current conceptual FEM model; it is not a conclusion about the structural safety or stability of the actual Tokyo Tower.

