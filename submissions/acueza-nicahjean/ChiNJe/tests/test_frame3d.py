
"""Independent mathematical tests for the Frame3D element."""

import numpy as np
import pytest

from core.frame3d import Frame3D


E = 200e9
G = E / (2.0 * (1.0 + 0.3))
A = 0.05
I = 8.0e-5
J = 1.0e-4


@pytest.fixture
def beam_x():
    """Six-metre horizontal member with global Z vertical."""

    return Frame3D(
        1, 2, E, G, A, I, I, J,
        (0, 0, 0),
        (6, 0, 0),
    )


def test_stiffness_matrix_shape_symmetry_and_finite(beam_x):
    K = beam_x.local_stiffness()

    assert K.shape == (12, 12)
    assert np.all(np.isfinite(K))
    assert np.allclose(K, K.T, atol=1e-10)


def test_local_axes_are_right_handed(beam_x):
    R = beam_x.R

    assert np.allclose(R.T @ R, np.eye(3), atol=1e-12)
    assert np.linalg.det(R) == pytest.approx(1.0, abs=1e-12)

    # Horizontal member along global X:
    # local y = global Y; local z = global Z.
    assert np.allclose(R[:, 0], [1, 0, 0])
    assert np.allclose(R[:, 1], [0, 1, 0])
    assert np.allclose(R[:, 2], [0, 0, 1])


def test_vertical_member_uses_valid_local_axes():
    element = Frame3D(
        1, 2, E, G, A, I, I, J,
        (0, 0, 0),
        (0, 0, 4),
    )

    R = element.R

    assert np.allclose(R.T @ R, np.eye(3), atol=1e-12)
    assert np.linalg.det(R) == pytest.approx(1.0, abs=1e-12)


def test_transformation_matrix_round_trip(beam_x):
    Q = beam_x.transformation_matrix()

    assert Q.shape == (12, 12)
    assert np.allclose(Q.T @ Q, np.eye(12), atol=1e-12)

    d_global = np.arange(1, 13, dtype=float) / 1000.0
    d_local = Q @ d_global
    recovered = Q.T @ d_local

    assert np.allclose(recovered, d_global, atol=1e-12)


def test_global_stiffness_is_symmetric(beam_x):
    K = beam_x.global_stiffness()

    assert K.shape == (12, 12)
    assert np.allclose(K, K.T, atol=1e-8)


def test_axial_and_torsional_stiffness(beam_x):
    K = beam_x.local_stiffness()
    L = beam_x.length

    assert K[0, 0] == pytest.approx(E * A / L)
    assert K[3, 3] == pytest.approx(G * J / L)
    assert K[0, 6] == pytest.approx(-E * A / L)
    assert K[3, 9] == pytest.approx(-G * J / L)


def test_bending_stiffness_about_local_y(beam_x):
    K = beam_x.local_stiffness()
    L = beam_x.length

    indices = [2, 4, 8, 10]
    actual = K[np.ix_(indices, indices)]

    expected = (E * I / L**3) * np.array(
        [
            [12, -6 * L, -12, -6 * L],
            [-6 * L, 4 * L**2, 6 * L, 2 * L**2],
            [-12, 6 * L, 12, 6 * L],
            [-6 * L, 2 * L**2, 6 * L, 4 * L**2],
        ]
    )

    assert np.allclose(actual, expected)


def test_bending_stiffness_about_local_z(beam_x):
    K = beam_x.local_stiffness()
    L = beam_x.length

    indices = [1, 5, 7, 11]
    actual = K[np.ix_(indices, indices)]

    expected = (E * I / L**3) * np.array(
        [
            [12, 6 * L, -12, 6 * L],
            [6 * L, 4 * L**2, -6 * L, 2 * L**2],
            [-12, -6 * L, 12, -6 * L],
            [6 * L, 2 * L**2, -6 * L, 4 * L**2],
        ]
    )

    assert np.allclose(actual, expected)


def test_six_rigid_body_modes_have_zero_stiffness(beam_x):
    K = beam_x.local_stiffness()
    L = beam_x.length

    # Three rigid translations.
    for axis in range(3):
        d = np.zeros(12)
        d[axis] = 1.0
        d[axis + 6] = 1.0

        assert np.allclose(K @ d, 0.0, atol=1e-6)

    # Three rigid rotations.
    position_j = np.array([L, 0.0, 0.0])

    for axis in range(3):
        omega = np.eye(3)[axis]

        d = np.zeros(12)
        d[3:6] = omega
        d[6:9] = np.cross(omega, position_j)
        d[9:12] = omega

        assert np.allclose(K @ d, 0.0, atol=1e-6)


def test_local_uniform_load_vector_q_y(beam_x):
    p = beam_x.local_equivalent_nodal_loads(q_y=10000.0)

    expected = np.zeros(12)
    expected[[1, 5, 7, 11]] = [
        30000.0,
        30000.0,
        30000.0,
        -30000.0,
    ]

    assert np.allclose(p, expected)


def test_local_uniform_load_vector_q_z(beam_x):
    p = beam_x.local_equivalent_nodal_loads(q_z=-10000.0)

    expected = np.zeros(12)
    expected[[2, 4, 8, 10]] = [
        -30000.0,
        30000.0,
        -30000.0,
        -30000.0,
    ]

    assert np.allclose(p, expected)


def test_global_load_transformation(beam_x):
    p_local = beam_x.local_equivalent_nodal_loads(q_z=-10000.0)
    p_global = beam_x.global_equivalent_nodal_loads(q_z=-10000.0)

    assert np.allclose(p_global, beam_x.Q.T @ p_local)

    # For this horizontal member, local z is global Z.
    assert p_global[2] == pytest.approx(-30000.0)
    assert p_global[8] == pytest.approx(-30000.0)


def test_fixed_fixed_uniform_load_end_actions(beam_x):
    zero = np.zeros(6)

    q = -10000.0
    fi, fj = beam_x.member_end_forces(
        zero, zero, q_z=q
    )

    # f = Kd - p, with d = 0.
    p = beam_x.local_equivalent_nodal_loads(q_z=q)

    assert np.allclose(
        np.concatenate((fi, fj)),
        -p,
    )


def test_fixed_fixed_uniform_load_station_actions(beam_x):
    zero = np.zeros(6)
    q = -10000.0

    left = beam_x.station_actions(
        0.0, zero, zero, q_z=q
    )

    middle = beam_x.station_actions(
        3.0, zero, zero, q_z=q
    )

    right = beam_x.station_actions(
        6.0, zero, zero, q_z=q
    )

    assert left["shear_z"] == pytest.approx(30000.0)
    assert middle["shear_z"] == pytest.approx(0.0, abs=1e-8)
    assert right["shear_z"] == pytest.approx(-30000.0)

    assert left["moment_y"] == pytest.approx(-30000.0)
    assert middle["moment_y"] == pytest.approx(15000.0)
    assert right["moment_y"] == pytest.approx(-30000.0)


def test_b1_particular_midspan_deflection(beam_x):
    zero = np.zeros(6)

    displacement = beam_x.displacement_at(
        3.0,
        zero,
        zero,
        q_z=-10000.0,
    )

    expected = -10000.0 * 6.0**4 / (
        384.0 * E * I
    )

    assert displacement[2] == pytest.approx(
        expected, rel=1e-12
    )


def test_zero_length_member_is_rejected():
    with pytest.raises(ValueError, match="Zero-length"):
        Frame3D(
            1, 2, E, G, A, I, I, J,
            (0, 0, 0),
            (0, 0, 0),
        )


def test_nonpositive_material_or_section_property_is_rejected():
    with pytest.raises(ValueError, match="G"):
        Frame3D(
            1, 2, E, 0.0, A, I, I, J,
            (0, 0, 0),
            (1, 0, 0),
        )
