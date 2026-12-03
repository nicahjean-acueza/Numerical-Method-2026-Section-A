"""Solver-level tests: assembly, free-DOF partitioning, reactions, B4 tripod."""

import math

import numpy as np
import pytest

from core.errors import AnalysisError
from core.elements import Truss3D
from core.model import Model, Node, Member
from core.solver import (
    SolverResult,
    assemble_global_stiffness,
    solve_truss,
)


def _b4_model():
    """Build the B4 3D tripod model (node ids: A=1, B=2, C=3, D=4)."""
    nodes = [
        Node(1, 3.0, 0.0, 0.0),      # A base
        Node(2, -1.5, 2.598076, 0.0), # B base
        Node(3, -1.5, -2.598076, 0.0), # C base
        Node(4, 0.0, 0.0, 4.0),       # D apex
    ]
    members = [
        Member(1, 4, 1, "TRUSS", "UNASSIGNED", "UNASSIGNED"),  # D-A
        Member(2, 4, 2, "TRUSS", "UNASSIGNED", "UNASSIGNED"),  # D-B
        Member(3, 4, 3, "TRUSS", "UNASSIGNED", "UNASSIGNED"),  # D-C
    ]
    return Model(name="B4-tripod", nodes=nodes, members=members)


def _b4_solution():
    E = 200e9
    A = 0.002
    fixed_dofs = {
        1: ["ux", "uy", "uz"],
        2: ["ux", "uy", "uz"],
        3: ["ux", "uy", "uz"],
    }
    applied_load = {4: {"uz": -60000.0}}  # 60 kN downward at apex
    return E, A, fixed_dofs, applied_load


def test_b4_solver_returns_result_structure():
    model = _b4_model()
    E, A, fixed_dofs, applied_load = _b4_solution()
    res = solve_truss(model, E, A, fixed_dofs=fixed_dofs,
                      applied_load=applied_load)
    assert isinstance(res, SolverResult)
    assert res.solver_used == "own_lu"
    assert res.warning == ""
    assert res.n_nodes == 4


def test_b4_member_lengths_and_direction_cosines():
    model = _b4_model()
    coords = {n.node_id: (n.x, n.y, n.z) for n in model.nodes}
    E = 200e9
    A = 0.002
    for m in model.members:
        el = Truss3D(m.start_node, m.end_node, E, A,
                     coords[m.start_node], coords[m.end_node])
        assert el.length == pytest.approx(5.0, abs=1e-6)


def test_b4_axial_forces_compression():
    model = _b4_model()
    E, A, fixed_dofs, applied_load = _b4_solution()
    res = solve_truss(model, E, A, fixed_dofs=fixed_dofs,
                      applied_load=applied_load)
    for m in model.members:
        # Each member in ~25 kN compression.
        assert res.member_forces[m.member_id] == pytest.approx(-25000.0,
                                                               abs=1e-3)


def test_b4_reactions():
    model = _b4_model()
    E, A, fixed_dofs, applied_load = _b4_solution()
    res = solve_truss(model, E, A, fixed_dofs=fixed_dofs,
                      applied_load=applied_load)

    exp = {
        1: {"ux": -15000.0, "uy": 0.0, "uz": 20000.0},      # A
        2: {"ux": 7500.0, "uy": -12990.381056, "uz": 20000.0},  # B
        3: {"ux": 7500.0, "uy": 12990.381056, "uz": 20000.0},  # C
    }
    for nid, edict in exp.items():
        for dname, eval_ in edict.items():
            got = res.reactions[nid][dname]
            assert got == pytest.approx(eval_, abs=1e-2), (
                f"Node {nid} {dname}: got {got}, expected {eval_}"
            )

    # Global equilibrium: sum of reactions + applied load = 0
    sx = sum(res.reactions[n]["ux"] for n in (1, 2, 3))
    sy = sum(res.reactions[n]["uy"] for n in (1, 2, 3))
    sz = sum(res.reactions[n]["uz"] for n in (1, 2, 3)) + (-60000.0)
    assert sx == pytest.approx(0.0, abs=1e-6)
    assert sy == pytest.approx(0.0, abs=1e-6)
    assert sz == pytest.approx(0.0, abs=1e-6)


def test_b4_apex_displacement():
    model = _b4_model()
    E, A, fixed_dofs, applied_load = _b4_solution()
    res = solve_truss(model, E, A, fixed_dofs=fixed_dofs,
                      applied_load=applied_load)

    # Node D = id 4, DOF uz is global index (4-1)*6 + 2 = 20.
    apex_uz = res.u_full[20]
    assert apex_uz == pytest.approx(-0.000390625, abs=1e-9)  # -0.390625 mm
    assert res.u_full[18] == pytest.approx(0.0, abs=1e-9)   # apex ux
    assert res.u_full[19] == pytest.approx(0.0, abs=1e-9)   # apex uy


def test_b4_auto_restrained_rotations():
    model = _b4_model()
    E, A, fixed_dofs, applied_load = _b4_solution()
    res = solve_truss(model, E, A, fixed_dofs=fixed_dofs,
                      applied_load=applied_load)
    # All four nodes are truss-only: rotations auto-restrained.
    for nid in (1, 2, 3, 4):
        assert res.auto_restrained_dofs[nid] == ["rx", "ry", "rz"]


def test_b4_per_member_override_matches_uniform():
    """per_member arrays equal to uniform E/A must give identical results."""
    model = _b4_model()
    E, A, fixed_dofs, applied_load = _b4_solution()
    res_u = solve_truss(model, E, A, fixed_dofs=fixed_dofs,
                        applied_load=applied_load)

    n_mem = len(model.members)
    per_E = [E] * n_mem
    per_A = [A] * n_mem
    res_p = solve_truss(model, E, A,
                        per_member_E=per_E,
                        per_member_A=per_A,
                        fixed_dofs=fixed_dofs,
                        applied_load=applied_load)

    assert np.allclose(res_u.u_full, res_p.u_full, atol=1e-9)
    assert res_u.member_forces == res_p.member_forces
    assert res_u.reactions == res_p.reactions


def test_b4_per_member_length_mismatch_raises():
    model = _b4_model()
    E, A, fixed_dofs, applied_load = _b4_solution()
    with pytest.raises(AnalysisError, match="same length"):
        solve_truss(model, E, A,
                    per_member_E=[E] * (len(model.members) + 1),
                    per_member_A=[A] * len(model.members),
                    fixed_dofs=fixed_dofs,
                    applied_load=applied_load)


def test_b4_nonpositive_E_or_A_raises():
    model = _b4_model()
    E = 200e9
    A = 0.002
    fixed_dofs, applied_load = _b4_solution()[2], _b4_solution()[3]
    with pytest.raises(AnalysisError, match="finite and positive"):
        solve_truss(model, 0.0, A, fixed_dofs=fixed_dofs,
                    applied_load=applied_load)
    with pytest.raises(AnalysisError, match="finite and positive"):
        solve_truss(model, E=200e9, A=-0.002, fixed_dofs=fixed_dofs,
                    applied_load=applied_load)


def test_assemble_global_stiffness_shape():
    model = _b4_model()
    E = 200e9
    A = 0.002
    K = assemble_global_stiffness(model, E, A)
    assert K.shape == (24, 24)  # 4 nodes x 6 DOF
    assert np.allclose(K, K.T, atol=1e-8)


def test_solver_propagates_lu_warnings(monkeypatch):
    """Warnings from lu_solve must reach SolverResult.warning."""
    model = _b4_model()
    E, A, fixed_dofs, applied_load = _b4_solution()

    message = "TEST ONLY: tiny LU pivot warning"

    def fake_lu_solve(K_ff, F_ff):
        return np.zeros_like(F_ff), "own_lu", {
            "warnings": [message]
        }

    monkeypatch.setattr("core.solver.lu_solve", fake_lu_solve)

    result = solve_truss(
        model,
        E,
        A,
        fixed_dofs=fixed_dofs,
        applied_load=applied_load,
    )

    assert result.warning == message

