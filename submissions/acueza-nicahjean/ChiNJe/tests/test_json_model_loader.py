
"""Tests for the validated JSON model loader."""

import json
from pathlib import Path

import pytest

from core.json_model_loader import (
    ModelLoadError,
    load_json_model,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = REPO_ROOT / "models"


@pytest.mark.parametrize(
    "filename",
    [
        "tokyo_tower_demo.json",
        "tower_educational.json",
    ],
)
def test_load_tower_json_models(filename):
    """Both Tower JSON models should load without changing their data."""
    path = MODELS_DIR / filename

    # Read the original JSON as the reference data.
    original_data = json.loads(path.read_text(encoding="utf-8"))

    result = load_json_model(path)

    assert result.model.num_nodes == 505
    assert result.model.num_members == 1941
    assert result.model.num_supports == 16
    assert result.source_format == "json"
    assert Path(result.source_path) == path.resolve()

    # Compare every node ID and all three coordinates.
    original_coordinates = {
        int(node["node_id"]): (
            float(node["x"]),
            float(node["y"]),
            float(node["z"]),
        )
        for node in original_data["nodes"]
    }

    loaded_coordinates = {
        node.node_id: (
            float(node.x),
            float(node.y),
            float(node.z),
        )
        for node in result.model.nodes
    }

    assert loaded_coordinates == original_coordinates

    # Compare the complete metadata, including nested values.
    assert result.model.metadata == original_data["metadata"]

    # Confirm the tower's Z-up convention remains unchanged.
    node_505 = next(
        node for node in result.model.nodes
        if node.node_id == 505
    )

    assert (node_505.x, node_505.y, node_505.z) == (
        0.0, 0.0, 333.0
    )


def test_demo_model_reports_unassigned_properties():
    result = load_json_model(MODELS_DIR / "tokyo_tower_demo.json")

    assert any("UNASSIGNED sections" in warning for warning in result.warnings)
    assert any("UNASSIGNED materials" in warning for warning in result.warnings)


def test_educational_model_loads_without_becoming_analysis_ready():
    result = load_json_model(MODELS_DIR / "tower_educational.json")

    assert len(result.model.sections) == 13
    assert len(result.model.materials) == 1

    assert result.model.metadata["classification"].endswith(
        "NOT ANALYSIS READY"
    )

    assert "analysis_readiness" not in result.model.metadata
    assert "analysis_config" not in result.model.metadata


def test_missing_file_raises_model_load_error(tmp_path):
    missing_path = tmp_path / "missing.json"

    with pytest.raises(ModelLoadError, match="does not exist"):
        load_json_model(missing_path)


def test_invalid_json_raises_model_load_error(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{ invalid json", encoding="utf-8")

    with pytest.raises(ModelLoadError, match="Could not read JSON"):
        load_json_model(path)


def test_duplicate_node_ids_are_rejected(tmp_path):
    data = {
        "name": "Duplicate Node Test",
        "nodes": [
            {"node_id": 1, "x": 0, "y": 0, "z": 0},
            {"node_id": 1, "x": 1, "y": 0, "z": 0},
        ],
        "members": [],
        "sections": [],
        "materials": [],
        "supports": [],
        "metadata": {},
    }

    path = tmp_path / "duplicate_nodes.json"
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ModelLoadError, match="Duplicate node IDs"):
        load_json_model(path)


def test_unknown_member_endpoint_is_rejected(tmp_path):
    data = {
        "name": "Invalid Endpoint Test",
        "nodes": [
            {"node_id": 1, "x": 0, "y": 0, "z": 0},
        ],
        "members": [
            {
                "member_id": 1,
                "start_node": 1,
                "end_node": 99,
                "group": "TEST",
            }
        ],
        "sections": [],
        "materials": [],
        "supports": [],
        "metadata": {},
    }

    path = tmp_path / "invalid_endpoint.json"
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ModelLoadError, match="unknown end node 99"):
        load_json_model(path)


def test_unassigned_properties_are_allowed(tmp_path):
    """Unassigned properties are valid conceptual data, not load errors."""
    data = {
        "name": "Conceptual Model",
        "nodes": [
            {"node_id": 1, "x": 0, "y": 0, "z": 0},
            {"node_id": 2, "x": 0, "y": 0, "z": 1},
        ],
        "members": [
            {
                "member_id": 1,
                "start_node": 1,
                "end_node": 2,
                "group": "TEST",
                "section_id": "UNASSIGNED",
                "material_id": "UNASSIGNED",
            }
        ],
        "sections": [],
        "materials": [],
        "supports": [
            {"node_id": 1, "restraint": "TBD"},
        ],
        "metadata": {},
    }

    path = tmp_path / "conceptual.json"
    path.write_text(json.dumps(data), encoding="utf-8")

    result = load_json_model(path)

    assert result.model.num_members == 1
    assert len(result.warnings) == 3


def test_non_finite_coordinates_are_rejected(tmp_path):
    data = {
        "name": "Non-finite Coordinate Test",
        "nodes": [
            {"node_id": 1, "x": float("nan"), "y": 0, "z": 0},
        ],
        "members": [],
        "sections": [],
        "materials": [],
        "supports": [],
        "metadata": {},
    }

    path = tmp_path / "non_finite.json"
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ModelLoadError, match="must be finite"):
        load_json_model(path)
