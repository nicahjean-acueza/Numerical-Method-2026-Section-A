"""Self-weight load generation for structural models.

Internal units:
    Force: N
    Length: m
    Density: kg/m^3
    Area: m^2
    Gravity: m/s^2

Global Z is positive upward. Self-weight is applied in -Z.

Each member's weight is distributed equally between its two endpoints.

Two modes are supported:

1. GROUP_RATIOS:
   Uses A0 and member-group ratios.

2. ASSIGNED_SECTIONS:
   Uses explicit per-member areas and material densities.

No missing properties are automatically invented.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Dict, List, Optional

from core.errors import AnalysisError
from core.options import (
    DEFAULT_A0,
    GROUP_RATIOS,
    resolve_options,
)


DEFAULT_STEEL_DENSITY = 7850.0
DEFAULT_GRAVITY = 9.815


@dataclass
class SelfWeightResult:
    """Complete output of self-weight generation."""

    per_member_A: List[float]
    per_member_density: List[float]

    member_weights: Dict[int, float]
    nodal_loads: Dict[int, Dict[str, float]]

    group_areas: Dict[str, float]
    group_weights: Dict[str, float]

    total_member_weight: float
    total_applied_gravity: float
    load_check_error: float

    density: Optional[float]
    gravity: float
    options_used: Dict[str, float]

    area_source: str


def _positive_finite(value, name):
    """Validate and return a finite positive numerical input."""

    if isinstance(value, bool):
        raise AnalysisError(
            f"{name} must be finite and positive."
        )

    try:
        value = float(value)
    except (TypeError, ValueError) as exc:
        raise AnalysisError(
            f"{name} must be finite and positive."
        ) from exc

    if not math.isfinite(value) or value <= 0.0:
        raise AnalysisError(
            f"{name} must be finite and positive."
        )

    return value


def _positive_finite_array(values, name, expected_length):
    """Validate an ordered array of positive finite values."""

    if isinstance(values, (str, bytes, dict)):
        raise AnalysisError(
            f"{name} must be an ordered numerical sequence."
        )

    try:
        values = list(values)
    except TypeError as exc:
        raise AnalysisError(
            f"{name} must be an ordered numerical sequence."
        ) from exc

    if len(values) != expected_length:
        raise AnalysisError(
            f"{name} must contain exactly {expected_length} values; "
            f"received {len(values)}."
        )

    return [
        _positive_finite(value, f"{name}[{index}]")
        for index, value in enumerate(values)
    ]


def build_self_weight_loads(
    model,
    options=None,
    density=DEFAULT_STEEL_DENSITY,
    gravity=DEFAULT_GRAVITY,
    per_member_A=None,
    per_member_density=None,
):
    """Calculate member self-weight and equivalent nodal gravity loads.

    Parameters
    ----------
    model:
        A core.model.Model containing nodes and members.

    options:
        Options for group-ratio mode. Supports A0 and RATIO_<GROUP>.
        Must be omitted or empty when assigned per-member properties
        are provided.

    density:
        Uniform mass density for group-ratio mode, in kg/m^3.

    gravity:
        Gravitational acceleration, in m/s^2.

    per_member_A:
        Optional ordered area array matching model.members.
        Used for assigned-section mode.

    per_member_density:
        Optional ordered density array matching model.members.
        Used for assigned-material mode.

    Returns
    -------
    SelfWeightResult

    Notes
    -----
    For each member:

        W_member = density_member * gravity * A_member * length

    Half the member weight is applied at each endpoint:

        Fz_i += -W_member / 2
        Fz_j += -W_member / 2

    total_applied_gravity is the positive magnitude of the total downward
    nodal load.
    """

    gravity = _positive_finite(gravity, "gravity")

    if model is None:
        raise AnalysisError("A model is required.")

    if not model.nodes:
        raise AnalysisError(
            "Cannot calculate self-weight: model has no nodes."
        )

    if not model.members:
        raise AnalysisError(
            "Cannot calculate self-weight: model has no members."
        )

    n_members = len(model.members)

    # --------------------------------------------------------
    # Resolve the property source.
    # --------------------------------------------------------

    assigned_mode = (
        per_member_A is not None
        or per_member_density is not None
    )

    if assigned_mode:

        if per_member_A is None or per_member_density is None:
            raise AnalysisError(
                "per_member_A and per_member_density "
                "must be provided together."
            )

        if options not in (None, {}):
            raise AnalysisError(
                "Group-ratio options cannot be combined with "
                "assigned per-member section properties."
            )

        member_areas = _positive_finite_array(
            per_member_A,
            "per_member_A",
            n_members,
        )

        member_densities = _positive_finite_array(
            per_member_density,
            "per_member_density",
            n_members,
        )

        resolved_options = {}
        density_value = None
        area_source = "ASSIGNED_SECTIONS"

        # Group-level areas cannot represent different assigned
        # sections within the same group, so this mapping remains empty.
        group_areas = {}

    else:

        density_value = _positive_finite(
            density,
            "density",
        )

        resolved_options = resolve_options(options)

        A0 = resolved_options["A0"]

        member_areas = []
        member_densities = [
            density_value for _ in range(n_members)
        ]

        group_areas = {}
        area_source = "GROUP_RATIOS"

    # --------------------------------------------------------
    # Validate node coordinates.
    # --------------------------------------------------------

    coords = {}

    for node in model.nodes:
        node_id = int(node.node_id)

        if node_id in coords:
            raise AnalysisError(
                f"Duplicate node ID {node_id} in model."
            )

        xyz = (
            float(node.x),
            float(node.y),
            float(node.z),
        )

        if not all(math.isfinite(value) for value in xyz):
            raise AnalysisError(
                f"Node {node_id} has non-finite coordinates."
            )

        coords[node_id] = xyz

    # --------------------------------------------------------
    # Validate member identifiers.
    # --------------------------------------------------------

    member_ids = [
        int(member.member_id)
        for member in model.members
    ]

    if len(member_ids) != len(set(member_ids)):
        raise AnalysisError(
            "Duplicate member IDs in model."
        )

    # --------------------------------------------------------
    # Prepare load containers.
    # --------------------------------------------------------

    member_weights = {}
    group_weights = {}

    nodal_vertical_loads = {
        node_id: 0.0
        for node_id in coords
    }

    total_member_weight = 0.0

    # --------------------------------------------------------
    # Calculate each member's self-weight.
    # --------------------------------------------------------

    for index, member in enumerate(model.members):

        member_id = int(member.member_id)

        start_node = int(member.start_node)
        end_node = int(member.end_node)

        if start_node not in coords:
            raise AnalysisError(
                f"Member {member_id} references unknown "
                f"start node {start_node}."
            )

        if end_node not in coords:
            raise AnalysisError(
                f"Member {member_id} references unknown "
                f"end node {end_node}."
            )

        group = str(
            getattr(member, "group", "UNCLASSIFIED")
        ).strip().upper() or "UNCLASSIFIED"

        # Select area and density in the same order as model.members.
        if assigned_mode:
            member_area = member_areas[index]
            member_density = member_densities[index]

        else:
            ratio_key = f"RATIO_{group}"

            if ratio_key not in resolved_options:
                raise AnalysisError(
                    f"Unknown member group {group!r} in member "
                    f"{member_id}. Expected one of: "
                    f"{sorted(GROUP_RATIOS)}"
                )

            ratio = _positive_finite(
                resolved_options[ratio_key],
                ratio_key,
            )

            member_area = A0 * ratio
            member_density = density_value

            member_areas.append(member_area)
            group_areas[group] = member_area

        start = coords[start_node]
        end = coords[end_node]

        dx = end[0] - start[0]
        dy = end[1] - start[1]
        dz = end[2] - start[2]

        length = math.sqrt(
            dx * dx + dy * dy + dz * dz
        )

        if not math.isfinite(length) or length <= 1e-12:
            raise AnalysisError(
                f"Member {member_id} has zero or invalid length."
            )

        weight = (
            member_density
            * gravity
            * member_area
            * length
        )

        if not math.isfinite(weight) or weight <= 0.0:
            raise AnalysisError(
                f"Member {member_id} produced invalid self-weight."
            )

        member_weights[member_id] = weight

        group_weights[group] = (
            group_weights.get(group, 0.0) + weight
        )

        total_member_weight += weight

        # Half of each member's weight goes to each endpoint.
        nodal_vertical_loads[start_node] -= weight / 2.0
        nodal_vertical_loads[end_node] -= weight / 2.0

    # --------------------------------------------------------
    # Assemble final nodal loads.
    # --------------------------------------------------------

    nodal_loads = {
        node_id: {"uz": load}
        for node_id, load in nodal_vertical_loads.items()
        if load != 0.0
    }

    total_applied_gravity = -sum(
        loads["uz"]
        for loads in nodal_loads.values()
    )

    # --------------------------------------------------------
    # Check total weight against applied nodal gravity.
    # --------------------------------------------------------

    load_check_error = abs(
        total_applied_gravity - total_member_weight
    ) / abs(total_member_weight)

    if load_check_error > 1e-12:
        raise AnalysisError(
            "Self-weight accounting failed: applied gravity "
            "does not equal the sum of member weights."
        )

    return SelfWeightResult(
        per_member_A=member_areas,
        per_member_density=member_densities,
        member_weights=member_weights,
        nodal_loads=nodal_loads,
        group_areas=group_areas,
        group_weights=group_weights,
        total_member_weight=float(total_member_weight),
        total_applied_gravity=float(total_applied_gravity),
        load_check_error=float(load_check_error),
        density=density_value,
        gravity=gravity,
        options_used=resolved_options,
        area_source=area_source,
    )