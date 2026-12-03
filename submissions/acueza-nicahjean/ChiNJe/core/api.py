"""Public analysis API for the Tokyo Tower solver.

analyze() runs real analysis only for explicitly configured, analysis-ready
models. analyze_mock() is reserved for GUI demonstrations.

Current real-analysis scope:
- LC1: self-weight in global -Z
- Mixed truss3d/frame3d solver
- Explicit fixed DOFs from model.metadata["analysis_config"]
- Provisional group-based member areas

The conceptual Tokyo Tower baseline remains blocked while its metadata
classifies it as NOT ANALYSIS READY.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from core.errors import AnalysisError, AnalysisReadinessError
from core.mock_results import make_mock_results
from core.results import AnalysisResults
from core.options import resolve_options
from core.loading import build_self_weight_loads
from core.structure_solver import solve_structure
from core.result_adapter import structure_result_to_analysis_results
from core.property_assignment import resolve_member_properties

READY_STATUS = "READY_FOR_LINEAR_STATIC"
AREA_SOURCE = "PROVISIONAL_GROUP_RATIOS"
ASSIGNED_AREA_SOURCE = "ASSIGNED_SECTIONS"

DOF_NAMES = {"ux", "uy", "uz", "rx", "ry", "rz"}


def _items(collection: Any) -> List[Tuple[Any, Any]]:
    """Return (key, item) pairs from a dictionary or list."""
    if isinstance(collection, dict):
        return list(collection.items())

    return [(None, item) for item in collection]


def _get(item: Any, names: Tuple[str, ...], default: Any = None) -> Any:
    """Read a value from an object or dictionary."""
    for name in names:
        if isinstance(item, dict) and name in item:
            return item[name]

        if hasattr(item, name):
            return getattr(item, name)

    return default


def _model_part(model: Any, names: Tuple[str, ...]) -> Any:
    part = _get(model, names)

    if part is None:
        raise AnalysisError(
            f"Cannot find any of {names} on the model."
        )

    return part


def describe_model(model: Any):
    """Return node IDs, member IDs, support IDs and elevations."""
    node_ids = []
    z_by_node = {}

    for key, node in _items(_model_part(model, ("nodes",))):
        node_id = (
            key if key is not None
            else _get(node, ("node_id", "id"))
        )

        node_ids.append(node_id)

        if isinstance(node, (tuple, list)) and len(node) >= 3:
            z_value = node[2]
        else:
            z_value = _get(node, ("z", "z_m"), 0.0)

        z_by_node[node_id] = float(z_value)

    member_ids = []

    for key, member in _items(_model_part(model, ("members",))):
        member_ids.append(
            key if key is not None
            else _get(member, ("member_id", "id"))
        )

    support_ids = []

    for key, support in _items(_model_part(model, ("supports",))):
        support_ids.append(
            key if key is not None
            else _get(support, ("node_id", "node", "id"))
        )

    return node_ids, member_ids, support_ids, z_by_node


def list_cases() -> List[Tuple[str, str]]:
    """Return currently implemented load cases."""
    return [
        ("LC1", "Self-weight (gravity, -Z)"),
    ]


def baseline_assumptions() -> List[str]:
    """Return the current baseline assumption descriptions."""
    return [
        "PROVISIONAL: conceptual geometry, not as-built, not analysis ready.",
        "Supports: pinned (ux, uy, uz) at the 16 base nodes. "
        "ASSUMED, source restraints are TBD.",
        "All members are truss3d (pin-jointed). Rotations of truss-only "
        "nodes are restrained automatically.",
        "Material: steel, E = 200 GPa, nu = 0.30, density 7850 kg/m3, "
        "g = 9.815 m/s2.",
        "Sections: provisional circular hollow sections per member group, "
        "D/t = 20, A0 = 0.02 m2 PLACEHOLDER.",
        "Self-weight: half of each member weight is applied at each end node.",
        "Linear static analysis, small displacements. "
        "No code design checks, no capacity ratios.",
    ]


def analyze_mock(
    model: Any,
    case_id: str = "LC1",
    options: Optional[Dict[str, float]] = None,
) -> AnalysisResults:
    """Generate labeled mock results for GUI demonstration only."""

    if case_id != "LC1":
        raise AnalysisError(
            f"Load case {case_id!r} is not implemented. Available: LC1."
        )

    resolved_options = resolve_options(options)

    node_ids, member_ids, support_ids, z_by_node = describe_model(model)

    return make_mock_results(
        node_ids,
        member_ids,
        support_ids,
        z_by_node=z_by_node,
        case_id=case_id,
        options=resolved_options,
    )


def _positive_config_value(config, key):
    """Read a required finite positive numeric configuration value."""
    value = config.get(key)

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AnalysisError(
            f"analysis_config[{key!r}] must be a numeric value."
        )

    value = float(value)

    if not math.isfinite(value) or value <= 0.0:
        raise AnalysisError(
            f"analysis_config[{key!r}] must be finite and positive."
        )

    return value


def _normalise_node_dof_mapping(mapping, field_name):
    """Normalize JSON-style string node IDs to integer node IDs."""
    if not isinstance(mapping, dict) or not mapping:
        raise AnalysisError(
            f"analysis_config[{field_name!r}] must be a non-empty dictionary."
        )

    normalized = {}

    for raw_node_id, dofs in mapping.items():
        try:
            node_id = int(raw_node_id)
        except (TypeError, ValueError) as exc:
            raise AnalysisError(
                f"{field_name} contains invalid node ID {raw_node_id!r}."
            ) from exc

        if node_id in normalized:
            raise AnalysisError(
                f"{field_name} contains duplicate node ID {node_id}."
            )

        if not isinstance(dofs, (list, tuple)) or not dofs:
            raise AnalysisError(
                f"{field_name}[{node_id}] must be a non-empty DOF list."
            )

        normalized_dofs = []

        for dof in dofs:
            if dof not in DOF_NAMES:
                raise AnalysisError(
                    f"Unknown DOF {dof!r} at node {node_id}."
                )

            if dof in normalized_dofs:
                raise AnalysisError(
                    f"Duplicate DOF {dof!r} at node {node_id}."
                )

            normalized_dofs.append(dof)

        normalized[node_id] = normalized_dofs

    return normalized


def _normalise_member_type_mapping(mapping):
    """Normalize member IDs in a member-type dictionary."""
    if mapping is None:
        return None

    if not isinstance(mapping, dict):
        raise AnalysisError(
            "analysis_config['member_types'] must be a dictionary."
        )

    normalized = {}

    for raw_member_id, member_type in mapping.items():
        try:
            member_id = int(raw_member_id)
        except (TypeError, ValueError) as exc:
            raise AnalysisError(
                f"Invalid member ID {raw_member_id!r} in member_types."
            ) from exc

        if member_id in normalized:
            raise AnalysisError(
                f"Duplicate member ID {member_id} in member_types."
            )

        normalized[member_id] = member_type

    return normalized


def _validate_analysis_readiness(model):
    """Return configuration only for explicitly analysis-ready models."""

    metadata = getattr(model, "metadata", None)

    if not isinstance(metadata, dict):
        raise AnalysisReadinessError(
            "Real analysis requires model.metadata to be a dictionary."
        )

    classification = str(
        metadata.get("classification", "")
    ).upper()

    # This safeguard takes precedence over any readiness flag.
    if (
        "NOT ANALYSIS READY" in classification
        or "NOT AS-BUILT" in classification
    ):
        raise AnalysisReadinessError(
            "Real analysis is blocked: the model classification states "
            "that this model is not analysis-ready."
        )

    if metadata.get("analysis_readiness") != READY_STATUS:
        raise AnalysisReadinessError(
            "The model is not explicitly marked "
            f"{READY_STATUS!r} in model.metadata."
        )

    config = metadata.get("analysis_config")

    if not isinstance(config, dict):
        raise AnalysisError(
            "An explicit model.metadata['analysis_config'] dictionary "
            "is required."
        )

    area_source = config.get("section_area_source")

    if area_source not in (
        AREA_SOURCE,
        ASSIGNED_AREA_SOURCE,
    ):
        raise AnalysisError(
            "analysis_config['section_area_source'] must be either "
            f"{AREA_SOURCE!r} or {ASSIGNED_AREA_SOURCE!r}."
        )

    # The group-ratio mode must not silently ignore assigned
    # section or material IDs.
    if area_source == AREA_SOURCE:

        for member in getattr(model, "members", []):

            section_id = str(
                getattr(member, "section_id", "UNASSIGNED")
            ).strip().upper()

            material_id = str(
                getattr(member, "material_id", "UNASSIGNED")
            ).strip().upper()

            if section_id not in ("", "UNASSIGNED"):
                raise AnalysisError(
                    "The provisional LC1 API does not yet consume assigned "
                    f"section properties. Member {member.member_id} has "
                    f"section {section_id!r}."
                )

            if material_id not in ("", "UNASSIGNED"):
                raise AnalysisError(
                    "The provisional LC1 API cannot ignore assigned "
                    f"material properties. Member {member.member_id} "
                    f"has material {material_id!r}."
                )

    return config


def analyze(
    model: Any,
    case_id: str = "LC1",
    options: Optional[Dict[str, float]] = None,
) -> AnalysisResults:
    """Run real LC1 self-weight analysis on an explicitly ready model.

    Supported input modes:

    1. PROVISIONAL_GROUP_RATIOS
       Uses A0, group ratios, and uniform configured material properties.

    2. ASSIGNED_SECTIONS
       Uses section and material assignments for each member.

    Both modes require explicit support restraints and model readiness.

    The conceptual Tokyo Tower baseline remains blocked by its
    NOT ANALYSIS READY classification.
    """

    if case_id != "LC1":
        raise AnalysisError(
            f"Load case {case_id!r} is not implemented. Available: LC1."
        )

    config = _validate_analysis_readiness(model)

    area_source = config["section_area_source"]

    gravity = _positive_config_value(
        config,
        "gravity",
    )

    # --------------------------------------------------------
    # Validate supports.
    # --------------------------------------------------------

    fixed_dofs = _normalise_node_dof_mapping(
        config.get("fixed_dofs"),
        "fixed_dofs",
    )

    node_ids = {
        int(node.node_id)
        for node in model.nodes
    }

    if not set(fixed_dofs).issubset(node_ids):
        unknown = sorted(set(fixed_dofs) - node_ids)

        raise AnalysisError(
            f"Configured supports reference unknown nodes: {unknown}."
        )

    support_ids = {
        int(support.node_id)
        for support in getattr(model, "supports", [])
    }

    if set(fixed_dofs) != support_ids:
        raise AnalysisError(
            "Configured fixed_dofs node IDs must exactly match "
            "the model's declared support node IDs."
        )

    for support in getattr(model, "supports", []):

        restraint = str(
            getattr(support, "restraint", "TBD")
        ).strip().upper()

        if restraint in ("", "TBD", "UNASSIGNED"):
            raise AnalysisError(
                f"Support node {support.node_id} still has an "
                "unresolved restraint description."
            )

    member_types = _normalise_member_type_mapping(
        config.get("member_types")
    )

    valid_member_ids = {
        int(member.member_id)
        for member in model.members
    }

    if member_types is not None:

        if not set(member_types).issubset(valid_member_ids):
            unknown = sorted(
                set(member_types) - valid_member_ids
            )

            raise AnalysisError(
                f"member_types references unknown members: {unknown}."
            )

    # ========================================================
    # MODE 1: ASSIGNED SECTION AND MATERIAL PROPERTIES
    # ========================================================

    if area_source == ASSIGNED_AREA_SOURCE:

        if options not in (None, {}):
            raise AnalysisError(
                "A0 and group-ratio options do not apply to assigned "
                "section properties. Omit options for this analysis mode."
            )

        # Resolve all member properties in exact model order.
        properties = resolve_member_properties(
            model,
            member_types=member_types,
        )

        # Calculate self-weight using each member's own area
        # and material density.
        weight_result = build_self_weight_loads(
            model,
            gravity=gravity,
            per_member_A=properties.per_member_A,
            per_member_density=properties.per_member_density,
        )

        # General positive fallback values are needed by the solver.
        # Actual member values are supplied through the per-member arrays.
        solver_E = properties.per_member_E[0]
        solver_A = properties.per_member_A[0]

        solver_result = solve_structure(
            model,
            E=solver_E,
            A=solver_A,
            member_types=properties.member_types,
            per_member_E=properties.per_member_E,
            per_member_A=properties.per_member_A,
            G=None,
            Iy=None,
            Iz=None,
            J=None,
            poisson_ratio=0.30,
            fixed_dofs=fixed_dofs,
            applied_load=weight_result.nodal_loads,
            member_loads=None,
            per_member_frame_properties=(
                properties.frame_properties_by_member
            ),
        )

        results = structure_result_to_analysis_results(
            model,
            solver_result,
            case_id=case_id,
            options=weight_result.options_used,
        )

        results.total_member_weight = (
            weight_result.total_member_weight
        )

        results.total_applied_gravity = (
            weight_result.total_applied_gravity
        )

        results.warnings.append(
            "ASSIGNED PROPERTIES: member areas, elastic moduli, "
            "densities, and frame properties were resolved from "
            "the model's assigned section and material records."
        )

        results.warnings.append(
            "Assigned property values have not been independently "
            "verified or certified for structural design."
        )

        results.warnings.append(
            "LC1 self-weight was lumped equally to the two endpoints "
            "of each member."
        )

        results.warnings.append(
            "Support restraints were taken from the explicit "
            "analysis_config fixed_dofs mapping."
        )

        return results

    # ========================================================
    # MODE 2: PROVISIONAL GROUP-RATIO PROPERTIES
    # ========================================================

    resolved_options = resolve_options(options)

    E = _positive_config_value(config, "E")
    density = _positive_config_value(config, "density")
    poisson_ratio = _positive_config_value(
        config,
        "poisson_ratio",
    )

    if poisson_ratio >= 0.5:
        raise AnalysisError(
            "analysis_config['poisson_ratio'] must be less than 0.5."
        )

    if member_types and "frame3d" in member_types.values():

        for key in ("G", "Iy", "Iz", "J"):
            _positive_config_value(config, key)

    weight_result = build_self_weight_loads(
        model,
        options=resolved_options,
        density=density,
        gravity=gravity,
    )

    per_member_E = config.get("per_member_E")

    if per_member_E is None:
        per_member_E = [E] * len(model.members)

    solver_result = solve_structure(
        model,
        E=E,
        A=resolved_options["A0"],
        member_types=member_types,
        per_member_E=per_member_E,
        per_member_A=weight_result.per_member_A,
        G=config.get("G"),
        Iy=config.get("Iy"),
        Iz=config.get("Iz"),
        J=config.get("J"),
        poisson_ratio=poisson_ratio,
        fixed_dofs=fixed_dofs,
        applied_load=weight_result.nodal_loads,
        member_loads=None,
    )

    results = structure_result_to_analysis_results(
        model,
        solver_result,
        case_id=case_id,
        options=weight_result.options_used,
    )

    results.total_member_weight = (
        weight_result.total_member_weight
    )

    results.total_applied_gravity = (
        weight_result.total_applied_gravity
    )

    results.warnings.append(
        "PROVISIONAL INPUT: member areas were generated from A0 "
        "and member-group ratios, not from assigned section records."
    )

    results.warnings.append(
        "LC1 self-weight was lumped equally to the two endpoints "
        "of each member."
    )

    results.warnings.append(
        "Support restraints were taken from the explicit "
        "analysis_config fixed_dofs mapping."
    )

    return results


def analyze_with_loads(
    model: Any,
    nodal_loads: Optional[Dict[int, Dict[str, float]]] = None,
    member_loads: Optional[Dict[int, Dict[str, float]]] = None,
    case_id: str = "CUSTOM",
) -> AnalysisResults:
    """Run a real linear-static analysis with explicitly supplied loads.

    This API is intended for controlled benchmark models and explicitly
    configured analysis-ready models.

    Unlike analyze(), this function does not generate self-weight.
    The caller must supply the required nodal and/or member loads.

    Nodal load components use the global DOF names:
    ux, uy, uz, rx, ry, rz.

    Distributed frame-member loads use local components:
    q_y and q_z, in N/m.

    Member properties must come from explicitly assigned sections
    and materials. Provisional group-ratio properties are not accepted.
    """

    # --------------------------------------------------------
    # Validate the model's analysis readiness.
    # --------------------------------------------------------

    config = _validate_analysis_readiness(model)

    if config["section_area_source"] != ASSIGNED_AREA_SOURCE:
        raise AnalysisError(
            "analyze_with_loads() requires "
            "section_area_source='ASSIGNED_SECTIONS'."
        )

    if not isinstance(case_id, str) or not case_id.strip():
        raise AnalysisError("case_id must be a non-empty string.")

    # At least one explicit load collection is required.
    if not nodal_loads and not member_loads:
        raise AnalysisError(
            "At least one non-empty nodal_loads or member_loads "
            "dictionary must be supplied."
        )

    if nodal_loads is not None and not isinstance(nodal_loads, dict):
        raise AnalysisError("nodal_loads must be a dictionary or None.")

    if member_loads is not None and not isinstance(member_loads, dict):
        raise AnalysisError("member_loads must be a dictionary or None.")

    # --------------------------------------------------------
    # Validate supports using the same rules as analyze().
    # --------------------------------------------------------

    fixed_dofs = _normalise_node_dof_mapping(
        config.get("fixed_dofs"),
        "fixed_dofs",
    )

    node_ids = {
        int(node.node_id)
        for node in model.nodes
    }

    if not set(fixed_dofs).issubset(node_ids):
        unknown = sorted(set(fixed_dofs) - node_ids)

        raise AnalysisError(
            f"Configured supports reference unknown nodes: {unknown}."
        )

    support_ids = {
        int(support.node_id)
        for support in getattr(model, "supports", [])
    }

    if set(fixed_dofs) != support_ids:
        raise AnalysisError(
            "Configured fixed_dofs node IDs must exactly match "
            "the model's declared support node IDs."
        )

    for support in getattr(model, "supports", []):
        restraint = str(
            getattr(support, "restraint", "TBD")
        ).strip().upper()

        if restraint in ("", "TBD", "UNASSIGNED"):
            raise AnalysisError(
                f"Support node {support.node_id} still has an "
                "unresolved restraint description."
            )

    # --------------------------------------------------------
    # Resolve assigned member types and properties.
    # --------------------------------------------------------

    member_types = _normalise_member_type_mapping(
        config.get("member_types")
    )

    valid_member_ids = {
        int(member.member_id)
        for member in model.members
    }

    if member_types is not None:
        if not set(member_types).issubset(valid_member_ids):
            unknown = sorted(
                set(member_types) - valid_member_ids
            )

            raise AnalysisError(
                f"member_types references unknown members: {unknown}."
            )

    properties = resolve_member_properties(
        model,
        member_types=member_types,
    )

    if not properties.per_member_E or not properties.per_member_A:
        raise AnalysisError(
            "The model must contain members with resolved properties."
        )

    # --------------------------------------------------------
    # Run the actual structural solver with explicit loads.
    # --------------------------------------------------------

    solver_result = solve_structure(
        model,
        E=properties.per_member_E[0],
        A=properties.per_member_A[0],
        member_types=properties.member_types,
        per_member_E=properties.per_member_E,
        per_member_A=properties.per_member_A,
        G=None,
        Iy=None,
        Iz=None,
        J=None,
        poisson_ratio=0.30,
        fixed_dofs=fixed_dofs,
        applied_load=nodal_loads,
        member_loads=member_loads,
        per_member_frame_properties=(
            properties.frame_properties_by_member
        ),
    )

    # --------------------------------------------------------
    # Convert solver output into the shared results format.
    # --------------------------------------------------------

    results = structure_result_to_analysis_results(
        model,
        solver_result,
        case_id=case_id,
        options={},
    )

    results.warnings.append(
        "EXPLICIT LOADS: loads were supplied directly by the caller. "
        "Self-weight was not automatically generated or included."
    )

    results.warnings.append(
        "ASSIGNED PROPERTIES: member properties were resolved from "
        "the model's assigned section and material records. "
        "These values have not been independently certified."
    )

    results.warnings.append(
        "Support restraints were taken from the explicit "
        "analysis_config fixed_dofs mapping."
    )

    return results
