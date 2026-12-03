
from pathlib import Path
from tempfile import TemporaryDirectory

from core.model import Node, Member, Support, Model


def create_test_model():
    """Create a sample Tokyo Tower model for testing."""
    n = Node(1, 0, 0, 0)
    m = Member(1, 1, 2, "LEG_RING")
    s = Support(1)

    return Model(
        name="Tokyo Tower",
        nodes=[n],
        members=[m],
        supports=[s]
    )


def test_model_creation():
    model = create_test_model()

    assert model.name == "Tokyo Tower"
    assert model.num_nodes == 1
    assert model.num_members == 1
    assert model.num_supports == 1


def test_model_to_dict():
    model = create_test_model()
    data = model.to_dict()

    assert isinstance(data, dict)
    assert data["name"] == model.name
    assert len(data["nodes"]) == 1
    assert len(data["members"]) == 1
    assert len(data["supports"]) == 1


def test_model_from_dict():
    model = create_test_model()
    restored = Model.from_dict(model.to_dict())

    assert restored.name == model.name
    assert restored.num_nodes == model.num_nodes
    assert restored.num_members == model.num_members
    assert restored.num_supports == model.num_supports


def test_model_save_load():
    model = create_test_model()

    with TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "test_model.json"

        model.save(str(file_path))
        restored = Model.load(str(file_path))

        assert restored.name == model.name
        assert restored.num_nodes == model.num_nodes
        assert restored.num_members == model.num_members
        assert restored.num_supports == model.num_supports
