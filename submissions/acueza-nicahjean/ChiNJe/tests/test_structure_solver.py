
"""Production-solver validation for mixed 3D truss/frame structures.

These tests call core.structure_solver.solve_structure directly.

Reference benchmarks:
    B1: simply supported beam
    B2a: cantilever with tip load
    B2b: cantilever with uniform load
    B3: portal frame
    B4: 3D tripod truss
"""

import numpy as np
import pytest

from core.errors import AnalysisError
from core.frame3d import Frame3D
from core.model import Model, Node, Member
from core.structure_solver import solve_structure


E = 200e9
G = E / (2.0 * (1.0 + 0.3))
A = 0.05
I = 8.0e-5
J = 1.0e-4

L_B1 = 6.0
W_B1 = 10000.0


# ============================================================
# HELPERS
# ============================================================

def _member(member_id, start, end):
    return Member(
        member_id,
        start,
        end,
        "TEST",
        "UNASSIGNED",
        "UNASSIGNED",
    )


def _frame_properties():
    return {
        "E": E,
        "A": A,
        "G": G,
        "Iy": I,
        "Iz": I,
        "J": J,
    }


def _beam_model(number_of_elements, length):
    """Create a straight horizontal beam model."""

    nodes = []
    members = []

    for i in range(number_of_elements + 1):
        x = length * i / number_of_elements
        nodes.append(Node(i + 1, x, 0.0, 0.0))

    for i in range(number_of_elements):
        members.append(_member(i + 1, i + 1, i + 2))

    return Model(
        name="Frame benchmark beam",
        nodes=nodes,
        members=members,
    )


def _b4_model():
    """The original 3D tripod benchmark."""

    nodes = [
        Node(1, 3.0, 0.0, 0.0),
        Node(2, -1.5, 2.598076, 0.0),
        Node(3, -1.5, -2.598076, 0.0),
        Node(4, 0.0, 0.0, 4.0),
    ]

    members = [
        _member(1, 4, 1),
        _member(2, 4, 2),
        _member(3, 4, 3),
    ]

    return Model(
        name="B4 production solver",
        nodes=nodes,
        members=members,
    )


def _b3_model():
    """Four-node portal frame benchmark."""

    nodes = [
        Node(1, 0.0, 0.0, 0.0),  # A
        Node(2, 0.0, 0.0, 4.0),  # B
        Node(3, 6.0, 0.0, 4.0),  # C
        Node(4, 6.0, 0.0, 0.0),  # D
    ]

    members = [
        _member(1, 1, 2),  # A-B
        _member(2, 2, 3),  # B-C
        _member(3, 4, 3),  # D-C
    ]

    return Model(
        name="B3 production solver",
        nodes=nodes,
        members=members,
    )


# ============================================================
# B4: ORIGINAL TRUSS REGRESSION THROUGH NEW SOLVER
# ============================================================

def test_structure_solver_b4_truss_forces_and_reactions():
    model = _b4_model()

    result = solve_structure(
        model,
        E=E,
        A=0.002,
        fixed_dofs={
            1: ["ux", "uy", "uz"],
            2: ["ux", "uy", "uz"],
            3: ["ux", "uy", "uz"],
        },
        applied_load={
            4: {"uz": -60000.0}
        },
    )

    assert result.member_forces[1] == pytest.approx(-25000.0, abs=1e-3)
    assert result.member_forces[2] == pytest.approx(-25000.0, abs=1e-3)
    assert result.member_forces[3] == pytest.approx(-25000.0, abs=1e-3)

    assert result.reactions[1]["uz"] == pytest.approx(20000.0, abs=1e-2)
    assert result.reactions[2]["uz"] == pytest.approx(20000.0, abs=1e-2)
    assert result.reactions[3]["uz"] == pytest.approx(20000.0, abs=1e-2)

    assert result.u_full[20] == pytest.approx(-0.000390625, abs=1e-9)

    for node_id in (1, 2, 3, 4):
        assert result.auto_restrained_dofs[node_id] == [
            "rx", "ry", "rz"
        ]


# ============================================================
# MIXED ELEMENT DOF PARTITIONING
# ============================================================

def test_mixed_frame_truss_rotational_restraints():
    """Frame-connected nodes retain all six DOFs."""

    model = Model(
        name="Mixed element restraint test",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 1.0, 0.0, 0.0),
            Node(3, 1.0, 1.0, 0.0),
        ],
        members=[
            _member(1, 1, 2),  # Frame
            _member(2, 2, 3),  # Truss
        ],
    )

    result = solve_structure(
        model,
        E=E,
        A=A,
        member_types={1: "frame3d"},
        Iy=I,
        Iz=I,
        J=J,
        fixed_dofs={
            1: ["ux", "uy", "uz", "rx", "ry", "rz"],
            3: ["ux", "uy", "uz"],
        },
    )

    # Node 1 and node 2 touch a frame member.
    assert 1 not in result.auto_restrained_dofs
    assert 2 not in result.auto_restrained_dofs

    # Node 3 touches only a truss member.
    assert result.auto_restrained_dofs[3] == [
        "rx", "ry", "rz"
    ]

    # Node 2 rotational DOFs must remain free.
    assert 9 not in result.fixed_dof_ids
    assert 10 not in result.fixed_dof_ids
    assert 11 not in result.fixed_dof_ids


def test_frame_member_load_on_truss_is_rejected():
    """A frame distributed load must not be silently applied to a truss."""

    model = Model(
        name="Truss load validation",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 1.0, 0.0, 0.0),
        ],
        members=[
            _member(1, 1, 2),
        ],
    )

    with pytest.raises(AnalysisError, match="not supported for truss3d"):
        solve_structure(
            model,
            E=E,
            A=0.002,
            member_loads={
                1: {"q_z": -1000.0}
            },
        )


# ============================================================
# B1: SIMPLY SUPPORTED BEAM
# ============================================================

@pytest.mark.parametrize(
    "number_of_elements",
    [1, 2, 4, 8, 16],
)
def test_structure_solver_b1(number_of_elements):

    model = _beam_model(number_of_elements, L_B1)

    member_types = {
        member.member_id: "frame3d"
        for member in model.members
    }

    member_loads = {
        member.member_id: {"q_z": -W_B1}
        for member in model.members
    }

    # Left support: ux, uy, uz, rx.
    # Right support: uy, uz.
    fixed_dofs = {
        1: ["ux", "uy", "uz", "rx"],
        number_of_elements + 1: ["uy", "uz"],
    }

    result = solve_structure(
        model,
        E=E,
        A=A,
        G=G,
        Iy=I,
        Iz=I,
        J=J,
        member_types=member_types,
        fixed_dofs=fixed_dofs,
        member_loads=member_loads,
    )

    left_reaction = result.reactions[1]["uz"]
    right_reaction = result.reactions[number_of_elements + 1]["uz"]

    assert left_reaction == pytest.approx(30000.0, rel=1e-6)
    assert right_reaction == pytest.approx(30000.0, rel=1e-6)

    # Find the member containing midspan.
    x_mid = L_B1 / 2.0
    dx = L_B1 / number_of_elements

    element_index = min(
        int(x_mid / dx),
        number_of_elements - 1,
    )

    start_node = element_index + 1
    end_node = element_index + 2

    u_start = result.u_full[
        6 * element_index:6 * element_index + 6
    ]

    u_end = result.u_full[
        6 * (element_index + 1):6 * (element_index + 1) + 6
    ]

    element = Frame3D(
        start_node,
        end_node,
        E,
        G,
        A,
        I,
        I,
        J,
        (element_index * dx, 0.0, 0.0),
        ((element_index + 1) * dx, 0.0, 0.0),
    )

    station = element.station_actions(
        x_mid - element_index * dx,
        u_start,
        u_end,
        q_z=-W_B1,
    )

    assert abs(station["moment_y"]) == pytest.approx(
        45000.0, rel=1e-6
    )

    assert station["shear_z"] == pytest.approx(
        0.0, abs=1e-6
    )

    expected_deflection = -5.0 * W_B1 * L_B1**4 / (
        384.0 * E * I
    )

    displacement = element.displacement_at(
        x_mid - element_index * dx,
        u_start,
        u_end,
        q_z=-W_B1,
    )

    assert displacement[2] == pytest.approx(
        expected_deflection, rel=1e-6, abs=1e-9
    )

    assert result.reactions[1]["uz"] + (
        result.reactions[number_of_elements + 1]["uz"]
    ) == pytest.approx(W_B1 * L_B1, abs=1e-6)

    # All nodes are connected exclusively to frame members.
    assert result.auto_restrained_dofs == {}


# ============================================================
# B2a: CANTILEVER WITH TIP LOAD
# ============================================================

def test_structure_solver_b2a():

    model = _beam_model(1, 4.0)

    result = solve_structure(
        model,
        E=E,
        A=A,
        G=G,
        Iy=I,
        Iz=I,
        J=J,
        member_types={1: "frame3d"},
        fixed_dofs={
            1: ["ux", "uy", "uz", "rx", "ry", "rz"]
        },
        applied_load={
            2: {"uz": -20000.0}
        },
    )

    assert result.reactions[1]["uz"] == pytest.approx(
        20000.0, rel=1e-6
    )

    assert abs(result.reactions[1]["ry"]) == pytest.approx(
        80000.0, rel=1e-6
    )

    assert result.u_full[8] == pytest.approx(
        -0.0266666666667, rel=1e-6
    )

    assert abs(result.u_full[10]) == pytest.approx(
        0.010, rel=1e-6
    )


# ============================================================
# B2b: CANTILEVER WITH UNIFORM DISTRIBUTED LOAD
# ============================================================

def test_structure_solver_b2b():

    model = _beam_model(1, 4.0)

    result = solve_structure(
        model,
        E=E,
        A=A,
        G=G,
        Iy=I,
        Iz=I,
        J=J,
        member_types={1: "frame3d"},
        fixed_dofs={
            1: ["ux", "uy", "uz", "rx", "ry", "rz"]
        },
        member_loads={
            1: {"q_z": -10000.0}
        },
    )

    assert result.reactions[1]["uz"] == pytest.approx(
        40000.0, rel=1e-6
    )

    assert abs(result.reactions[1]["ry"]) == pytest.approx(
        80000.0, rel=1e-6
    )

    assert result.u_full[8] == pytest.approx(
        -0.020, rel=1e-6
    )

    assert abs(result.u_full[10]) == pytest.approx(
        0.0066666666667, rel=1e-6
    )


# ============================================================
# B3: PORTAL FRAME
# ============================================================

def test_structure_solver_b3():

    model = _b3_model()

    result = solve_structure(
        model,
        E=E,
        A=A,
        G=G,
        Iy=I,
        Iz=I,
        J=J,
        member_types={
            1: "frame3d",
            2: "frame3d",
            3: "frame3d",
        },
        fixed_dofs={
            1: ["ux", "uy", "uz", "rx", "ry", "rz"],
            4: ["ux", "uy", "uz", "rx", "ry", "rz"],
        },
        applied_load={
            2: {"ux": 20000.0}
        },
    )

    # Independent finite-axial 2D reference.
    reference = {
        "ux_B": 0.00533746976853,
        "uz_B": 0.00000213302996907,
        "ry_B": 0.00100141222590,

        "ux_C": 0.00533147213010,
        "uz_C": -0.00000213302996907,
        "ry_C": 0.000999725390088,

        "Fx_A": -10003.935950220,
        "Fz_A": -5332.574922678,
        "My_A": -24013.520804023,

        "Fx_D": -9996.064049780,
        "Fz_D": 5332.574922678,
        "My_D": -23991.029659911,
    }

    u = result.u_full
    R = result.reactions

    # Joint B.
    assert u[6] == pytest.approx(reference["ux_B"], rel=1e-9)
    assert u[8] == pytest.approx(reference["uz_B"], rel=1e-9)
    assert u[10] == pytest.approx(reference["ry_B"], rel=1e-9)

    # Joint C.
    assert u[12] == pytest.approx(reference["ux_C"], rel=1e-9)
    assert u[14] == pytest.approx(reference["uz_C"], rel=1e-9)
    assert u[16] == pytest.approx(reference["ry_C"], rel=1e-9)

    # Support A.
    assert R[1]["ux"] == pytest.approx(reference["Fx_A"], rel=1e-9)
    assert R[1]["uz"] == pytest.approx(reference["Fz_A"], rel=1e-9)
    assert R[1]["ry"] == pytest.approx(reference["My_A"], rel=1e-9)

    # Support D.
    assert R[4]["ux"] == pytest.approx(reference["Fx_D"], rel=1e-9)
    assert R[4]["uz"] == pytest.approx(reference["Fz_D"], rel=1e-9)
    assert R[4]["ry"] == pytest.approx(reference["My_D"], rel=1e-9)

    # All frame-only nodes retain their rotational DOFs.
    assert result.auto_restrained_dofs == {}


# ============================================================
# RESULT STRUCTURE
# ============================================================

def test_structure_solver_returns_member_end_actions_for_frames():

    model = _beam_model(1, 4.0)

    result = solve_structure(
        model,
        E=E,
        A=A,
        G=G,
        Iy=I,
        Iz=I,
        J=J,
        member_types={1: "frame3d"},
        fixed_dofs={
            1: ["ux", "uy", "uz", "rx", "ry", "rz"]
        },
        applied_load={
            2: {"uz": -20000.0}
        },
    )

    assert 1 in result.member_end_actions
    assert len(result.member_end_actions[1]["i"]) == 6
    assert len(result.member_end_actions[1]["j"]) == 6

    assert result.member_types[1] == "frame3d"
    assert result.n_nodes == 2
