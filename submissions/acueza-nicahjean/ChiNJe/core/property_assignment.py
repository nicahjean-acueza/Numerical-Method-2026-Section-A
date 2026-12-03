"""Resolve material and section assignments for structural members.

This module:
- Matches each member to its assigned Material and Section.
- Resolves per-member E, A and density.
- Resolves explicit frame properties for frame3d members.
- Preserves the exact ordering of model.members.
- Rejects incomplete or invalid assignments.

It does not modify the model, run the solver, or invent missing properties.

Internal units:
    E, G: Pa
    A: m^2
    Iy, Iz, J: m^4
    Density: kg/m^3
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Dict, List, Optional


from core.errors import AnalysisError


VALID_MEMBER_TYPES = {"truss3d", "frame3d"}
UNASSIGNED_IDS = {"", "UNASSIGNED", "TBD", "NONE", "NULL"}


@dataclass
class ResolvedMemberProperties:
    """Property arrays and mappings in model member order."""

    member_ids: List[int]
    section_ids: List[str]
    material_ids: List[str]

    per_member_E: List[float]
    per_member_A: List[float]
    per_member_density: List[float]

    member_types: Dict[int, str]

    # Only frame members appear in this mapping.
    # Each entry contains E, G, A, Iy, Iz, J and poisson_ratio.
    frame_properties_by_member: Dict[int, Dict[str, float]]


def _positive_finite(value, description: str) -> float:
    """Validate and return a positive finite floating-point value."""

    if isinstance(value, bool):
        raise AnalysisError(
            f"{description} must be a finite positive number."
        )

    if not isinstance(value, (int, float)):
        raise AnalysisError(
            f"{description} must be numeric."
        )

    value = float(value)

    if not math.isfinite(value) or value <= 0.0:
        raise AnalysisError(
            f"{description} must be finite and positive."
        )

    return value


def _normalise_assignment_id(value, description: str) -> str:
    """Reject empty and placeholder assignment IDs."""

    if value is None:
        raise AnalysisError(
            f"{description} is missing."
        )

    identifier = str(value).strip()

    if identifier.upper() in UNASSIGNED_IDS:
        raise AnalysisError(
            f"{description} is unassigned: {identifier!r}."
        )

    return identifier


def _build_unique_index(items, id_attribute: str, entity_name: str):
    """Build an ID lookup and reject duplicate identifiers."""

    index = {}

    for item in items:
        identifier = _normalise_assignment_id(
            getattr(item, id_attribute, None),
            f"{entity_name} ID",
        )

        if identifier in index:
            raise AnalysisError(
                f"Duplicate {entity_name} ID {identifier!r}."
            )

        index[identifier] = item

    return index


def _resolve_member_types(model, member_types=None):
    """Resolve member types, defaulting unspecified members to truss3d."""

    valid_member_ids = {
        int(member.member_id)
        for member in model.members
    }

    if member_types is None:
        return {
            member_id: "truss3d"
            for member_id in valid_member_ids
        }

    if not isinstance(member_types, dict):
        raise AnalysisError(
            "member_types must be a dictionary."
        )

    resolved = {
        member_id: "truss3d"
        for member_id in valid_member_ids
    }

    seen = set()

    for raw_id, member_type in member_types.items():
        try:
            member_id = int(raw_id)
        except (TypeError, ValueError) as exc:
            raise AnalysisError(
                f"Invalid member ID in member_types: {raw_id!r}."
            ) from exc

        if member_id in seen:
            raise AnalysisError(
                f"Duplicate member type assignment for {member_id}."
            )

        seen.add(member_id)

        if member_id not in valid_member_ids:
            raise AnalysisError(
                f"Member type assignment references unknown member "
                f"{member_id}."
            )

        if member_type not in VALID_MEMBER_TYPES:
            raise AnalysisError(
                f"Unsupported member type {member_type!r} "
                f"for member {member_id}."
            )

        resolved[member_id] = member_type

    return resolved


def resolve_member_properties(
    model,
    member_types: Optional[dict] = None,
) -> ResolvedMemberProperties:
    """Resolve and validate every member's section and material data.

    The returned arrays follow the exact ordering of model.members.
    They can therefore be passed to the mixed solver's per-member
    property inputs without reordering.

    Truss members require:
        Material.elastic_modulus
        Material.density
        Section.area

    Frame members additionally require:
        Material.poissons_ratio
        Section.moment_of_inertia_y
        Section.moment_of_inertia_z
        Section.torsional_constant

    The legacy Section.moment_of_inertia field is deliberately not
    substituted for either Iy or Iz.
    """

    if model is None:
        raise AnalysisError("A model is required.")

    nodes = getattr(model, "nodes", None)
    members = getattr(model, "members", None)
    sections = getattr(model, "sections", None)
    materials = getattr(model, "materials", None)

    if not nodes:
        raise AnalysisError("The model contains no nodes.")

    if not members:
        raise AnalysisError("The model contains no members.")

    if sections is None or materials is None:
        raise AnalysisError(
            "The model must contain sections and materials collections."
        )

    section_index = _build_unique_index(
        sections,
        "section_id",
        "section",
    )

    material_index = _build_unique_index(
        materials,
        "material_id",
        "material",
    )

    resolved_types = _resolve_member_types(
        model,
        member_types,
    )

    member_ids = []
    section_ids = []
    material_ids = []

    per_member_E = []
    per_member_A = []
    per_member_density = []

    frame_properties_by_member = {}

    for member in members:
        member_id = int(member.member_id)

        section_id = _normalise_assignment_id(
            getattr(member, "section_id", None),
            f"Section assignment for member {member_id}",
        )

        material_id = _normalise_assignment_id(
            getattr(member, "material_id", None),
            f"Material assignment for member {member_id}",
        )

        if section_id not in section_index:
            raise AnalysisError(
                f"Member {member_id} references unknown section "
                f"{section_id!r}."
            )

        if material_id not in material_index:
            raise AnalysisError(
                f"Member {member_id} references unknown material "
                f"{material_id!r}."
            )

        section = section_index[section_id]
        material = material_index[material_id]

        E = _positive_finite(
            getattr(material, "elastic_modulus", None),
            f"Material {material_id} elastic_modulus "
            f"for member {member_id}",
        )

        density = _positive_finite(
            getattr(material, "density", None),
            f"Material {material_id} density "
            f"for member {member_id}",
        )

        area = _positive_finite(
            getattr(section, "area", None),
            f"Section {section_id} area "
            f"for member {member_id}",
        )

        member_type = resolved_types[member_id]

        member_ids.append(member_id)
        section_ids.append(section_id)
        material_ids.append(material_id)

        per_member_E.append(E)
        per_member_A.append(area)
        per_member_density.append(density)

        if member_type == "frame3d":
            poisson_ratio = _positive_finite(
                getattr(material, "poissons_ratio", None),
                f"Material {material_id} poissons_ratio "
                f"for frame member {member_id}",
            )

            if poisson_ratio >= 0.5:
                raise AnalysisError(
                    f"Material {material_id} poissons_ratio must "
                    "be less than 0.5."
                )

            Iy = _positive_finite(
                getattr(section, "moment_of_inertia_y", None),
                f"Section {section_id} moment_of_inertia_y "
                f"for frame member {member_id}",
            )

            Iz = _positive_finite(
                getattr(section, "moment_of_inertia_z", None),
                f"Section {section_id} moment_of_inertia_z "
                f"for frame member {member_id}",
            )

            J = _positive_finite(
                getattr(section, "torsional_constant", None),
                f"Section {section_id} torsional_constant "
                f"for frame member {member_id}",
            )

            G = E / (2.0 * (1.0 + poisson_ratio))

            frame_properties_by_member[member_id] = {
                "E": E,
                "G": G,
                "A": area,
                "Iy": Iy,
                "Iz": Iz,
                "J": J,
                "poisson_ratio": poisson_ratio,
            }

    return ResolvedMemberProperties(
        member_ids=member_ids,
        section_ids=section_ids,
        material_ids=material_ids,
        per_member_E=per_member_E,
        per_member_A=per_member_A,
        per_member_density=per_member_density,
        member_types=resolved_types,
        frame_properties_by_member=frame_properties_by_member,
    )