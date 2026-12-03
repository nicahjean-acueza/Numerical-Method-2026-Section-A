import numpy as np
import pytest

from core.diagrams import member_diagram, extremes
from core.frame3d import Frame3D

E = 200e9
G = E / 2.6
EL = Frame3D(1, 2, E, G, 0.05, 8e-5, 8e-5, 1e-4, (0, 0, 0), (6, 0, 0))

U_I = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
U_J = np.array([1e-4, 2e-3, -3e-3, 1e-4, 4e-4, 5e-4])


def test_station_count_and_x_range():
    d = member_diagram(EL, U_I, U_J, n_stations=7)
    assert len(d["x"]) == 7
    assert d["x"][0] == 0.0
    assert d["x"][-1] == pytest.approx(6.0)
    assert len(d["moment_z"]) == 7


def test_start_station_matches_end_forces():
    q_y = 1000.0
    f_i, _ = EL.member_end_forces(U_I, U_J, q_y=q_y)
    d = member_diagram(EL, U_I, U_J, q_y=q_y)
    assert d["shear_y"][0] == pytest.approx(f_i[1])
    assert d["moment_z"][0] == pytest.approx(f_i[5])
    assert d["axial"][0] == pytest.approx(-f_i[0])


def test_end_station_equilibrium_with_far_end_forces():
    q_y = 1000.0
    _, f_j = EL.member_end_forces(U_I, U_J, q_y=q_y)
    d = member_diagram(EL, U_I, U_J, q_y=q_y)
    assert d["shear_y"][-1] == pytest.approx(-f_j[1], rel=1e-9, abs=1e-6)


def test_udl_shear_is_linear():
    q_y = 2000.0
    d = member_diagram(EL, U_I, U_J, q_y=q_y, n_stations=5)
    steps = np.diff(d["shear_y"])
    assert np.allclose(steps, steps[0])
    assert steps[0] == pytest.approx(q_y * 6.0 / 4.0)


def test_extremes():
    d = member_diagram(EL, U_I, U_J)
    hi, lo = extremes(d, "moment_z")
    assert hi >= lo


def test_bad_station_count():
    with pytest.raises(ValueError):
        member_diagram(EL, U_I, U_J, n_stations=1)


from core.diagrams import diagram_from_end_forces, model_diagrams


def test_end_force_version_matches_element_version():
    q_y, q_z = 1500.0, -2500.0
    f_i, _ = EL.member_end_forces(U_I, U_J, q_y=q_y, q_z=q_z)
    a = member_diagram(EL, U_I, U_J, q_y=q_y, q_z=q_z, n_stations=9)
    b = diagram_from_end_forces(f_i, EL.length, q_y, q_z, 9)
    for key in a:
        assert b[key] == pytest.approx(a[key], rel=1e-9, abs=1e-6)