
"""Automated tests for the Tokyo Tower model importer."""

import math

from core.importer import build_model

def test_import_model_successfully():
    """Verify that the Tokyo Tower model imports successfully."""
    model = build_model()

    assert model is not None
    assert model.name == "Tokyo Tower"

def test_imported_model_counts():
    """Verify the expected number of imported model elements."""
    model = build_model()

    assert model.num_nodes == 505
    assert model.num_members == 1941
    assert model.num_supports == 16

def test_sections_and_materials_are_unassigned():
    """Verify that sections and materials remain unassigned."""
    model = build_model()

    assert len(model.sections) == 0
    assert len(model.materials) == 0

def test_member_connectivity():
    """Verify that every member references existing nodes."""
    model = build_model()

    node_ids = {node.node_id for node in model.nodes}

    for member in model.members:
        assert member.start_node in node_ids
        assert member.end_node in node_ids

def test_support_locations():
    """Verify that every support references an existing node."""
    model = build_model()

    node_ids = {node.node_id for node in model.nodes}

    for support in model.supports:
        assert support.node_id in node_ids

def test_node_coordinates_are_finite():
    """Verify that all imported node coordinates are finite."""
    model = build_model()

    for node in model.nodes:
        assert math.isfinite(node.x)
        assert math.isfinite(node.y)
        assert math.isfinite(node.z)

def test_imported_model_contains_representative_data():
    """Verify that representative model elements contain data."""
    model = build_model()

    assert model.nodes
    assert model.members
    assert model.supports

    first_node = model.nodes[0]
    first_member = model.members[0]
    first_support = model.supports[0]

    assert first_node.node_id is not None
    assert first_member.member_id is not None
    assert first_member.group
    assert first_support.node_id is not None
    assert first_support.restraint