"""Unit tests for the 3D truss element (truss3d)."""

import numpy as np
import pytest

from core.errors import AnalysisError
from core.elements import Truss3D


def test_truss3d_axial_force_vertical_member():
    # Vertical member along Z between (0,0,0) and (0,0,1), EA = 1e6.
    el = Truss3D(1, 2, E=2e11, A=0.01,
                 start_coords=(0, 0, 0), end_coords=(0, 0, 1))
    assert el.length == 1.0
    u_s = np.array([0.0, 0.0, 0.0])
    u_e = np.array([0.0, 0.0, 0.001])
    f = el.axial_force(u_s, u_e)
    expected = (2e11 * 0.01 / 1.0) * 0.001
    assert f == pytest.approx(expected, rel=1e-12)
    assert f > 0  # tension


def test_truss3d_axial_force_compression():
    el = Truss3D(1, 2, E=2e11, A=0.01,
                 start_coords=(0, 0, 0), end_coords=(0, 0, 1))
    u_s = np.array([0.0, 0.0, 0.0])
    u_e = np.array([0.0, 0.0, -0.001])
    f = el.axial_force(u_s, u_e)
    assert f == pytest.approx(-2000000.0, rel=1e-12)


def test_truss3d_horizontal_member():
    el = Truss3D(1, 2, E=2e11, A=0.01,
                 start_coords=(0, 0, 0), end_coords=(1, 0, 0))
    assert el.length == 1.0
    u_s = np.array([0.0, 0.0, 0.0])
    u_e = np.array([0.5, 0.0, 0.0])
    f = el.axial_force(u_s, u_e)
    assert f == pytest.approx(2e11 * 0.01 * 0.5, rel=1e-12)


def test_truss3d_inclined_member():
    el = Truss3D(1, 2, E=2e11, A=0.01,
                 start_coords=(0, 0, 0), end_coords=(3, 4, 0))
    assert el.length == 5.0
    # End displaced 1 metre ALONG the member axis (tension).
    u_s = np.array([0.0, 0.0, 0.0])
    u_e = np.array([3.0 / 5.0, 4.0 / 5.0, 0.0])
    f = el.axial_force(u_s, u_e)
    expected = (2e11 * 0.01 / 5.0) * 1.0
    assert f == pytest.approx(expected, rel=1e-12)


def test_truss3d_zero_length_raises():
    with pytest.raises(AnalysisError, match="Zero-length"):
        Truss3D(1, 2, E=2e11, A=0.01,
                start_coords=(0, 0, 0), end_coords=(0, 0, 0))


def test_truss3d_global_stiffness_shape_and_symmetry():
    el = Truss3D(1, 2, E=2e11, A=0.01,
                 start_coords=(0, 0, 0), end_coords=(3, 4, 0))
    K = el.global_stiffness()

    assert K.shape == (6, 6)
    assert np.allclose(K, K.T, atol=1e-9)

    # The 6 DOFs are translations:
    # [ux1, uy1, uz1, ux2, uy2, uz2].
    # Equal translation of both nodes in any global direction
    # must produce zero element force.
    for axis in range(3):
        u = np.zeros(6)
        u[axis] = 1.0
        u[axis + 3] = 1.0
        assert np.allclose(K @ u, np.zeros(6), atol=1e-8)


def test_truss3d_pure_axial_displacement_has_zero_energy():
    el = Truss3D(1, 2, E=2e11, A=0.01,
                 start_coords=(0, 0, 0), end_coords=(3, 4, 0))
    K = el.global_stiffness()
    # Both nodes displaced together along the member axis: no axial strain.
    s = 3.0 / 5.0
    e = np.zeros(6)
    e[0:3] = s * np.array([3, 4, 0]) / 5.0
    e[3:6] = s * np.array([3, 4, 0]) / 5.0
    val = e @ K @ e
    assert val == pytest.approx(0.0, abs=1e-8)
