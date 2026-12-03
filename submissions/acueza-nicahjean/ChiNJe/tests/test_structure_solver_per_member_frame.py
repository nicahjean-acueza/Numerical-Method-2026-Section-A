import pytest

import core.structure_solver as solver_module

from core.errors import AnalysisError
from core.model import Model, Node, Member, Section, Material
from core.property_assignment import resolve_member_properties
from core.structure_solver import solve_structure


def _two_frame_model():
    return Model(
        name="Two frame members with different sections",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 2.0, 0.0, 0.0),
            Node(3, 4.0, 0.0, 0.0),
        ],
        members=[
            Member(1, 1, 2, "FRAME", "S1", "M1"),
            Member(2, 2, 3, "FRAME", "S2", "M2"),
        ],
        sections=[
            Section(
                section_id="S1",
                area=0.010,
                moment_of_inertia_y=8.0e-5,
                moment_of_inertia_z=5.0e-5,
                torsional_constant=1.0e-4,
            ),
            Section(
                section_id="S2",
                area=0.020,
                moment_of_inertia_y=1.6e-4,
                moment_of_inertia_z=9.0e-5,
                torsional_constant=2.0e-4,
            ),
        ],
        materials=[
            Material(
                material_id="M1",
                elastic_modulus=200e9,
                poissons_ratio=0.30,
                density=7850.0,
            ),
            Material(
                material_id="M2",
                elastic_modulus=190e9,
                poissons_ratio=0.28,
                density=7700.0,
            ),
        ],
    )


def _all_dofs_fixed():
    """Fully restrain all nodes so this test focuses on assembly."""
    return {
        1: ["ux", "uy", "uz", "rx", "ry", "rz"],
        2: ["ux", "uy", "uz", "rx", "ry", "rz"],
        3: ["ux", "uy", "uz", "rx", "ry", "rz"],
    }


def test_two_frame_members_receive_different_resolved_properties(monkeypatch):
    model = _two_frame_model()

    resolved = resolve_member_properties(
        model,
        member_types={
            1: "frame3d",
            2: "frame3d",
        },
    )

    captured = {}
    actual_frame3d = solver_module.Frame3D

    def capture_frame_properties(*args, **kwargs):
        member_id = int(args[0])

        captured[member_id] = {
            "E": float(args[2]),
            "G": float(args[3]),
            "A": float(args[4]),
            "Iy": float(args[5]),
            "Iz": float(args[6]),
            "J": float(args[7]),
        }

        return actual_frame3d(*args, **kwargs)

    monkeypatch.setattr(
        solver_module,
        "Frame3D",
        capture_frame_properties,
    )

    result = solve_structure(
        model,
        E=200e9,
        A=0.010,
        member_types=resolved.member_types,
        per_member_E=resolved.per_member_E,
        per_member_A=resolved.per_member_A,
        fixed_dofs=_all_dofs_fixed(),
        per_member_frame_properties=(
            resolved.frame_properties_by_member
        ),
    )

    assert set(captured) == {1, 2}

    assert captured[1]["E"] == pytest.approx(200e9)
    assert captured[2]["E"] == pytest.approx(190e9)

    assert captured[1]["A"] == pytest.approx(0.010)
    assert captured[2]["A"] == pytest.approx(0.020)

    assert captured[1]["Iy"] == pytest.approx(8.0e-5)
    assert captured[2]["Iy"] == pytest.approx(1.6e-4)

    assert captured[1]["Iz"] == pytest.approx(5.0e-5)
    assert captured[2]["Iz"] == pytest.approx(9.0e-5)

    assert captured[1]["J"] == pytest.approx(1.0e-4)
    assert captured[2]["J"] == pytest.approx(2.0e-4)

    assert captured[1]["G"] == pytest.approx(
        200e9 / (2.0 * (1.0 + 0.30))
    )

    assert captured[2]["G"] == pytest.approx(
        190e9 / (2.0 * (1.0 + 0.28))
    )

    assert result.member_types == {
        1: "frame3d",
        2: "frame3d",
    }


def test_per_member_frame_properties_reject_missing_member():
    model = _two_frame_model()

    member_types = {
        1: "frame3d",
        2: "frame3d",
    }

    incomplete_properties = {
        1: {
            "G": 77e9,
            "Iy": 8e-5,
            "Iz": 5e-5,
            "J": 1e-4,
        }
    }

    with pytest.raises(
        AnalysisError,
        match="IDs must match",
    ):
        solve_structure(
            model,
            E=200e9,
            A=0.010,
            member_types=member_types,
            per_member_E=[200e9, 190e9],
            per_member_A=[0.010, 0.020],
            fixed_dofs=_all_dofs_fixed(),
            per_member_frame_properties=incomplete_properties,
        )


def test_per_member_frame_properties_reject_missing_iz():
    model = _two_frame_model()

    incomplete_properties = {
        1: {
            "G": 77e9,
            "Iy": 8e-5,
            "J": 1e-4,
        },
        2: {
            "G": 74e9,
            "Iy": 1.6e-4,
            "Iz": 9e-5,
            "J": 2e-4,
        },
    }

    with pytest.raises(
        AnalysisError,
        match="property Iz",
    ):
        solve_structure(
            model,
            E=200e9,
            A=0.010,
            member_types={1: "frame3d", 2: "frame3d"},
            per_member_E=[200e9, 190e9],
            per_member_A=[0.010, 0.020],
            fixed_dofs=_all_dofs_fixed(),
            per_member_frame_properties=incomplete_properties,
        )


def test_string_member_ids_are_supported_for_frame_properties():
    model = _two_frame_model()

    properties = {
        "1": {
            "G": 77e9,
            "Iy": 8e-5,
            "Iz": 5e-5,
            "J": 1e-4,
        },
        "2": {
            "G": 74e9,
            "Iy": 1.6e-4,
            "Iz": 9e-5,
            "J": 2e-4,
        },
    }

    result = solve_structure(
        model,
        E=200e9,
        A=0.010,
        member_types={1: "frame3d", 2: "frame3d"},
        per_member_E=[200e9, 190e9],
        per_member_A=[0.010, 0.020],
        fixed_dofs=_all_dofs_fixed(),
        per_member_frame_properties=properties,
    )

    assert result.member_types == {
        1: "frame3d",
        2: "frame3d",
    }