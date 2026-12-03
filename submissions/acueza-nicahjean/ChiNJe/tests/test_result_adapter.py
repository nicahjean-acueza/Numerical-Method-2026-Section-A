import numpy as np
import pytest
from types import SimpleNamespace

from core.errors import AnalysisError
from core.model import Model, Node, Member
from core.result_adapter import structure_result_to_analysis_results
from core.structure_solver import solve_structure
from core.results import AnalysisResults


def _synthetic_frame_model():
    return Model(
        name="Adapter frame test",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 2.0, 0.0, 0.0),
        ],
        members=[
            Member(7, 1, 2, "TEST_FRAME"),
        ],
    )


def _synthetic_frame_result(reaction_x=-10.0):
    """Create a controlled solver-result object for adapter mapping tests."""

    u_full = np.array(
        [
            0.001, 0.002, 0.003, 0.004, 0.005, 0.006,
            0.010, 0.020, 0.030, 0.040, 0.050, 0.060,
        ],
        dtype=float,
    )

    F_full = np.zeros(12, dtype=float)
    F_full[6] = 10.0

    R_full = np.zeros(12, dtype=float)
    R_full[0] = reaction_x

    return SimpleNamespace(
        solver_used="own_lu",
        auto_restrained_dofs={},
        fixed_dof_ids=[0],
        free_dof_ids=list(range(1, 12)),
        u_full=u_full,
        reactions={1: {"ux": reaction_x}},
        member_forces={7: 1234.0},
        member_end_actions={
            7: {
                "i": [-1234.0, 2.0, 3.0, 4.0, 5.0, 6.0],
                "j": [1234.0, -2.0, -3.0, -4.0, -5.0, -6.0],
            }
        },
        member_types={7: "frame3d"},
        K_full=np.zeros((12, 12), dtype=float),
        K_ff=np.zeros((11, 11), dtype=float),
        F_full=F_full,
        R_full=R_full,
        max_displacement=float(
            np.linalg.norm(u_full[6:9])
        ),
        max_node_id=2,
        n_nodes=2,
        warning="",
    )


def _b4_truss_model():
    """Small stable three-leg spatial truss for solver-to-adapter testing."""

    return Model(
        name="Adapter B4 truss test",
        nodes=[
            Node(1, 3.0, 0.0, 0.0),
            Node(2, -1.5, 2.598076, 0.0),
            Node(3, -1.5, -2.598076, 0.0),
            Node(4, 0.0, 0.0, 4.0),
        ],
        members=[
            Member(1, 1, 4, "LEG"),
            Member(2, 2, 4, "LEG"),
            Member(3, 3, 4, "LEG"),
        ],
    )


def test_adapter_maps_six_dof_displacements_and_reactions():
    model = _synthetic_frame_model()
    solver_result = _synthetic_frame_result()

    results = structure_result_to_analysis_results(
        model,
        solver_result,
        case_id="TEST",
        run_id="adapter-test-001",
    )

    assert results.run_id == "adapter-test-001"
    assert results.case_id == "TEST"
    assert results.solver_used == "own_lu"
    assert results.is_mock is False

    assert set(results.nodes) == {1, 2}

    assert results.nodes[1].ux == pytest.approx(0.001)
    assert results.nodes[1].ry == pytest.approx(0.005)
    assert results.nodes[2].ux == pytest.approx(0.010)
    assert results.nodes[2].rz == pytest.approx(0.060)

    assert set(results.reactions) == {1}
    assert results.reactions[1].fx == pytest.approx(-10.0)
    assert results.reactions[1].fy == pytest.approx(0.0)
    assert results.reactions[1].fz == pytest.approx(0.0)

    assert results.members[7].axial_i == pytest.approx(1234.0)
    assert results.members[7].axial_j == pytest.approx(1234.0)

    assert results.member_types == {7: "frame3d"}

    assert results.member_end_actions[7]["i"] == pytest.approx(
        [-1234.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    )
    assert results.member_end_actions[7]["j"] == pytest.approx(
        [1234.0, -2.0, -3.0, -4.0, -5.0, -6.0]
    )


def test_adapter_computes_global_equilibrium_error():
    model = _synthetic_frame_model()

    balanced_result = _synthetic_frame_result(reaction_x=-10.0)

    balanced = structure_result_to_analysis_results(
        model,
        balanced_result,
    )

    assert balanced.equilibrium_error == pytest.approx(0.0)

    unbalanced_result = _synthetic_frame_result(reaction_x=-9.0)

    unbalanced = structure_result_to_analysis_results(
        model,
        unbalanced_result,
    )

    assert unbalanced.equilibrium_error > 0.0
    assert unbalanced.equilibrium_error == pytest.approx(1.0 / 19.0)


def test_adapter_rejects_wrong_displacement_vector_size():
    model = _synthetic_frame_model()
    solver_result = _synthetic_frame_result()

    solver_result.u_full = np.zeros(11)

    with pytest.raises(AnalysisError, match="u_full"):
        structure_result_to_analysis_results(
            model,
            solver_result,
        )


def test_adapter_rejects_missing_member_axial_force():
    model = _synthetic_frame_model()
    solver_result = _synthetic_frame_result()

    solver_result.member_forces = {}

    with pytest.raises(AnalysisError, match="missing axial forces"):
        structure_result_to_analysis_results(
            model,
            solver_result,
        )


def test_adapter_rejects_frame_without_end_actions():
    model = _synthetic_frame_model()
    solver_result = _synthetic_frame_result()

    solver_result.member_end_actions = {}

    with pytest.raises(AnalysisError, match="no end-action results"):
        structure_result_to_analysis_results(
            model,
            solver_result,
        )


def test_new_member_results_survive_json_round_trip():
    model = _synthetic_frame_model()
    solver_result = _synthetic_frame_result()

    results = structure_result_to_analysis_results(
        model,
        solver_result,
    )

    restored = AnalysisResults.from_json(results.to_json())

    assert restored == results
    assert restored.member_types == {7: "frame3d"}
    assert restored.member_end_actions[7]["i"] == pytest.approx(
        [-1234.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    )


def test_real_truss_solver_result_maps_into_shared_contract():
    model = _b4_truss_model()

    solver_result = solve_structure(
        model,
        E=200e9,
        A=0.002,
        fixed_dofs={
            1: ["ux", "uy", "uz"],
            2: ["ux", "uy", "uz"],
            3: ["ux", "uy", "uz"],
        },
        applied_load={
            4: {"uz": -3000.0},
        },
    )

    assert solver_result.F_full.shape == (24,)
    assert solver_result.R_full.shape == (24,)

    results = structure_result_to_analysis_results(
        model,
        solver_result,
        case_id="B4-TEST",
    )

    assert results.is_mock is False
    assert results.solver_used == solver_result.solver_used

    assert set(results.nodes) == {1, 2, 3, 4}
    assert set(results.members) == {1, 2, 3}

    assert results.nodes[4].uz < 0.0

    assert results.member_types == {
        1: "truss3d",
        2: "truss3d",
        3: "truss3d",
    }

    assert results.auto_restrained_dofs

    # The three support nodes must be represented in the reaction results.
    assert {1, 2, 3}.issubset(set(results.reactions))

    # Global equilibrium should be close to zero for this benchmark.
    assert results.equilibrium_error < 1e-10

    # The applied vertical load is -3000 N; the support reactions
    # should balance it.
    total_vertical_reaction = sum(
        results.reactions[node_id].fz
        for node_id in (1, 2, 3)
    )

    assert total_vertical_reaction == pytest.approx(
        3000.0,
        rel=1e-9,
        abs=1e-8,
    )