
"""Mixed 3D truss and frame direct-stiffness solver.

This is an independent solver module. The existing core.solver.solve_truss
implementation remains unchanged.

Units:
    Force: N
    Length: m
    Stress: Pa
    Moment: N.m

DOF order at every node:
    [ux, uy, uz, rx, ry, rz]

Element types:
    truss3d: 3 translational DOFs contribute stiffness.
    frame3d: all 6 nodal DOFs contribute stiffness.

For mixed systems:
    Nodes connected to at least one frame3d member retain all six DOFs.
    Nodes connected exclusively to truss3d members have rx, ry, rz
    automatically restrained.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np

from core.errors import AnalysisError
from core.linalg import lu_solve
from core.elements import Truss3D
from core.frame3d import Frame3D


DOF_OFFSET = {
    "ux": 0,
    "uy": 1,
    "uz": 2,
    "rx": 3,
    "ry": 4,
    "rz": 5,
}

@dataclass
class StructureSolverResult:
    """Results returned by the mixed truss/frame solver.

    F_full is the assembled global load vector, including equivalent
    nodal loads from distributed member loads.

    R_full = K_full @ u_full - F_full.
    Restrained entries are support reactions; free entries are
    numerical equilibrium residuals.
    """

    solver_used: str

    auto_restrained_dofs: Dict[int, List[str]]
    fixed_dof_ids: List[int]
    free_dof_ids: List[int]

    u_full: np.ndarray
    reactions: Dict[int, Dict[str, float]]

    member_forces: Dict[int, float]
    member_end_actions: Dict[int, Dict[str, List[float]]]
    member_types: Dict[int, str]

    K_full: np.ndarray
    K_ff: np.ndarray

    F_full: np.ndarray
    R_full: np.ndarray

    max_displacement: float
    max_node_id: Optional[int]
    n_nodes: int

    warning: str = ""

def _is_finite_positive(value):
    """Return True when a value is finite, numeric and positive."""

    if isinstance(value, bool):
        return False

    if not isinstance(value, (int, float, np.number)):
        return False

    return bool(np.isfinite(value) and value > 0.0)


def _validate_model(model):
    """Validate node identifiers and member connectivity."""

    if not model.nodes:
        raise AnalysisError("The model contains no nodes.")

    node_ids = [int(node.node_id) for node in model.nodes]

    if len(node_ids) != len(set(node_ids)):
        raise AnalysisError("Duplicate node IDs were found.")

    available = set(node_ids)

    for member in model.members:
        if member.start_node not in available:
            raise AnalysisError(
                f"Member {member.member_id} references unknown "
                f"start node {member.start_node}."
            )

        if member.end_node not in available:
            raise AnalysisError(
                f"Member {member.member_id} references unknown "
                f"end node {member.end_node}."
            )

    return {
        node_id: index
        for index, node_id in enumerate(node_ids)
    }


def _node_coords(model):
    """Return global coordinates in model node order."""

    return [
        (float(node.x), float(node.y), float(node.z))
        for node in model.nodes
    ]


def _resolve_member_types(model, member_types=None):
    """Resolve each member as truss3d or frame3d.

    Unspecified members default to truss3d to preserve the original
    model behavior.
    """

    valid_types = {"truss3d", "frame3d"}

    member_ids = {member.member_id for member in model.members}

    if member_types is None:
        member_types = {}

    if not isinstance(member_types, dict):
        raise AnalysisError(
            "member_types must be a dictionary keyed by member ID."
        )

    unknown = set(member_types) - member_ids

    if unknown:
        raise AnalysisError(
            f"Unknown member IDs in member_types: {sorted(unknown)}"
        )

    resolved = {}

    for member in model.members:
        element_type = str(
            member_types.get(member.member_id, "truss3d")
        ).lower()

        if element_type not in valid_types:
            raise AnalysisError(
                f"Member {member.member_id} has unsupported element "
                f"type {element_type!r}."
            )

        resolved[member.member_id] = element_type

    return resolved


def _resolve_auto_restrained_dofs(model, member_types):
    """Automatically restrain rotations at truss-only nodes."""

    frame_connected_nodes = set()

    for member in model.members:
        if member_types[member.member_id] == "frame3d":
            frame_connected_nodes.add(member.start_node)
            frame_connected_nodes.add(member.end_node)

    auto = {}

    for node in model.nodes:
        nid = node.node_id

        if nid not in frame_connected_nodes:
            auto[nid] = ["rx", "ry", "rz"]

    return auto


def _dof_index(node_index, node_id, dof_name):
    """Convert a node ID and DOF name to a global DOF index."""

    if dof_name not in DOF_OFFSET:
        raise AnalysisError(f"Invalid DOF name: {dof_name!r}")

    if node_id not in node_index:
        raise AnalysisError(f"Unknown node ID: {node_id!r}")

    return 6 * node_index[node_id] + DOF_OFFSET[dof_name]


def _validate_member_properties(
    model,
    member_types,
    E,
    A,
    per_member_E,
    per_member_A,
    G,
    Iy,
    Iz,
    J,
    poisson_ratio,
    per_member_frame_properties=None,
):
    """Validate uniform, per-member axial and frame properties."""

    if not _is_finite_positive(E) or not _is_finite_positive(A):
        raise AnalysisError("E and A must be finite and positive.")

    if (per_member_E is None) != (per_member_A is None):
        raise AnalysisError(
            "per_member_E and per_member_A must be provided together."
        )

    if per_member_E is not None:
        if (
            len(per_member_E) != len(model.members)
            or len(per_member_A) != len(model.members)
        ):
            raise AnalysisError(
                "Per-member property arrays must match model.members."
            )

        for value in per_member_E:
            if not _is_finite_positive(value):
                raise AnalysisError(
                    "per_member_E values must be finite and positive."
                )

        for value in per_member_A:
            if not _is_finite_positive(value):
                raise AnalysisError(
                    "per_member_A values must be finite and positive."
                )

    frame_ids = {
        member_id
        for member_id, element_type in member_types.items()
        if element_type == "frame3d"
    }

    if not frame_ids:
        if (
            per_member_frame_properties is not None
            and len(per_member_frame_properties) > 0
        ):
            raise AnalysisError(
                "Per-member frame properties were supplied, "
                "but the model has no frame3d members."
            )
        return

    # Preserve the original uniform-property interface.
    if per_member_frame_properties is None:
        if not _is_finite_positive(Iy):
            raise AnalysisError("Iy must be finite and positive for frames.")

        if not _is_finite_positive(Iz):
            raise AnalysisError("Iz must be finite and positive for frames.")

        if not _is_finite_positive(J):
            raise AnalysisError("J must be finite and positive for frames.")

        if not _is_finite_positive(poisson_ratio):
            raise AnalysisError(
                "poisson_ratio must be finite and positive for frames."
            )

        if poisson_ratio >= 0.5:
            raise AnalysisError(
                "poisson_ratio must be less than 0.5."
            )

        if G is not None and not _is_finite_positive(G):
            raise AnalysisError("G must be finite and positive.")

        return

    # Validate the new per-member frame-property interface.
    if not isinstance(per_member_frame_properties, dict):
        raise AnalysisError(
            "per_member_frame_properties must be a dictionary."
        )

    supplied_ids = set()

    for raw_id in per_member_frame_properties:
        if isinstance(raw_id, bool):
            raise AnalysisError(
                "Frame property member IDs must be integer IDs."
            )

        try:
            member_id = int(raw_id)
        except (TypeError, ValueError) as exc:
            raise AnalysisError(
                f"Invalid frame property member ID {raw_id!r}."
            ) from exc

        if member_id in supplied_ids:
            raise AnalysisError(
                f"Duplicate frame property assignment for member {member_id}."
            )

        supplied_ids.add(member_id)

    if supplied_ids != frame_ids:
        missing = sorted(frame_ids - supplied_ids)
        extra = sorted(supplied_ids - frame_ids)

        raise AnalysisError(
            "Per-member frame property IDs must match the frame members. "
            f"Missing: {missing}; extra or non-frame: {extra}."
        )

    required_properties = ("G", "Iy", "Iz", "J")

    for member_id in frame_ids:
        properties = per_member_frame_properties.get(member_id)

        if properties is None:
            properties = per_member_frame_properties.get(str(member_id))

        if not isinstance(properties, dict):
            raise AnalysisError(
                f"Frame properties for member {member_id} "
                "must be a dictionary."
            )

        for property_name in required_properties:
            value = properties.get(property_name)

            if not _is_finite_positive(value):
                raise AnalysisError(
                    f"Frame member {member_id} property "
                    f"{property_name} must be finite and positive."
                )


def _assemble(
    model,
    node_index,
    member_types,
    E,
    A,
    per_member_E,
    per_member_A,
    G,
    Iy,
    Iz,
    J,
    poisson_ratio,
    member_loads,
    per_member_frame_properties=None,
):
    """Assemble global stiffness and global equivalent member loads."""

    n_total = 6 * len(model.nodes)

    K = np.zeros((n_total, n_total), dtype=float)
    F_member = np.zeros(n_total, dtype=float)

    coords = _node_coords(model)

    elements = {}
    resolved_loads = {}

    known_member_ids = {
        member.member_id for member in model.members
    }

    unknown_load_ids = set(member_loads) - known_member_ids

    if unknown_load_ids:
        raise AnalysisError(
            f"Member loads reference unknown IDs: "
            f"{sorted(unknown_load_ids)}"
        )

    for mi, member in enumerate(model.members):

        mid = member.member_id
        element_type = member_types[mid]

        s_idx = node_index[member.start_node]
        e_idx = node_index[member.end_node]

        s0 = 6 * s_idx
        e0 = 6 * e_idx

        if per_member_E is None:
            E_m = float(E)
            A_m = float(A)
        else:
            E_m = float(per_member_E[mi])
            A_m = float(per_member_A[mi])

        load = member_loads.get(mid, {})

        if not isinstance(load, dict):
            raise AnalysisError(
                f"Member load for member {mid} must be a dictionary."
            )

        q_y = float(load.get("q_y", 0.0))
        q_z = float(load.get("q_z", 0.0))

        if not np.isfinite(q_y) or not np.isfinite(q_z):
            raise AnalysisError(
                f"Member {mid} distributed loads must be finite."
            )

        resolved_loads[mid] = {
            "q_y": q_y,
            "q_z": q_z,
        }

        if element_type == "truss3d":

            if q_y != 0.0 or q_z != 0.0:
                raise AnalysisError(
                    f"Distributed local-y/local-z member loads are "
                    f"not supported for truss3d member {mid}."
                )

            element = Truss3D(
                member.start_node,
                member.end_node,
                E_m,
                A_m,
                coords[s_idx],
                coords[e_idx],
            )

            # Truss3D has three translational DOFs per node.
            # Embed its 6x6 matrix into the 12x12 structural layout.
            dofs = np.array([
                s0, s0 + 1, s0 + 2,
                e0, e0 + 1, e0 + 2,
            ])

            K[np.ix_(dofs, dofs)] += element.global_stiffness()

        else:

            if per_member_frame_properties is None:
                # Original uniform frame-property behavior.
                G_m = (
                    float(G)
                    if G is not None
                    else E_m / (2.0 * (1.0 + float(poisson_ratio)))
                )

                Iy_m = float(Iy)
                Iz_m = float(Iz)
                J_m = float(J)

            else:
                # New member-specific frame-property behavior.
                frame_properties = per_member_frame_properties.get(mid)

                if frame_properties is None:
                    frame_properties = per_member_frame_properties.get(str(mid))

                if frame_properties is None:
                    raise AnalysisError(
                        f"Missing frame properties for member {mid}."
                    )

                G_m = float(frame_properties["G"])
                Iy_m = float(frame_properties["Iy"])
                Iz_m = float(frame_properties["Iz"])
                J_m = float(frame_properties["J"])

            try:
                element = Frame3D(
                    member.start_node,
                    member.end_node,
                    E_m,
                    G_m,
                    A_m,
                    Iy_m,
                    Iz_m,
                    J_m,
                    coords[s_idx],
                    coords[e_idx],
                )
            except (ValueError, TypeError) as exc:
                raise AnalysisError(
                    f"Could not create Frame3D member {mid}: {exc}"
                ) from exc

            dofs = np.array(
                list(range(s0, s0 + 6))
                + list(range(e0, e0 + 6))
            )

            K[np.ix_(dofs, dofs)] += element.global_stiffness()

            # Consistent local member loads are transformed to global.
            F_member[dofs] += element.global_equivalent_nodal_loads(
                q_y=q_y,
                q_z=q_z,
            )

        elements[mid] = element

    return K, F_member, elements, resolved_loads


def solve_structure(
    model,
    E,
    A,
    member_types=None,
    per_member_E=None,
    per_member_A=None,
    G=None,
    Iy=None,
    Iz=None,
    J=None,
    poisson_ratio=0.3,
    fixed_dofs=None,
    applied_load=None,
    member_loads=None,
    per_member_frame_properties=None,
):
    """Solve a mixed 3D truss/frame model using direct stiffness.

    Parameters
    ----------
    model:
        A core.model.Model instance.

    E, A:
        Default elastic modulus (Pa) and area (m^2).

    member_types:
        Dictionary {member_id: "truss3d" or "frame3d"}.
        Unspecified members default to truss3d.

    per_member_E, per_member_A:
        Optional arrays matching model.members.

    G:
        Uniform shear modulus (Pa). If omitted, calculate G from
        E and poisson_ratio for each frame member.

    Iy, Iz, J:
        Uniform frame section properties (m^4).

    poisson_ratio:
        Default 0.3.

    fixed_dofs:
        {node_id: ["ux", "uy", ...]} user restraints.

    applied_load:
        {node_id: {"ux": force, "uz": force, ...}} nodal loads.

    member_loads:
        {member_id: {"q_y": N/m, "q_z": N/m}} uniform local
        distributed loads on frame members.

    Returns
    -------
    StructureSolverResult
    """

    if fixed_dofs is None:
        fixed_dofs = {}

    if applied_load is None:
        applied_load = {}

    if member_loads is None:
        member_loads = {}

    if not isinstance(fixed_dofs, dict):
        raise AnalysisError("fixed_dofs must be a dictionary.")

    if not isinstance(applied_load, dict):
        raise AnalysisError("applied_load must be a dictionary.")

    if not isinstance(member_loads, dict):
        raise AnalysisError("member_loads must be a dictionary.")

    node_index = _validate_model(model)

    types = _resolve_member_types(model, member_types)

    _validate_member_properties(
        model,
        types,
        E,
        A,
        per_member_E,
        per_member_A,
        G,
        Iy,
        Iz,
        J,
        poisson_ratio,
        per_member_frame_properties,
    )

    # Assemble stiffness and consistent member loads.
    K, F_member, elements, resolved_loads = _assemble(
        model,
        node_index,
        types,
        E,
        A,
        per_member_E,
        per_member_A,
        G,
        Iy,
        Iz,
        J,
        poisson_ratio,
        member_loads,
        per_member_frame_properties,
    )

    n_total = K.shape[0]

    # Build global nodal load vector.
    F_nodal = np.zeros(n_total, dtype=float)

    for nid, dof_dict in applied_load.items():

        if nid not in node_index:
            raise AnalysisError(
                f"Applied load references unknown node {nid!r}."
            )

        if not isinstance(dof_dict, dict):
            raise AnalysisError(
                f"Applied load at node {nid} must be a dictionary."
            )

        for dof_name, value in dof_dict.items():

            if not isinstance(value, (int, float, np.number)):
                raise AnalysisError(
                    f"Load at node {nid}, {dof_name} must be numeric."
                )

            if isinstance(value, bool) or not np.isfinite(value):
                raise AnalysisError(
                    f"Load at node {nid}, {dof_name} must be finite."
                )

            index = _dof_index(node_index, nid, dof_name)
            F_nodal[index] += float(value)

    F = F_nodal + F_member

    # User-restrained DOFs.
    restricted = set()

    for nid, dofs in fixed_dofs.items():

        if nid not in node_index:
            raise AnalysisError(
                f"Support references unknown node {nid!r}."
            )

        for dof_name in dofs:
            restricted.add(
                _dof_index(node_index, nid, dof_name)
            )

    # Automatically restrain only truss-only node rotations.
    auto_restrained = _resolve_auto_restrained_dofs(
        model, types
    )

    for nid, dofs in auto_restrained.items():
        for dof_name in dofs:
            restricted.add(
                _dof_index(node_index, nid, dof_name)
            )

    fixed_ids = sorted(restricted)
    free_ids = [
        i for i in range(n_total)
        if i not in restricted
    ]

    K_ff = K[np.ix_(free_ids, free_ids)]
    F_ff = F[free_ids]

    # Solve the reduced system.
    if free_ids:
        try:
            u_free, solver_used, details = lu_solve(
                K_ff, F_ff
            )
        except Exception as exc:
            raise AnalysisError(
                f"Structural system could not be solved. "
                f"Check for instability or mechanisms: {exc}"
            ) from exc

        solver_warnings = details.get("warnings", [])
        warning = "; ".join(str(w) for w in solver_warnings)

    else:
        u_free = np.array([], dtype=float)
        solver_used = "no_free_dofs"
        warning = ""

    u_full = np.zeros(n_total, dtype=float)
    u_full[free_ids] = u_free

    # Exact reactions from full equilibrium equations.
    R = K @ u_full - F

    reactions = {}

    for node in model.nodes:

        nid = node.node_id
        node_reactions = {}

        for dof_name in DOF_OFFSET:

            index = _dof_index(node_index, nid, dof_name)

            if index in restricted:
                node_reactions[dof_name] = float(R[index])

        if node_reactions:
            reactions[nid] = node_reactions

    # Recover member forces and frame end actions.
    member_forces = {}
    member_end_actions = {}

    coords = _node_coords(model)

    for member in model.members:

        mid = member.member_id

        s_idx = node_index[member.start_node]
        e_idx = node_index[member.end_node]

        s0 = 6 * s_idx
        e0 = 6 * e_idx

        if types[mid] == "truss3d":

            element = elements[mid]

            u_start = u_full[s0:s0 + 3]
            u_end = u_full[e0:e0 + 3]

            member_forces[mid] = float(
                element.axial_force(u_start, u_end)
            )

        else:

            element = elements[mid]

            u_start = u_full[s0:s0 + 6]
            u_end = u_full[e0:e0 + 6]

            load = resolved_loads[mid]

            fi, fj = element.member_end_forces(
                u_start,
                u_end,
                q_y=load["q_y"],
                q_z=load["q_z"],
            )

            member_forces[mid] = float(-fi[0])

            member_end_actions[mid] = {
                "i": [float(value) for value in fi],
                "j": [float(value) for value in fj],
            }

    # Maximum translational displacement magnitude.
    max_displacement = 0.0
    max_node_id = None

    for i, node in enumerate(model.nodes):

        translation = u_full[
            6 * i:6 * i + 3
        ]

        magnitude = float(np.linalg.norm(translation))

        if magnitude > max_displacement:
            max_displacement = magnitude
            max_node_id = node.node_id

    return StructureSolverResult(
        solver_used=solver_used,
        auto_restrained_dofs=auto_restrained,
        fixed_dof_ids=fixed_ids,
        free_dof_ids=free_ids,
        u_full=u_full,
        reactions=reactions,
        member_forces=member_forces,
        member_end_actions=member_end_actions,
        member_types=types,
        K_full=K,
        K_ff=K_ff,
        F_full=F.copy(),
        R_full=R.copy(),
        max_displacement=max_displacement,
        max_node_id=max_node_id,
        n_nodes=len(model.nodes),
        warning=warning,
    )
