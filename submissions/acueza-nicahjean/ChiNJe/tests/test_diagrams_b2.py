"""B2 cantilever: shear and moment diagram values vs closed form."""
import numpy as np
import pytest

from core.diagrams import member_diagram
from core.frame3d import Frame3D

E = 200e9
G = E / 2.6
A = 0.05
I = 8.0e-5
J = 1.0e-4
L = 4.0
EI = E * I


def _solve(tip_uz=0.0, q_z=0.0):
    el = Frame3D(1, 2, E, G, A, I, I, J, (0, 0, 0), (L, 0, 0))
    K = el.global_stiffness()
    F = np.zeros(12)
    if q_z:
        F = np.array(el.global_equivalent_nodal_loads(q_z=q_z), float)
    F[8] += tip_uz
    u = np.zeros(12)
    u[6:] = np.linalg.solve(K[6:, 6:], F[6:])
    return el, u


# ---- B2a: tip load 20 kN down ----
def test_b2a_tip_deflection():
    el, u = _solve(tip_uz=-20000.0)
    assert u[8] == pytest.approx(-20000.0 * L**3 / (3 * EI), rel=1e-6)


def test_b2a_root_moment_and_shear():
    el, u = _solve(tip_uz=-20000.0)
    d = member_diagram(el, u[:6], u[6:], n_stations=5)
    assert abs(d["moment_y"][0]) == pytest.approx(20000.0 * L, rel=1e-6)
    assert abs(d["shear_z"][0]) == pytest.approx(20000.0, rel=1e-6)


def test_b2a_shear_constant_and_tip_moment_zero():
    el, u = _solve(tip_uz=-20000.0)
    d = member_diagram(el, u[:6], u[6:], n_stations=5)
    assert all(abs(abs(s) - 20000.0) < 1e-3 for s in d["shear_z"])
    assert abs(d["moment_y"][-1]) < 1e-3


# ---- B2b: UDL 10 kN/m down ----
def test_b2b_tip_deflection():
    el, u = _solve(q_z=-10000.0)
    assert u[8] == pytest.approx(-10000.0 * L**4 / (8 * EI), rel=1e-6)


def test_b2b_root_moment_and_shear():
    el, u = _solve(q_z=-10000.0)
    d = member_diagram(el, u[:6], u[6:], q_z=-10000.0, n_stations=5)
    assert abs(d["moment_y"][0]) == pytest.approx(10000.0 * L**2 / 2, rel=1e-6)
    assert abs(d["shear_z"][0]) == pytest.approx(10000.0 * L, rel=1e-6)


def test_b2b_tip_shear_and_moment_zero():
    el, u = _solve(q_z=-10000.0)
    d = member_diagram(el, u[:6], u[6:], q_z=-10000.0, n_stations=5)
    assert abs(d["shear_z"][-1]) < 1e-3
    assert abs(d["moment_y"][-1]) < 1e-3