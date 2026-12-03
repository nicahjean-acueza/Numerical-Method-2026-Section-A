"""Tests for JSON round-trip (save/load) of the Model."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json

from core.importer import build_model
from core.model import Model


def _get_models_dir() -> str:
    """Get the absolute path to the models directory."""
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    models_dir = os.path.join(repo_root, "models")
    os.makedirs(models_dir, exist_ok=True)
    return models_dir


def test_json_roundtrip_identical():
    """JSON round-trip must produce an identical model."""
    model = build_model()

    # Save
    path = os.path.join(_get_models_dir(), "test_roundtrip.json")
    model.save(path)

    # Load
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    loaded = Model.from_dict(data)

    # Compare
    assert loaded.name == model.name
    assert len(loaded.nodes) == len(model.nodes)
    assert len(loaded.members) == len(model.members)
    assert len(loaded.sections) == len(model.sections)
    assert len(loaded.materials) == len(model.materials)
    assert len(loaded.supports) == len(model.supports)

    for orig_node, new_node in zip(model.nodes, loaded.nodes):
        assert orig_node.to_dict() == new_node.to_dict()

    for orig_member, new_member in zip(model.members, loaded.members):
        assert orig_member.to_dict() == new_member.to_dict()

    for orig_section, new_section in zip(model.sections, loaded.sections):
        assert orig_section.to_dict() == new_section.to_dict()

    for orig_material, new_material in zip(model.materials, loaded.materials):
        assert orig_material.to_dict() == new_material.to_dict()

    for orig_support, new_support in zip(model.supports, loaded.supports):
        assert orig_support.to_dict() == new_support.to_dict()

    assert loaded.metadata == model.metadata

    # Cleanup
    os.remove(path)


def test_model_save_and_load():
    """Model.save and Model.load must work end-to-end."""
    model = build_model()

    path = os.path.join(_get_models_dir(), "test_save_load.json")
    model.save(path)

    loaded = Model.load(path)

    assert loaded.name == model.name
    assert len(loaded.nodes) == 505
    assert len(loaded.members) == 1941
    assert len(loaded.supports) == 16

    os.remove(path)

