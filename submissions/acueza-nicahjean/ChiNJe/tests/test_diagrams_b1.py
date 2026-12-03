import numpy as np
import pytest

from core.diagrams import model_diagrams
from core.frame3d import Frame3D
from tests.test_frame3d_benchmarks import (
    solve_b1, E, G, A, I, J, L_TOTAL, W,
)

N = 8


def _diagrams():
    sol = solve_b1(N)
    xs = np.linspace(0.0, L_TOTAL, N + 1)
    elements = {
        i + 1: Frame3D(i + 1, i + 2, E, G, A, I, I, J,
                       (xs[i], 0, 0), (xs[i + 1], 0, 0))
        for i in range(N)
    }
    node_index = {i + 1: i for i in range(N + 1)}
    loads = {mid: {"q_z": -W} for mid in elements}
    return model_diagrams(elements, sol["displacements"], node_index, loads,
                          n_stations=5)


def test_b1_midspan_moment():
    d = _diagrams()
    # element 4 ends at x = L/2
    assert abs(d[4]["moment_y"][-1]) == pytest.approx(W * L_TOTAL**2 / 8, rel=1e-6)


def test_b1_support_shear():
    d = _diagrams()
    assert abs(d[1]["shear_z"][0]) == pytest.approx(W * L_TOTAL / 2, rel=1e-6)


def test_b1_midspan_shear_is_zero():
    d = _diagrams()
    assert abs(d[4]["shear_z"][-1]) < 1e-3 * W * L_TOTAL / 2


def test_b1_moment_zero_at_supports():
    d = _diagrams()
    assert abs(d[1]["moment_y"][0]) < 1e-6 * W * L_TOTAL**2
    assert abs(d[N]["moment_y"][-1]) < 1e-6 * W * L_TOTAL**2