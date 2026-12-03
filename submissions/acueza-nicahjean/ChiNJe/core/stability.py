"""Stability (mechanism) diagnostic for the 3D truss model.

Builds the free-translational stiffness block K_ff, applies Jacobi scaling,
and computes eigenvalues via numpy.linalg.eigh.  Classifies every eigenvalue
into one of five non-overlapping bands.  Identifies zero-stiffness directions
by inspecting diagonal entries AND their corresponding stiffness rows/columns
-- a small diagonal alone is not sufficient to declare a mechanism.

No mechanism is ever removed or patched.  If any direction remains
numerically unresolved, the overall diagnostic is UNRESOLVED, never STABLE.
"""


from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np

from core.errors import AnalysisError
from core.solver import (
    _dof_index,
    _infer_auto_restrained_dofs,
    _node_coords,
    _node_index,
    assemble_global_stiffness,
)

# ---- Proposed diagnostic thresholds (scale-relative) ----------------------

ZERO_DIAG_TOL_REL = 1e-10
ROWCOL_TOL_REL = 1e-10

EV_ZERO_LO = -1e-9
EV_ZERO_HI = 1e-9
EV_UNRESOLVED_LO = 1e-9
EV_UNRESOLVED_HI = 1e-8
EV_SOFT_LO = 1e-8
EV_SOFT_HI = 1e-5

PARTICIPATION_FRAC = 0.05


def _classify_eigenvalue(lam: float) -> str:
    """Classify one eigenvalue into exactly one non-overlapping band."""
    if EV_ZERO_LO <= lam <= EV_ZERO_HI:
        return "zero_energy"
    if lam < EV_ZERO_LO:
        return "negative"
    if EV_UNRESOLVED_LO < lam < EV_UNRESOLVED_HI:
        return "unresolved"
    if EV_SOFT_LO <= lam <= EV_SOFT_HI:
        return "soft"
    if lam > EV_SOFT_HI:
        return "regular"
    return "unresolved"


def _dof_global_to_node_id(model, global_dof_idx) -> Optional[int]:
    """Given a global DOF index, return the model node ID it belongs to.

    Uses the model's node list for correct mapping, even with
    non-sequential or unsorted node IDs.
    """
    node_idx = global_dof_idx // 6
    if 0 <= node_idx < len(model.nodes):
        return model.nodes[node_idx].node_id
    return None


@dataclass
class ZeroStiffnessDirection:
    node_id: int
    dof_name: str
    diagonal: float
    rowcol_max: float
    diag_tol: float
    rowcol_tol: float
    classification: str


@dataclass
class StabilityResult:
    model_name: str
    n_nodes: int
    n_members: int
    n_user_translational_restrained: int
    n_auto_restrained_rotational: int
    n_free_translational: int
    n_total_dof: int
    solver_used: str
    zero_stiffness_directions: List[ZeroStiffnessDirection]
    unresolved_coupled: bool
    eigenvalues: np.ndarray
    classifications: List[str]
    n_zero_energy: int
    n_soft: int
    n_unresolved: int
    n_negative: int
    ten_smallest: List[float]
    largest_zero_mode: Optional[float]
    smallest_above_zero: Optional[float]
    spectral_gap: Optional[float]
    participation: Dict[int, float]
    participating_nodes: List[int]
    nodes_lt_three_members: List[int]
    conclusion: str
    notes: List[str] = field(default_factory=list)


def _member_count_per_node(model) -> Dict[int, int]:
    counts: Dict[int, int] = {n.node_id: 0 for n in model.nodes}
    for m in model.members:
        counts[m.start_node] = counts.get(m.start_node, 0) + 1
        counts[m.end_node] = counts.get(m.end_node, 0) + 1
    return counts


def _build_translational_free_dofs(model, fixed_dofs):
    n_nodes = len(model.nodes)
    restricted = set()
    for nid, dofs in fixed_dofs.items():
        for d in dofs:
            restricted.add(_dof_index(model, nid, d))
    for nid, dofs in _infer_auto_restrained_dofs(model).items():
        for d in dofs:
            restricted.add(_dof_index(model, nid, d))

    free_trans = []
    for i in range(n_nodes):
        base = i * 6
        for local in (0, 1, 2):
            g = base + local
            if g not in restricted:
                free_trans.append(g)
    return free_trans, restricted


def run_stability_diagnostic(model, E, A, fixed_dofs=None,
                             per_member_E=None, per_member_A=None
                             ) -> StabilityResult:
    if fixed_dofs is None:
        fixed_dofs = {}
    n_nodes = len(model.nodes)
    n_members = len(model.members)
    n_total = 6 * n_nodes
    K = assemble_global_stiffness(model, E, A,
                                  per_member_E=per_member_E,
                                  per_member_A=per_member_A)
    free_trans, restricted = _build_translational_free_dofs(model, fixed_dofs)
    n_user_trans = sum(1 for nid, dofs in fixed_dofs.items()
                       for d in dofs if d in ("ux", "uy", "uz"))
    n_auto_rot = sum(len(dofs) for dofs in
                     _infer_auto_restrained_dofs(model).values())
    n_free_trans = len(free_trans)
    K_tt = K[np.ix_(free_trans, free_trans)]
    diag = np.diag(K_tt).copy()
    max_diag = float(np.max(diag)) if diag.size else 0.0
    diag_tol = ZERO_DIAG_TOL_REL * max_diag if max_diag > 0 else 0.0
    max_abs_K = float(np.max(np.abs(K_tt))) if K_tt.size else 0.0
    rowcol_tol = ROWCOL_TOL_REL * max_abs_K if max_abs_K > 0 else 0.0
    n_free = K_tt.shape[0]
    inv_sqrt = np.ones(n_free, dtype=float)
    zero_stiff_dirs = []
    unresolved_coupled = False
    notes = [
        "DIAGNOSTIC ONLY — PLACEHOLDER SECTION",
        "Jacobi scaling: D = diag(K_ff); K_s = D^-1/2 K_ff D^-1/2",
        f"zero-diagonal tol: {ZERO_DIAG_TOL_REL}",
        f"row/column tol: {ROWCOL_TOL_REL}",
    ]
    for i in range(n_free):
        g = free_trans[i]
        node_i = _dof_global_to_node_id(model, g)
        local = g % 6
        dof_name = ("ux", "uy", "uz", "rx", "ry", "rz")[local]
        dval = diag[i]
        if dval <= diag_tol:
            row = np.abs(K_tt[i, :])
            col = np.abs(K_tt[:, i])
            rowcol_max = float(np.max(np.concatenate([row, col])))
            if rowcol_max <= rowcol_tol:
                zero_stiff_dirs.append(ZeroStiffnessDirection(
                    node_id=node_i, dof_name=dof_name,
                    diagonal=float(dval), rowcol_max=rowcol_max,
                    diag_tol=float(diag_tol), rowcol_tol=float(rowcol_tol),
                    classification="zero_stiffness",
                ))
                inv_sqrt[i] = 0.0
            else:
                unresolved_coupled = True
                zero_stiff_dirs.append(ZeroStiffnessDirection(
                    node_id=node_i, dof_name=dof_name,
                    diagonal=float(dval), rowcol_max=rowcol_max,
                    diag_tol=float(diag_tol), rowcol_tol=float(rowcol_tol),
                    classification="unresolved_ill_conditioned",
                ))
                inv_sqrt[i] = 1.0 / np.sqrt(dval) if dval > 0 else 1.0
        else:
            inv_sqrt[i] = 1.0 / np.sqrt(dval)
    D_sqrt_inv = np.diag(inv_sqrt)
    K_s = D_sqrt_inv @ K_tt @ D_sqrt_inv
    K_s = 0.5 * (K_s + K_s.T)
    eigenvalues = np.linalg.eigvalsh(K_s)
    eigenvalues = np.sort(eigenvalues)
    classifications = [_classify_eigenvalue(float(lam)) for lam in eigenvalues]
    n_zero = sum(1 for c in classifications if c == "zero_energy")
    n_soft = sum(1 for c in classifications if c == "soft")
    n_unres = sum(1 for c in classifications if c == "unresolved")
    n_neg = sum(1 for c in classifications if c == "negative")
    ten_smallest = [float(lam) for lam in eigenvalues[:10]]
    zero_vals = [float(lam) for lam, c in zip(eigenvalues, classifications)
                 if c == "zero_energy"]
    largest_zero_mode = max(zero_vals) if zero_vals else None
    above_zero = [float(lam) for lam, c in zip(eigenvalues, classifications)
                  if c != "zero_energy" and c != "negative"]
    smallest_above_zero = min(above_zero) if above_zero else None
    spectral_gap = None
    if largest_zero_mode is not None and smallest_above_zero is not None:
        spectral_gap = smallest_above_zero - largest_zero_mode
    participation = {}
    if n_zero > 0:
        _, eigvecs = np.linalg.eigh(K_s)
        zero_mask = np.array([c == "zero_energy" for c in classifications])
        Z = eigvecs[:, zero_mask]
        for i in range(n_free):
            node_i = _dof_global_to_node_id(model, free_trans[i])
            participation.setdefault(node_i, 0.0)
            participation[node_i] += float(Z[i, :] @ Z[i, :])
        participation = {n: float(np.sqrt(v)) for n, v in participation.items()}
    participating_nodes = []
    if participation:
        max_p = max(participation.values())
        if max_p > 0:
            threshold = PARTICIPATION_FRAC * max_p
            participating_nodes = sorted(
                n for n, p in participation.items() if p >= threshold
            )
    member_counts = _member_count_per_node(model)
    nodes_lt_three = sorted(
        n for n, c in member_counts.items() if c < 3
    )
    if unresolved_coupled or n_unres > 0 or n_neg > 0:
        conclusion = "UNRESOLVED"
    elif n_zero > 0:
        conclusion = "UNSTABLE"
    else:
        conclusion = "STABLE"
    return StabilityResult(
        model_name=getattr(model, "name", "model"),
        n_nodes=n_nodes, n_members=n_members,
        n_user_translational_restrained=n_user_trans,
        n_auto_restrained_rotational=n_auto_rot,
        n_free_translational=n_free_trans, n_total_dof=n_total,
        solver_used="NumPy.linalg.eigvalsh/eigh",
        zero_stiffness_directions=zero_stiff_dirs,
        unresolved_coupled=unresolved_coupled,
        eigenvalues=eigenvalues, classifications=classifications,
        n_zero_energy=n_zero, n_soft=n_soft, n_unresolved=n_unres,
        n_negative=n_neg, ten_smallest=ten_smallest,
        largest_zero_mode=largest_zero_mode,
        smallest_above_zero=smallest_above_zero,
        spectral_gap=spectral_gap,
        participation=participation,
        participating_nodes=participating_nodes,
        nodes_lt_three_members=nodes_lt_three,
        conclusion=conclusion, notes=notes,
    )
