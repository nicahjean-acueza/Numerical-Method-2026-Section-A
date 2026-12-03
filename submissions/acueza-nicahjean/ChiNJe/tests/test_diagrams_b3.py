"""B3 portal frame: displacements, reactions and member-end moments
and shears vs the hand solution in docs/BENCHMARKS.md (tol 1e-3).

The hand solution neglects axial deformation. At A = 0.05 m2 the joint
rotation differs from it by about 0.14%. The large-area test shows the
solver matches the hand value when that assumption holds.
"""
import math

import pytest

from core.demo_models import build_portal_frame_demo
from core.diagrams import diagrams_from_result
from core.structure_solver import solve_structure

E = 200e9
I = 8.0e-5
A = 0.05
J = 1.0e-4
H = 20000.0
TOL = 1e-3


def _run(area=A):
    model = build_portal_frame_demo()
    types = {1: "frame3d", 2: "frame3d", 3: "frame3d"}
    fixed = {n: ["ux", "uy", "uz", "rx", "ry", "rz"] for n in (1, 4)}
    res = solve_structure(
        model, E, area, member_types=types, Iy=I, Iz=I, J=J,
        fixed_dofs=fixed, applied_load={2: {"ux": H}},
    )
    return model, res


def _mag(d, a, b, i):
    """Magnitude of the two bending (or shear) components at station i."""
    return math.hypot(d[a][i], d[b][i])


def test_b3_sway():
    _, r = _run()
    u = r.u_full
    assert u[6 * 1 + 0] == pytest.approx(5.333e-3, rel=TOL)   # node B ux
    assert u[6 * 2 + 0] == pytest.approx(5.333e-3, rel=TOL)   # node C ux


def test_b3_rotation_matches_hand_solution_when_axial_is_negligible():
    _, r = _run(area=50.0)
    u = r.u_full
    assert abs(u[6 * 1 + 4]) == pytest.approx(1.0e-3, rel=TOL)
    assert abs(u[6 * 2 + 4]) == pytest.approx(1.0e-3, rel=TOL)


def test_b3_rotation_at_real_area_within_axial_effect():
    # Documented: the hand value neglects axial deformation (about 0.14%).
    _, r = _run()
    u = r.u_full
    assert abs(u[6 * 1 + 4]) == pytest.approx(1.0e-3, rel=2e-3)
    assert abs(u[6 * 2 + 4]) == pytest.approx(1.0e-3, rel=2e-3)


def test_b3_reactions():
    _, r = _run()
    F = r.R_full
    assert abs(F[6 * 0 + 0]) == pytest.approx(10000.0, rel=TOL)
    assert abs(F[6 * 3 + 0]) == pytest.approx(10000.0, rel=TOL)
    assert abs(F[6 * 0 + 2]) == pytest.approx(5333.33, rel=TOL)
    assert abs(F[6 * 3 + 2]) == pytest.approx(5333.33, rel=TOL)


def test_b3_column_moments():
    model, r = _run()
    d = diagrams_from_result(model, r, n_stations=5)
    assert _mag(d[1], "moment_y", "moment_z", 0) == pytest.approx(24000.0, rel=TOL)
    assert _mag(d[1], "moment_y", "moment_z", -1) == pytest.approx(16000.0, rel=TOL)
    assert _mag(d[3], "moment_y", "moment_z", 0) == pytest.approx(24000.0, rel=TOL)
    assert _mag(d[3], "moment_y", "moment_z", -1) == pytest.approx(16000.0, rel=TOL)


def test_b3_beam_moments_and_shear():
    model, r = _run()
    d = diagrams_from_result(model, r, n_stations=5)
    assert _mag(d[2], "moment_y", "moment_z", 0) == pytest.approx(16000.0, rel=TOL)
    assert _mag(d[2], "moment_y", "moment_z", -1) == pytest.approx(16000.0, rel=TOL)
    assert _mag(d[2], "shear_y", "shear_z", 0) == pytest.approx(5333.33, rel=TOL)


def test_b3_column_shear_is_half_h():
    model, r = _run()
    d = diagrams_from_result(model, r, n_stations=5)
    assert _mag(d[1], "shear_y", "shear_z", 0) == pytest.approx(10000.0, rel=TOL)
    assert _mag(d[3], "shear_y", "shear_z", 0) == pytest.approx(10000.0, rel=TOL)