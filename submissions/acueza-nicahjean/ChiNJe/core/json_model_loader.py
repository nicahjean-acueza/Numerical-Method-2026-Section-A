
"""Validated JSON model loading.

This module validates structural data consistency only.
It does not determine whether a model is suitable for engineering analysis.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.model import Model


class ModelLoadError(Exception):
    """Raised when a JSON model cannot be loaded or is structurally invalid."""


@dataclass
class ModelLoadResult:
    """A loaded model together with information about its source."""

    model: Model
    source_path: str
    source_format: str
    warnings: list[str]


def _require_list(data: dict, key: str, required: bool = False) -> list:
    """Return a model collection after checking its type."""
    if key not in data:
        if required:
            raise ModelLoadError(f"Missing required collection: '{key}'.")
        return []

    value = data[key]
    if not isinstance(value, list):
        raise ModelLoadError(f"'{key}' must be a JSON array.")

    return value


def _require_int(value: Any, field: str, index: int) -> int:
    """Validate an integer identifier without silently truncating decimals."""
    if isinstance(value, bool):
        raise ModelLoadError(
            f"{field} at item {index} must be an integer, not a boolean."
        )

    try:
        converted = int(value)
    except (TypeError, ValueError, OverflowError):
        raise ModelLoadError(
            f"{field} at item {index} must be a valid integer."
        ) from None

    if isinstance(value, float) and not value.is_integer():
        raise ModelLoadError(
            f"{field} at item {index} must be a whole number."
        )

    return converted


def _require_finite_number(value: Any, field: str, index: int) -> None:
    """Ensure a numeric field can be converted to a finite float."""
    if isinstance(value, bool):
        raise ModelLoadError(
            f"{field} at item {index} must be numeric."
        )

    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ModelLoadError(
            f"{field} at item {index} must be numeric."
        ) from None

    if not math.isfinite(number):
        raise ModelLoadError(
            f"{field} at item {index} must be finite."
        )


def _require_unique(values: list, description: str) -> None:
    """Reject duplicate identifiers."""
    if len(values) != len(set(values)):
        raise ModelLoadError(f"Duplicate {description} found.")


def _validate_model_data(data: Any) -> list[str]:
    """Validate the JSON structure and references without assessing readiness."""
    if not isinstance(data, dict):
        raise ModelLoadError("The JSON root must be an object.")

    nodes = _require_list(data, "nodes", required=True)
    members = _require_list(data, "members", required=True)
    sections = _require_list(data, "sections")
    materials = _require_list(data, "materials")
    supports = _require_list(data, "supports")

    if "metadata" in data and data["metadata"] is not None:
        if not isinstance(data["metadata"], dict):
            raise ModelLoadError("'metadata' must be a JSON object.")

    # Validate nodes.
    node_ids = []

    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            raise ModelLoadError(f"Node at item {index} must be an object.")

        for field in ("node_id", "x", "y", "z"):
            if field not in node:
                raise ModelLoadError(
                    f"Node at item {index} is missing '{field}'."
                )

        node_id = _require_int(node["node_id"], "node_id", index)
        node_ids.append(node_id)

        for field in ("x", "y", "z"):
            _require_finite_number(node[field], field, index)

    _require_unique(node_ids, "node IDs")
    known_node_ids = set(node_ids)

    # Validate sections.
    section_ids = []

    for index, section in enumerate(sections):
        if not isinstance(section, dict):
            raise ModelLoadError(
                f"Section at item {index} must be an object."
            )

        if "section_id" not in section:
            raise ModelLoadError(
                f"Section at item {index} is missing 'section_id'."
            )

        section_id = str(section["section_id"])
        if not section_id:
            raise ModelLoadError(
                f"Section at item {index} has an empty section ID."
            )

        section_ids.append(section_id)

        for field in (
            "outside_diameter",
            "wall_thickness",
            "area",
            "moment_of_inertia",
            "torsional_constant",
            "moment_of_inertia_y",
            "moment_of_inertia_z",
        ):
            if section.get(field) is not None:
                _require_finite_number(section[field], field, index)

    _require_unique(section_ids, "section IDs")
    known_section_ids = set(section_ids)

    # Validate materials.
    material_ids = []

    for index, material in enumerate(materials):
        if not isinstance(material, dict):
            raise ModelLoadError(
                f"Material at item {index} must be an object."
            )

        if "material_id" not in material:
            raise ModelLoadError(
                f"Material at item {index} is missing 'material_id'."
            )

        material_id = str(material["material_id"])
        if not material_id:
            raise ModelLoadError(
                f"Material at item {index} has an empty material ID."
            )

        material_ids.append(material_id)

        for field in (
            "elastic_modulus",
            "poissons_ratio",
            "density",
            "yield_strength",
        ):
            if material.get(field) is not None:
                _require_finite_number(material[field], field, index)

    _require_unique(material_ids, "material IDs")
    known_material_ids = set(material_ids)

    # Validate members and their references.
    member_ids = []
    unassigned_sections = 0
    unassigned_materials = 0

    for index, member in enumerate(members):
        if not isinstance(member, dict):
            raise ModelLoadError(
                f"Member at item {index} must be an object."
            )

        required_fields = (
            "member_id",
            "start_node",
            "end_node",
            "group",
        )

        for field in required_fields:
            if field not in member:
                raise ModelLoadError(
                    f"Member at item {index} is missing '{field}'."
                )

        member_id = _require_int(
            member["member_id"], "member_id", index
        )
        start_node = _require_int(
            member["start_node"], "start_node", index
        )
        end_node = _require_int(
            member["end_node"], "end_node", index
        )

        member_ids.append(member_id)

        if start_node == end_node:
            raise ModelLoadError(
                f"Member {member_id} has the same start and end node."
            )

        if start_node not in known_node_ids:
            raise ModelLoadError(
                f"Member {member_id} references unknown start node "
                f"{start_node}."
            )

        if end_node not in known_node_ids:
            raise ModelLoadError(
                f"Member {member_id} references unknown end node "
                f"{end_node}."
            )

        section_id = str(member.get("section_id", "UNASSIGNED"))
        material_id = str(member.get("material_id", "UNASSIGNED"))

        if section_id == "UNASSIGNED":
            unassigned_sections += 1
        elif section_id not in known_section_ids:
            raise ModelLoadError(
                f"Member {member_id} references unknown section "
                f"'{section_id}'."
            )

        if material_id == "UNASSIGNED":
            unassigned_materials += 1
        elif material_id not in known_material_ids:
            raise ModelLoadError(
                f"Member {member_id} references unknown material "
                f"'{material_id}'."
            )

    _require_unique(member_ids, "member IDs")

    # Validate supports.
    support_node_ids = []

    for index, support in enumerate(supports):
        if not isinstance(support, dict):
            raise ModelLoadError(
                f"Support at item {index} must be an object."
            )

        if "node_id" not in support:
            raise ModelLoadError(
                f"Support at item {index} is missing 'node_id'."
            )

        node_id = _require_int(
            support["node_id"], "support node_id", index
        )
        support_node_ids.append(node_id)

        if node_id not in known_node_ids:
            raise ModelLoadError(
                f"Support references unknown node {node_id}."
            )

    _require_unique(support_node_ids, "support node IDs")

    # Warnings describe explicit data gaps, not analysis readiness.
    warnings = []

    if unassigned_sections:
        warnings.append(
            f"{unassigned_sections} member(s) have UNASSIGNED sections."
        )

    if unassigned_materials:
        warnings.append(
            f"{unassigned_materials} member(s) have UNASSIGNED materials."
        )

    tbd_supports = sum(
        1
        for support in supports
        if str(support.get("restraint", "TBD")).upper() == "TBD"
    )

    if tbd_supports:
        warnings.append(
            f"{tbd_supports} support(s) have TBD restraints."
        )

    return warnings


def load_json_model(path: str | Path) -> ModelLoadResult:
    """Load and structurally validate a JSON model.

    This function does not assign missing properties, infer restraints,
    change coordinates, or approve a model for structural analysis.
    """
    source = Path(path).expanduser()

    if not source.exists():
        raise ModelLoadError(f"Model file does not exist: {source}")

    if not source.is_file():
        raise ModelLoadError(f"Model path is not a file: {source}")

    # Read once for validation and useful error reporting.
    try:
        with source.open("r", encoding="utf-8") as file:
            raw_data = json.load(file)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ModelLoadError(
            f"Could not read JSON model '{source}': {exc}"
        ) from exc

    warnings = _validate_model_data(raw_data)

    # Reuse the existing Model deserializer.
    try:
        model = Model.load(str(source))
    except (OSError, UnicodeError, json.JSONDecodeError,
            KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ModelLoadError(
            f"Could not convert JSON data into a Model: {exc}"
        ) from exc

    return ModelLoadResult(
        model=model,
        source_path=str(source.resolve()),
        source_format="json",
        warnings=warnings,
    )
