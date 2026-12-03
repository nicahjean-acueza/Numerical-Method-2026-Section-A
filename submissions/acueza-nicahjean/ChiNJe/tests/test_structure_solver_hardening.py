
"""Robustness and validation tests for the mixed 3D structure solver.

These tests target:
- Arbitrary member orientations.
- Invalid element types and geometry.
- Invalid supports and member loads.
- Invalid frame section properties.
- Mechanism and instability detection.
- Non-finite loads.

No production source files are modified by these tests.
"""

import numpy as np
import pytest

from core.errors import AnalysisError
from core.model import Model, Node, Member
from core.structure_solver import solve_structure


E = 200e9
G = E / (2.0 * (1.0 + 0.3))

A = 0.05
I = 8.0e-5
J = 1.0e-4


def _one_frame_member(start, end):
    """Create a two-node model containing one frame member."""

    return Model(
        name="Frame robustness test",
        nodes=[
            Node(1, *start),
            Node(2, *end),
        ],
        members=[
            Member(101, 1, 2, "FRAME"),
        ],
    )


def _frame_options():
    return {
        "E": E,
        "A": A,
        "G": G,
        "Iy": I,
        "Iz": I,
        "J": J,
    }


# ============================================================
# 1. ARBITRARY GLOBAL MEMBER ORIENTATION
# ============================================================

def test_rotated_cantilever_37_degrees():
    """Rotating the beam around global Z must preserve its response."""

    angle = np.deg2rad(37.0)

    length = 4.0
    load = 20000.0

    start = (0.0, 0.0, 0.0)

    end = (
        length * np.cos(angle),
        length * np.sin(angle),
        0.0,
    )

    model = _one_frame_member(start, end)

    result = solve_structure(
        model,
        **_frame_options(),
        member_types={101: "frame3d"},
        fixed_dofs={
            1: ["ux", "uy", "uz", "rx", "ry", "rz"]
        },
        applied_load={
            2: {"uz": -load}
        },
    )

    # Vertical reaction must balance the applied load.
    assert result.reactions[1]["uz"] == pytest.approx(
        load, rel=1e-9
    )

    # The vertical tip deflection is independent of the horizontal
    # orientation of the member.
    expected_deflection = -load * length**3 / (3.0 * E * I)

    assert result.u_full[8] == pytest.approx(
        expected_deflection, rel=1e-9, abs=1e-12
    )

    # Local y for this orientation is:
    # [-sin(angle), cos(angle), 0].
    #
    # Project the global tip rotation onto that local axis.
    local_y = np.array([
        -np.sin(angle),
        np.cos(angle),
        0.0,
    ])

    tip_rotation = result.u_full[9:12]

    projected_rotation = float(
        np.dot(tip_rotation, local_y)
    )

    expected_rotation = load * length**2 / (2.0 * E * I)

    assert abs(projected_rotation) == pytest.approx(
        expected_rotation, rel=1e-9
    )

    # Project the root reaction moment onto the same local axis.
    root_moment = np.array([
        result.reactions[1]["rx"],
        result.reactions[1]["ry"],
        result.reactions[1]["rz"],
    ])

    projected_root_moment = float(
        np.dot(root_moment, local_y)
    )

    assert abs(projected_root_moment) == pytest.approx(
        load * length, rel=1e-9
    )

    # Global vertical equilibrium:
    # Root reaction (+P) balances the applied tip load (-P).
    net_vertical_force = (
        result.reactions[1]["uz"] - load
    )

    assert net_vertical_force == pytest.approx(
        0.0, abs=1e-6
    )


# ============================================================
# 2. INVALID ELEMENT TYPE
# ============================================================

def test_unsupported_element_type_raises():
    """Only truss3d and frame3d are valid element types."""

    model = _one_frame_member(
        (0.0, 0.0, 0.0),
        (4.0, 0.0, 0.0),
    )

    with pytest.raises(
        AnalysisError,
        match="unsupported element type",
    ):
        solve_structure(
            model,
            E=E,
            A=A,
            member_types={101: "beam3d"},
        )


# ============================================================
# 3. UNKNOWN SUPPORT NODE
# ============================================================

def test_unknown_support_node_raises():
    """Supports must reference existing model nodes."""

    model = _one_frame_member(
        (0.0, 0.0, 0.0),
        (4.0, 0.0, 0.0),
    )

    with pytest.raises(
        AnalysisError,
        match="Support references unknown node",
    ):
        solve_structure(
            model,
            **_frame_options(),
            member_types={101: "frame3d"},
            fixed_dofs={
                99: ["ux", "uy", "uz"]
            },
        )


# ============================================================
# 4. NON-EXISTENT MEMBER LOAD
# ============================================================

def test_unknown_member_load_raises():
    """Member loads must reference existing member IDs."""

    model = _one_frame_member(
        (0.0, 0.0, 0.0),
        (4.0, 0.0, 0.0),
    )

    with pytest.raises(
        AnalysisError,
        match="unknown IDs",
    ):
        solve_structure(
            model,
            **_frame_options(),
            member_types={101: "frame3d"},
            member_loads={
                999: {"q_z": -10000.0}
            },
        )


# ============================================================
# 5. ZERO-LENGTH FRAME MEMBER
# ============================================================

def test_zero_length_frame_member_raises():
    """Coincident member endpoints must not enter the stiffness matrix."""

    model = _one_frame_member(
        (0.0, 0.0, 0.0),
        (0.0, 0.0, 0.0),
    )

    with pytest.raises(
        AnalysisError,
        match="Could not create Frame3D",
    ):
        solve_structure(
            model,
            **_frame_options(),
            member_types={101: "frame3d"},
            fixed_dofs={
                1: ["ux", "uy", "uz", "rx", "ry", "rz"]
            },
        )


# ============================================================
# 6. INVALID FRAME SECTION PROPERTY
# ============================================================

def test_nonpositive_frame_inertia_raises():
    """A zero or negative moment of inertia must be rejected."""

    model = _one_frame_member(
        (0.0, 0.0, 0.0),
        (4.0, 0.0, 0.0),
    )

    with pytest.raises(
        AnalysisError,
        match="Iy must be finite and positive",
    ):
        solve_structure(
            model,
            E=E,
            A=A,
            G=G,
            Iy=0.0,
            Iz=I,
            J=J,
            member_types={101: "frame3d"},
            fixed_dofs={
                1: ["ux", "uy", "uz", "rx", "ry", "rz"]
            },
        )


# ============================================================
# 7. UNRESTRAINED FRAME MECHANISM
# ============================================================

def test_unrestrained_frame_model_reports_instability():
    """A completely unsupported frame must not produce trusted results."""

    model = _one_frame_member(
        (0.0, 0.0, 0.0),
        (4.0, 0.0, 0.0),
    )

    with pytest.raises(AnalysisError):
        solve_structure(
            model,
            **_frame_options(),
            member_types={101: "frame3d"},
        )


# ============================================================
# 8. NON-FINITE NODAL LOAD
# ============================================================

def test_nonfinite_nodal_load_raises():
    """NaN or infinite loads must be rejected."""

    model = _one_frame_member(
        (0.0, 0.0, 0.0),
        (4.0, 0.0, 0.0),
    )

    with pytest.raises(
        AnalysisError,
        match="must be finite",
    ):
        solve_structure(
            model,
            **_frame_options(),
            member_types={101: "frame3d"},
            fixed_dofs={
                1: ["ux", "uy", "uz", "rx", "ry", "rz"]
            },
            applied_load={
                2: {"uz": float("nan")}
            },
        )
