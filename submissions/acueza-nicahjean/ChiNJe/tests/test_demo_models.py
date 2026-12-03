import json
from pathlib import Path

import pytest

from core.demo_models import (
    DEFAULT_LATERAL_LOAD_N,
    build_portal_frame_demo,
    portal_frame_demo_loads,
    run_portal_frame_demo,
)
from core.model import Model

ROOT = Path(__file__).resolve().parents[1]
DEMO_JSON = ROOT / "models" / "demo_portal_frame.json"


def _normalised(model):
    """Dictionary after a JSON round trip (integer keys become strings)."""
    return json.loads(json.dumps(model.to_dict()))


def _assert_same_results(a, b):
    assert set(a.nodes) == set(b.nodes)
    for node_id in a.nodes:
        for dof in ("ux", "uy", "uz", "rx", "ry", "rz"):
            assert getattr(a.nodes[node_id], dof) == pytest.approx(
                getattr(b.nodes[node_id], dof), rel=1e-9, abs=1e-15
            )
    assert set(a.reactions) == set(b.reactions)
    for node_id in a.reactions:
        for comp in ("fx", "fy", "fz", "mx", "my", "mz"):
            assert getattr(a.reactions[node_id], comp) == pytest.approx(
                getattr(b.reactions[node_id], comp), rel=1e-9, abs=1e-9
            )


def test_save_and_load_round_trip(tmp_path):
    built = build_portal_frame_demo()
    path = tmp_path / "demo.json"
    built.save(str(path))
    loaded = Model.load(str(path))
    assert _normalised(loaded) == _normalised(built)


def test_committed_demo_json_exists_and_matches_builder():
    assert DEMO_JSON.exists(), "Run: python -m scripts.make_demo_models"
    loaded = Model.load(str(DEMO_JSON))
    assert _normalised(loaded) == _normalised(build_portal_frame_demo())


def test_loaded_and_built_models_give_same_real_results():
    assert DEMO_JSON.exists(), "Run: python -m scripts.make_demo_models"
    loaded = Model.load(str(DEMO_JSON))
    from_loaded = run_portal_frame_demo(loaded)
    from_built = run_portal_frame_demo(build_portal_frame_demo())
    _assert_same_results(from_loaded, from_built)


def test_demo_results_are_real_and_in_equilibrium():
    results = run_portal_frame_demo()
    assert results.is_mock is False
    assert results.solver_used != "MOCK"
    assert results.equilibrium_error < 1e-9
    assert results.member_types == {1: "frame3d", 2: "frame3d", 3: "frame3d"}


def test_demo_matches_b3_reference_values():
    results = run_portal_frame_demo()
    assert results.nodes[2].ux == pytest.approx(0.00533746976853, rel=1e-3)
    assert results.nodes[3].ux == pytest.approx(0.0053314721301, rel=1e-3)
    assert results.reactions[1].fx == pytest.approx(-10003.935950, rel=1e-3)
    assert results.reactions[4].fx == pytest.approx(-9996.064050, rel=1e-3)


def test_doubling_the_load_doubles_the_response():
    base = run_portal_frame_demo(lateral_force_n=DEFAULT_LATERAL_LOAD_N)
    double = run_portal_frame_demo(lateral_force_n=2 * DEFAULT_LATERAL_LOAD_N)
    assert double.nodes[2].ux == pytest.approx(2 * base.nodes[2].ux, rel=1e-9)
    assert double.reactions[1].fx == pytest.approx(
        2 * base.reactions[1].fx, rel=1e-9
    )


def test_demo_loads_helper_shape():
    assert portal_frame_demo_loads(5000.0) == {2: {"ux": 5000.0}}
