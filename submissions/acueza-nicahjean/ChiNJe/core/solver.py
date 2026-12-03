"""Direct stiffness solver for the 3D truss model (truss3d only).

Direct stiffness method, 6 DOF per node (ux, uy, uz, rx, ry, rz), right-
handed global frame (Z up, gravity = -Z).

Assembles the global stiffness from 3D truss members, partitions the reduced
free-DOF system, solves it with our own LU (core.linalg.lu_solve), computes
exact support reactions from the full equations, and reports member axial
forces (tension positive).

Public API
----------
solve_truss(model, E, A, per_member_E=None, per_member_A=None,
            fixed_dofs=None, applied_load=None)
    Solve the truss model.  E/A are uniform scalars (used by B4 and the
    stability diagnostic).  per_member_E / per_member_A are optional same-
    length arrays that override the scalars on a per-member basis (so the
    solver does not hardcode one global area; production Section/Material
    resolution lands here in A-D2).
"""


from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional

from core.errors import AnalysisError
from core.linalg import lu_solve
from core.elements import Truss3D

# DOF numbering per node: ux, uy, uz, rx, ry, rz
DOF_OFFSET = {"ux": 0, "uy": 1, "uz": 2, "rx": 3, "ry": 4, "rz": 5}


@dataclass
class SolverResult:
    solver_used: str
    auto_restrained_dofs: Dict[int, List[str]]
    fixed_dof_ids: List[int]
    free_dof_ids: List[int]
    u_full: np.ndarray
    reactions: Dict[int, Dict[str, float]]
    member_forces: Dict[int, float]
    K_full: np.ndarray
    K_ff: np.ndarray
    max_displacement: float
    max_node_id: Optional[int]
    n_nodes: int
    warning: str = ""


def _node_index(model, node_id) -> int:
    """0-based index of a 1-based node id within the model's node list."""
    for i, n in enumerate(model.nodes):
        if n.node_id == int(node_id):
            return i
    raise AnalysisError(f"Unknown node id {node_id!r} in model.")


def _dof_index(model, node_id, dof_name) -> int:
    """Global DOF index for a node ID and a DOF name."""
    if dof_name not in DOF_OFFSET:
        raise AnalysisError(f"Invalid DOF name: {dof_name!r}")

    offset = DOF_OFFSET[dof_name]
    return _node_index(model, node_id) * 6 + offset


def _node_coords(model):
    """Return coordinates in the same order as model.nodes."""
    return [(n.x, n.y, n.z) for n in model.nodes]


def _infer_auto_restrained_dofs(model):
    """Map each truss-only node to its automatically-restrained rotations.

    In the 3D-truss-only model every node is truss-only, so rotations are
    restrained automatically and reported separately from user supports.
    """
    return {n.node_id: ["rx", "ry", "rz"] for n in model.nodes}


def _is_finite_positive(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x) and x > 0


def assemble_global_stiffness(model, E, A, per_member_E=None, per_member_A=None):
    """Assemble the full 6N x 6N global stiffness matrix (N/m)."""
    n_nodes = len(model.nodes)
    n_total = 6 * n_nodes
    nodes = _node_coords(model)

    if per_member_E is not None and per_member_A is not None:
        if len(per_member_E) != len(model.members) or len(per_member_A) != len(model.members):
            raise AnalysisError(
                "per_member_E / per_member_A must have the same length as "
                "model.members."
            )
        if not all(_is_finite_positive(x) for x in per_member_E):
            raise AnalysisError("per_member_E values must be finite and positive.")
        if not all(_is_finite_positive(x) for x in per_member_A):
            raise AnalysisError("per_member_A values must be finite and positive.")

    K = np.zeros((n_total, n_total), dtype=float)

    for mi, m in enumerate(model.members):
        s_idx = _node_index(model, m.start_node)
        e_idx = _node_index(model, m.end_node)
        coords_s = nodes[s_idx]
        coords_e = nodes[e_idx]

        if per_member_E is not None:
            E_m = float(per_member_E[mi])
            A_m = float(per_member_A[mi])
        else:
            E_m = float(E)
            A_m = float(A)

        el = Truss3D(m.start_node, m.end_node, E_m, A_m, coords_s, coords_e)
        k = el.global_stiffness()
        s0, e0 = s_idx * 6, e_idx * 6
        K[s0:s0 + 3, s0:s0 + 3] += k[:3, :3]
        K[s0:s0 + 3, e0:e0 + 3] += k[:3, 3:]
        K[e0:e0 + 3, s0:s0 + 3] += k[3:, :3]
        K[e0:e0 + 3, e0:e0 + 3] += k[3:, 3:]

    return K


def solve_truss(model, E, A, per_member_E=None, per_member_A=None,
                fixed_dofs=None, applied_load=None):
    """Solve the 3D truss model with the direct stiffness method.

    Parameters
    ----------
    model : core.model.Model
    E, A : float
        Uniform material (Pa) and area (m^2) overrides for B4 / diagnostic
        analyses.
    per_member_E, per_member_A : list of float, optional
        Same length as model.members.  Overrides the uniform E/A on a
        per-member basis.  Both must be provided together.
    fixed_dofs : dict{node_id: [dof names]}, optional
        User-restrained DOFs (e.g. pinned supports).
    applied_load : dict{node_id: {dof: force}}, optional
        Nodal applied forces (N).  The key dof is one of ux, uy, uz, rx, ry,
        rz.

    Returns
    -------
    SolverResult
    """
    if fixed_dofs is None:
        fixed_dofs = {}
    if applied_load is None:
        applied_load = {}

    n_nodes = len(model.nodes)
    n_total = 6 * n_nodes

    # Validate uniform options.
    if not _is_finite_positive(E) or not _is_finite_positive(A):
        raise AnalysisError("E and A must be finite and positive.")

    # Validate per-member options when provided.
    if per_member_E is not None or per_member_A is not None:
        if per_member_E is None or per_member_A is None:
            raise AnalysisError(
                "per_member_E and per_member_A must be provided together."
            )
        if len(per_member_E) != len(model.members) or len(per_member_A) != len(model.members):
            raise AnalysisError(
                "per_member_E / per_member_A must have the same length as "
                "model.members."
            )
        if not all(_is_finite_positive(x) for x in per_member_E):
            raise AnalysisError("per_member_E values must be finite and positive.")
        if not all(_is_finite_positive(x) for x in per_member_A):
            raise AnalysisError("per_member_A values must be finite and positive.")

    # Build the set of restricted DOFs: user supports + auto-restrained
    # rotations of truss-only nodes.
    restricted = set()
    for nid, dofs in fixed_dofs.items():
        for d in dofs:
            restricted.add(_dof_index(model, nid, d))

    for nid, dofs in _infer_auto_restrained_dofs(model).items():
        for d in dofs:
            restricted.add(_dof_index(model, nid, d))

    free_dof_ids = [i for i in range(n_total) if i not in restricted]

    # Assemble full K.
    K = assemble_global_stiffness(model, E, A,
                                  per_member_E=per_member_E,
                                  per_member_A=per_member_A)

    # Build applied force vector.
    F = np.zeros(n_total, dtype=float)
    for nid, dof_dict in applied_load.items():
        for dname, val in dof_dict.items():
            F[_dof_index(model, nid, dname)] = float(val)

    K_ff = K[np.ix_(free_dof_ids, free_dof_ids)]
    F_ff = F[free_dof_ids]

    u_free, solver_used, details = lu_solve(K_ff, F_ff)

    solver_warnings = details.get("warnings", [])
    solver_warning = "; ".join(str(w) for w in solver_warnings)

    u_full = np.zeros(n_total, dtype=float)
    u_full[free_dof_ids] = u_free

    # Exact support reactions from the full equations:
    #   K @ u - F  restricted to the restrained DOFs.
    R = K @ u_full - F

    reactions = {}
    for node in model.nodes:
        nid = node.node_id
        node_reactions = {}

        for dname in DOF_OFFSET:
            didx = _dof_index(model, nid, dname)

            if didx in restricted:
                node_reactions[dname] = float(R[didx])

        if node_reactions:
            reactions[nid] = node_reactions

    # Member axial forces (tension positive).
    member_forces = {}
    coords = _node_coords(model)
    for mi, m in enumerate(model.members):
        s_idx = _node_index(model, m.start_node)
        e_idx = _node_index(model, m.end_node)
        s0, e0 = s_idx * 6, e_idx * 6
        s_coord = coords[s_idx]
        e_coord = coords[e_idx]

        if per_member_E is not None:
            E_m = float(per_member_E[mi])
            A_m = float(per_member_A[mi])
        else:
            E_m = float(E)
            A_m = float(A)

        el = Truss3D(m.start_node, m.end_node, E_m, A_m, s_coord, e_coord)
        u_s = u_full[s0:s0 + 3]
        u_e = u_full[e0:e0 + 3]
        member_forces[m.member_id] = el.axial_force(u_s, u_e)

    # Summary diagnostics.
    max_displacement = 0.0
    max_node_id = None

    for i, node in enumerate(model.nodes):
        # Calculate the translational displacement magnitude at each node.
        d = float(np.linalg.norm(u_full[i * 6:i * 6 + 3]))

        if d > max_displacement:
            max_displacement = d
            max_node_id = node.node_id

    return SolverResult(
        solver_used=solver_used,
        auto_restrained_dofs=_infer_auto_restrained_dofs(model),
        fixed_dof_ids=sorted(restricted),
        free_dof_ids=free_dof_ids,
        u_full=u_full,
        reactions=reactions,
        member_forces=member_forces,
        K_full=K,
        K_ff=K_ff,
        max_displacement=max_displacement,
        max_node_id=max_node_id,
        n_nodes=n_nodes,
        warning=solver_warning,
    )
