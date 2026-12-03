"""Convert mixed solver output into the shared AnalysisResults contract.

This module does not run an analysis. It only validates and converts
the output of core.structure_solver.solve_structure().
"""

from __future__ import annotations

from typing import Optional
from uuid import uuid4

import numpy as np

from core.errors import AnalysisError
from core.results import (
    AnalysisResults,
    MemberResult,
    NodeResult,
    ReactionResult,
)


DOF_NAMES = ("ux", "uy", "uz", "rx", "ry", "rz")


def _finite_vector(name, values, expected_size):
    """Return a validated one-dimensional finite NumPy vector."""

    try:
        vector = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise AnalysisError(
            f"{name} must be a numeric vector."
        ) from exc

    if vector.ndim != 1 or vector.size != expected_size:
        raise AnalysisError(
            f"{name} must contain exactly {expected_size} values; "
            f"received shape {vector.shape}."
        )

    if not np.all(np.isfinite(vector)):
        raise AnalysisError(f"{name} contains non-finite values.")

    return vector


def _global_equilibrium_error(model, F_full, R_full):
    """Calculate relative global force and moment equilibrium error.

    F_full contains applied nodal loads and equivalent nodal loads from
    distributed member loads.

    R_full contains the solver's full residual vector. Restrained DOFs
    contain support reactions; free DOFs contain numerical residuals.

    The calculation checks the global force and moment resultants,
    including moments caused by nodal forces acting away from the origin.
    """

    nodes = list(model.nodes)
    n_nodes = len(nodes)

    F = F_full.reshape((n_nodes, 6))
    R = R_full.reshape((n_nodes, 6))

    coordinates = np.asarray(
        [[node.x, node.y, node.z] for node in nodes],
        dtype=float,
    )

    if not np.all(np.isfinite(coordinates)):
        raise AnalysisError(
            "Model coordinates contain non-finite values."
        )

    # Separate translational forces and nodal couples.
    F_force = F[:, :3]
    R_force = R[:, :3]

    F_moment = F[:, 3:]
    R_moment = R[:, 3:]

    # Sum of applied loads plus reactions.
    net_force = np.sum(F_force + R_force, axis=0)

    # Global moment includes both nodal couples and r x F.
    F_global_moment = (
        np.cross(coordinates, F_force) + F_moment
    )
    R_global_moment = (
        np.cross(coordinates, R_force) + R_moment
    )

    net_moment = np.sum(
        F_global_moment + R_global_moment,
        axis=0,
    )

    # Use sums of individual magnitudes to avoid a misleadingly small
    # denominator when large loads cancel each other.
    force_scale = (
        np.sum(np.linalg.norm(F_force, axis=1))
        + np.sum(np.linalg.norm(R_force, axis=1))
    )

    moment_scale = (
        np.sum(np.linalg.norm(F_global_moment, axis=1))
        + np.sum(np.linalg.norm(R_global_moment, axis=1))
    )

    relative_force_error = (
        float(np.linalg.norm(net_force))
        / max(float(force_scale), 1.0)
    )

    relative_moment_error = (
        float(np.linalg.norm(net_moment))
        / max(float(moment_scale), 1.0)
    )

    return max(relative_force_error, relative_moment_error)


def structure_result_to_analysis_results(
    model,
    solver_result,
    case_id: str = "LC1",
    options: Optional[dict] = None,
    run_id: Optional[str] = None,
) -> AnalysisResults:
    """Convert StructureSolverResult into AnalysisResults.

    The model node order must be the same node order used by the solver.

    Member axial forces use the mixed solver's convention:
    positive = tension, negative = compression.

    For each member, axial_i and axial_j represent the same member axial
    force under that convention. Detailed frame end actions are preserved
    separately in member_end_actions.
    """

    nodes = list(model.nodes)
    members = list(model.members)

    n_nodes = len(nodes)
    expected_size = 6 * n_nodes

    if getattr(solver_result, "n_nodes", None) != n_nodes:
        raise AnalysisError(
            "Solver result node count does not match the model."
        )

    # Validate the six-DOF displacement vector.
    u_full = _finite_vector(
        "u_full",
        solver_result.u_full,
        expected_size,
    )

    # Validate the assembled load and full residual/reaction vectors.
    F_full = _finite_vector(
        "F_full",
        solver_result.F_full,
        expected_size,
    )

    R_full = _finite_vector(
        "R_full",
        solver_result.R_full,
        expected_size,
    )

    node_ids = [node.node_id for node in nodes]
    member_ids = [member.member_id for member in members]

    if len(set(node_ids)) != len(node_ids):
        raise AnalysisError("Model contains duplicate node IDs.")

    if len(set(member_ids)) != len(member_ids):
        raise AnalysisError("Model contains duplicate member IDs.")

    # Convert nodal displacements.
    node_results = {}

    for index, node in enumerate(nodes):
        start = 6 * index
        values = u_full[start:start + 6]

        node_results[node.node_id] = NodeResult(
            node_id=node.node_id,
            ux=float(values[0]),
            uy=float(values[1]),
            uz=float(values[2]),
            rx=float(values[3]),
            ry=float(values[4]),
            rz=float(values[5]),
        )

    # Convert support reactions. Missing DOFs at a support are zero.
    solver_reactions = solver_result.reactions
    reaction_results = {}

    for node_id, dofs in solver_reactions.items():

        if node_id not in set(node_ids):
            raise AnalysisError(
                f"Solver reactions contain unknown node ID {node_id}."
            )

        if not isinstance(dofs, dict):
            raise AnalysisError(
                f"Reactions for node {node_id} must be a dictionary."
            )

        values = {}

        for dof_name in DOF_NAMES:
            value = float(dofs.get(dof_name, 0.0))

            if not np.isfinite(value):
                raise AnalysisError(
                    f"Reaction at node {node_id}, {dof_name} "
                    "is non-finite."
                )

            values[dof_name] = value

        reaction_results[node_id] = ReactionResult(
            node_id=node_id,
            fx=values["ux"],
            fy=values["uy"],
            fz=values["uz"],
            mx=values["rx"],
            my=values["ry"],
            mz=values["rz"],
        )

    # Ensure that all members have an axial-force result.
    solver_member_forces = solver_result.member_forces

    missing_forces = set(member_ids) - set(solver_member_forces)

    if missing_forces:
        raise AnalysisError(
            "Solver result is missing axial forces for member IDs: "
            f"{sorted(missing_forces)}"
        )

    member_results = {}

    for member_id in member_ids:
        axial_force = float(solver_member_forces[member_id])

        if not np.isfinite(axial_force):
            raise AnalysisError(
                f"Axial force for member {member_id} is non-finite."
            )

        member_results[member_id] = MemberResult(
            member_id=member_id,
            axial_i=axial_force,
            axial_j=axial_force,
        )

    # Preserve six local end actions for frame members.
    member_types = {
        int(member_id): str(member_type)
        for member_id, member_type
        in solver_result.member_types.items()
    }

    if set(member_types) != set(member_ids):
        raise AnalysisError(
            "Solver member types do not match the model member IDs."
        )

    member_end_actions = {}

    for member_id, ends in solver_result.member_end_actions.items():

        if member_id not in set(member_ids):
            raise AnalysisError(
                f"End actions contain unknown member ID {member_id}."
            )

        if not isinstance(ends, dict):
            raise AnalysisError(
                f"End actions for member {member_id} must be a dictionary."
            )

        converted_ends = {}

        for end_name in ("i", "j"):

            if end_name not in ends:
                raise AnalysisError(
                    f"Member {member_id} is missing end {end_name} actions."
                )

            actions = _finite_vector(
                f"Member {member_id} end {end_name} actions",
                ends[end_name],
                6,
            )

            converted_ends[end_name] = [
                float(value) for value in actions
            ]

        member_end_actions[int(member_id)] = converted_ends

    for member_id, member_type in member_types.items():
        if member_type == "frame3d" and member_id not in member_end_actions:
            raise AnalysisError(
                f"Frame member {member_id} has no end-action results."
            )

    # Calculate global equilibrium error using actual load and residual
    # vectors returned by the solver.
    equilibrium_error = _global_equilibrium_error(
        model,
        F_full,
        R_full,
    )

    max_displacement = float(solver_result.max_displacement)

    if not np.isfinite(max_displacement) or max_displacement < 0.0:
        raise AnalysisError(
            "Solver returned an invalid maximum displacement."
        )

    warnings = []

    warning = str(getattr(solver_result, "warning", "")).strip()

    if warning:
        warnings.append(warning)

    resolved_options = dict(options) if options is not None else {}

    return AnalysisResults(
        run_id=run_id or uuid4().hex,
        case_id=case_id,
        nodes=node_results,
        reactions=reaction_results,
        members=member_results,
        max_displacement=max_displacement,
        max_node_id=solver_result.max_node_id,
        equilibrium_error=equilibrium_error,
        warnings=warnings,
        stale=False,
        solver_used=str(solver_result.solver_used),
        auto_restrained_dofs={
            int(node_id): list(dofs)
            for node_id, dofs
            in solver_result.auto_restrained_dofs.items()
        },
        options_used=resolved_options,
        member_end_actions=member_end_actions,
        member_types=member_types,
    )