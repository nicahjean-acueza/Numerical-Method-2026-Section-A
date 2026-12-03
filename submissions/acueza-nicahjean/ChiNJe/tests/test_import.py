"""Tests for importing the Tokyo Tower model."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.importer import build_model
from core.model import Model


def test_import_counts():
    """Import must produce exactly 505 nodes, 1941 members, 16 supports."""
    model = build_model()
    assert isinstance(model, Model), "build_model must return a Model instance"
    assert model.num_nodes == 505, f"Expected 505 nodes, got {model.num_nodes}"
    assert model.num_members == 1941, f"Expected 1941 members, got {model.num_members}"
    assert model.num_supports == 16, f"Expected 16 supports, got {model.num_supports}"


def test_import_node_ids_unique():
    """Node IDs must be unique."""
    model = build_model()
    ids = [n.node_id for n in model.nodes]
    assert len(ids) == len(set(ids)), "Node IDs must be unique"


def test_import_members_connectivity():
    """Members must reference valid nodes."""
    model = build_model()
    node_ids = {n.node_id for n in model.nodes}
    for m in model.members:
        assert m.start_node in node_ids, f"Member {m.member_id} references unknown start node {m.start_node}"
        assert m.end_node in node_ids, f"Member {m.member_id} references unknown end node {m.end_node}"


def test_import_section_and_material_unassigned():
    """Section and material IDs must remain UNASSIGNED (decisions made later)."""
    model = build_model()
    for m in model.members:
        assert m.section_id == "UNASSIGNED", f"Member {m.member_id} has section_id={m.section_id}, expected UNASSIGNED"
        assert m.material_id == "UNASSIGNED", f"Member {m.member_id} has material_id={m.material_id}, expected UNASSIGNED"


def test_import_support_restraint_tbd():
    """All support restraints must be TBD (decisions made later)."""
    model = build_model()
    for s in model.supports:
        assert s.restraint == "TBD", f"Support {s.node_id} has restraint={s.restraint}, expected TBD"


def test_import_visual_context_not_part_of_fem():
    """Visual context must not create FEM model entries (checked separately)."""
    # The importer returns only the FEM model; visual context is documented
    # but not part of the model. We verify by checking node count is 505,
    # not including visual-only nodes if any exist in visual_context.csv.
    model = build_model()
    assert model.num_nodes == 505, "FEM model must have exactly 505 nodes"
