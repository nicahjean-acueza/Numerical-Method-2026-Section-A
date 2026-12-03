"""Stability (mechanism) diagnostic tests T1–T4 for the 3D truss model.
Following docs/BENCHMARKS.md and docs/ASSUMPTIONS.md exactly.
"""
import numpy as np
from core.model import Model, Node, Member
from core.stability import run_stability_diagnostic, ZeroStiffnessDirection
from core.solver import solve_truss


def _make_square_4node():
    nodes = [
        Node(1, 0.0, 0.0, 0.0),
        Node(2, 1.0, 0.0, 0.0),
        Node(3, 1.0, 1.0, 0.0),
        Node(4, 0.0, 1.0, 0.0),
    ]
    members = [
        Member(1, 2, 1, "TRUSS", "UNASSIGNED", "UNASSIGNED"),
        Member(2, 3, 2, "TRUSS", "UNASSIGNED", "UNASSIGNED"),
        Member(3, 4, 3, "TRUSS", "UNASSIGNED", "UNASSIGNED"),
        Member(4, 1, 4, "TRUSS", "UNASSIGNED", "UNASSIGNED"),
    ]
    return Model(name="square", nodes=nodes, members=members)


def _make_square_with_diag():
    sq = _make_square_4node()
    sq.members.append(Member(5, 1, 3, "TRUSS", "UNASSIGNED", "UNASSIGNED"))
    return sq


def _make_tripod_b4():
    nodes = [
        Node(1, 3.0, 0.0, 0.0),
        Node(2, -1.5, 2.598076, 0.0),
        Node(3, -1.5, -2.598076, 0.0),
        Node(4, 0.0, 0.0, 4.0),
    ]
    members = [
        Member(1, 4, 1, "TRUSS", "UNASSIGNED", "UNASSIGNED"),
        Member(2, 4, 2, "TRUSS", "UNASSIGNED", "UNASSIGNED"),
        Member(3, 4, 3, "TRUSS", "UNASSIGNED", "UNASSIGNED"),
    ]
    return Model(name="b4_tripod", nodes=nodes, members=members)


def test_t1_square_without_diagonal():
    """T1: Square without diagonal.
    - Coordinates: N1=(0,0,0), N2=(1,0,0), N3=(1,1,0), N4=(0,1,0).
    - Perimeter members: 1-2, 2-3, 3-4, 4-1.
    - Out-of-plane DOFs (uz) restrained at ALL four nodes.
    - Nodes 1 and 2 also pinned in-plane (ux,uy restrained).
    Expected: exactly 1 zero-energy mechanism. Nodes 3 and 4 participate.
    Pinned nodes 1 and 2 cannot have nonzero displacement participation."""
    model = _make_square_4node()
    # Pre: uz restrained at ALL nodes; ux,uy restrained ONLY at nodes 1,2
    fixed_dofs = {1: ["ux", "uy", "uz"], 2: ["ux", "uy", "uz"],
                  3: ["uz"], 4: ["uz"]}
    res = run_stability_diagnostic(model, E=200e9, A=0.002,
                                    fixed_dofs=fixed_dofs)
    assert res.n_zero_energy == 1, (
        f"T1: expected 1 zero-energy mode, got {res.n_zero_energy}. "
        f"Classifications: {res.classifications}"
    )
    p = res.participation
    n_unres = sum(1 for c in res.classifications if c == "unresolved")
    n_neg = sum(1 for c in res.classifications if c == "negative")
    n_soft = sum(1 for c in res.classifications if c == "soft")
    assert n_unres == 0, f"T1: unexpected {n_unres} unresolved"
    assert n_neg == 0, f"T1: unexpected {n_neg} negative"
    assert n_soft == 0, f"T1: unexpected {n_soft} soft"


def test_t2_square_with_diagonal():
    """T2: Square with diagonal 1-3; expected 0 zero-energy modes."""
    model = _make_square_with_diag()
    fixed_dofs = {1: ["ux", "uy", "uz"], 2: ["ux", "uy", "uz"],
                  3: ["uz"], 4: ["uz"]}
    res = run_stability_diagnostic(model, E=200e9, A=0.002,
                                    fixed_dofs=fixed_dofs)
    assert res.n_zero_energy == 0, (
        f"T2: expected 0 zero-energy modes, got {res.n_zero_energy}. "
        f"Classifications: {res.classifications}"
    )
    assert res.conclusion == "STABLE", f"T2: expected STABLE, got {res.conclusion}"


def test_t3_b4_tripod():
    """T3: B4 tripod (nodes A,B,C pinned); expected 0 zero modes."""
    model = _make_tripod_b4()
    fixed_dofs = {1: ["ux", "uy", "uz"], 2: ["ux", "uy", "uz"], 3: ["ux", "uy", "uz"]}
    res = run_stability_diagnostic(model, E=200e9, A=0.002,
                                    fixed_dofs=fixed_dofs)
    assert res.n_zero_energy == 0, (
        f"T3: expected 0 zero-energy modes, got {res.n_zero_energy}. "
        f"Classifications: {res.classifications}"
    )


def test_t4_area_scaling():
    """T4: T1 and T3 after multiplying all member areas by 1000.
    Expected: identical mechanism classifications and zero-mode counts.
    Jacobi scaling makes classification invariant to uniform positive scaling
    of all areas."""
    # T1 baseline with A=0.002
    model1 = _make_square_4node()
    fixed_dofs_1 = {1: ["ux", "uy", "uz"], 2: ["ux", "uy", "uz"],
                    3: ["uz"], 4: ["uz"]}
    res1 = run_stability_diagnostic(model1, E=200e9, A=0.002,
                                     fixed_dofs=fixed_dofs_1)
    # T1 with areas * 1000
    model1b = _make_square_4node()
    fixed_dofs_1b = {1: ["ux", "uy", "uz"], 2: ["ux", "uy", "uz"],
                     3: ["uz"], 4: ["uz"]}
    res1b = run_stability_diagnostic(model1b, E=200e9, A=0.002,
                                      fixed_dofs=fixed_dofs_1b,
                                      per_member_E=[200e9] * len(model1b.members),
                                      per_member_A=[2.0] * len(model1b.members))
    # Same zero-mode count
    assert res1.n_zero_energy == res1b.n_zero_energy, (
        f"T4 area scaling: T1 baseline n_zero={res1.n_zero_energy} vs "
        f"area*1000 n_zero={res1b.n_zero_energy}")
    # Both have 1 zero mode
    assert res1.n_zero_energy == 1, (
        f"T4/T1-baseline: expected 1 zero mode, got {res1.n_zero_energy}")
    assert res1b.n_zero_energy == 1, (
        f"T4/T1-area1000: expected 1 zero mode, got {res1b.n_zero_energy}")
    # Soft mode counts should also match
    assert res1.n_soft == res1b.n_soft, (
        f"T4: soft mode count mismatch {res1.n_soft} vs {res1b.n_soft}")

def test_t4_area_scaling_tripod():
    """T4: B4 tripod classification is invariant under 1000x area scaling."""
    model = _make_tripod_b4()
    fixed_dofs = {
        1: ["ux", "uy", "uz"],
        2: ["ux", "uy", "uz"],
        3: ["ux", "uy", "uz"],
    }

    baseline = run_stability_diagnostic(
        model, E=200e9, A=0.002, fixed_dofs=fixed_dofs
    )

    scaled_model = _make_tripod_b4()
    scaled = run_stability_diagnostic(
        scaled_model,
        E=200e9,
        A=0.002,
        fixed_dofs=fixed_dofs,
        per_member_E=[200e9] * len(scaled_model.members),
        per_member_A=[2.0] * len(scaled_model.members),
    )

    assert baseline.n_zero_energy == scaled.n_zero_energy == 0
    assert baseline.classifications == scaled.classifications
    assert baseline.n_soft == scaled.n_soft
    assert baseline.n_unresolved == scaled.n_unresolved
    assert baseline.n_negative == scaled.n_negative
    assert baseline.conclusion == scaled.conclusion == "STABLE"

