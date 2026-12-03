"""B0: linear algebra self-test (own LU with partial pivoting)."""

import time

import numpy as np
import pytest

from core.errors import AnalysisError
from core.linalg import lu_factor, lu_solve

RTOL = 1e-10
RESIDUAL_RTOL = 1e-10
PERF_LIMIT = 10.0  # seconds for the n=1467 solve


def _spd_matrix(n, seed):
    """Return a symmetric positive-definite matrix of size n (fixed seed)."""
    rng = np.random.default_rng(seed)
    G = rng.standard_normal((n, n))
    A = G.T @ G + n * np.eye(n)
    return A


def _reference(A, b):
    return np.linalg.solve(A, b)


def _relative_difference(x, x_ref):
    return float(np.max(np.abs(x - x_ref) / (np.abs(x_ref) + 1e-300)))


def _residual(A, x, b):
    return float(np.linalg.norm(A @ x - b) / np.linalg.norm(b))


def test_own_lu_agrees_with_numpy_n5():
    A = _spd_matrix(5, seed=1234)
    b = np.random.default_rng(7).standard_normal(5)

    x, used, details = lu_solve(A, b)
    x_ref = _reference(A, b)

    assert used == "own_lu"
    assert details["singular"] is False
    assert details["n"] == 5
    assert _relative_difference(x, x_ref) < RTOL
    assert _residual(A, x, b) < RESIDUAL_RTOL

def test_own_lu_and_cholesky_agree_with_numpy_n50():
    """Compare custom LU and Cholesky solutions against NumPy."""
    A = _spd_matrix(50, seed=12345)
    b = np.random.default_rng(54321).standard_normal(50)

    # Reference solution using NumPy's direct solver.
    x_ref = np.linalg.solve(A, b)

    # Solution using our own LU implementation.
    x_lu, used, details = lu_solve(A, b)

    # Solution using Cholesky factorization.
    L = np.linalg.cholesky(A)
    y = np.linalg.solve(L, b)
    x_cholesky = np.linalg.solve(L.T, y)

    # Confirm that our custom LU was used.
    assert used == "own_lu"
    assert details["singular"] is False
    assert details["n"] == 50

    # Compare both solutions against NumPy's reference.
    assert _relative_difference(x_lu, x_ref) < RTOL
    assert _relative_difference(x_cholesky, x_ref) < RTOL

    # Check maximum absolute error against the B0 tolerance.
    assert np.max(np.abs(x_lu - x_ref)) < 1e-12
    assert np.max(np.abs(x_cholesky - x_ref)) < 1e-12

    # Check the residuals.
    assert _residual(A, x_lu, b) < RESIDUAL_RTOL
    assert _residual(A, x_cholesky, b) < RESIDUAL_RTOL


def test_own_lu_small():
    A = np.array([[4.0, 1.0], [1.0, 3.0]])
    b = np.array([1.0, 2.0])
    x, used, _ = lu_solve(A, b)
    x_ref = _reference(A, b)
    assert used == "own_lu"
    assert np.allclose(x, x_ref, rtol=RTOL)


def test_own_lu_detects_singular_matrix():
    A = np.array([[1.0, 2.0], [1.0, 2.0]])  # two equal rows -> singular
    b = np.array([1.0, 3.0])
    with pytest.raises(AnalysisError, match="Singular matrix"):
        lu_solve(A, b)


def test_own_lu_detects_singular_identity_scaled():
    A = np.eye(3) * 0.0  # zero matrix -> singular
    b = np.ones(3)
    with pytest.raises(AnalysisError, match="Singular matrix"):
        lu_solve(A, b)


def test_own_lu_fails_gracefully_on_nan():
    A = np.array([[1.0, 0.0], [0.0, 1.0]])
    b = np.array([1.0, np.nan])
    with pytest.raises(AnalysisError, match="NaN"):
        lu_solve(A, b)


def test_own_lu_detects_nonsquare():
    with pytest.raises(AnalysisError, match="incompatible shapes"):
        lu_solve(np.eye(3), np.ones(4))


def test_own_lu_performance_1467():
    n = 1467
    A = _spd_matrix(n, seed=20260101)
    b = np.random.default_rng(99).standard_normal(n)

    t0 = time.perf_counter()
    x, used, details = lu_solve(A, b)
    t1 = time.perf_counter()
    elapsed = t1 - t0

    assert used == "own_lu"
    assert elapsed < PERF_LIMIT, (
        f"own LU at n={n} took {elapsed:.2f}s (target {PERF_LIMIT}s)"
    )
    assert details["n"] == n
    x_ref = _reference(A, b)
    assert _relative_difference(x, x_ref) < RTOL, (
        "own LU disagrees with numpy at n=1467"
    )
    assert _residual(A, x, b) < RESIDUAL_RTOL


def test_own_lu_child_diagonal_large():
    """Larger pivots are normal; a bad LU would return garbage."""
    A = np.array([[1.0, 1e-12], [1e-12, 1.0]])
    b = np.array([1e-12, 1.0])
    x, used, _ = lu_solve(A, b)
    x_ref = _reference(A, b)
    assert used == "own_lu"
    assert np.allclose(x, x_ref, rtol=RTOL)


def test_lu_factor_detects_singular_matrix():
    A = np.eye(4)
    A[0] = A[1]  # two identical rows -> singular
    with pytest.raises(AnalysisError, match="Singular matrix"):
        lu_factor(A)


@pytest.mark.parametrize("bad_value", [np.nan, np.inf, -np.inf])
def test_lu_factor_rejects_nonfinite_matrix(bad_value):
    A = np.eye(2)
    A[1, 1] = bad_value
    with pytest.raises(AnalysisError, match="NaN/inf"):
        lu_factor(A)


def test_lu_factor_rejects_scalar_and_empty_matrix():
    with pytest.raises(AnalysisError, match="2-D"):
        lu_factor(np.array(5.0))

    with pytest.raises(AnalysisError, match="non-empty"):
        lu_factor(np.empty((0, 0)))


def test_lu_solve_rejects_invalid_matrix_dimensions():
    with pytest.raises(AnalysisError, match="2-D"):
        lu_solve(np.array([1.0, 2.0]), np.ones(2))

    with pytest.raises(AnalysisError, match="2-D"):
        lu_solve(np.array(5.0), np.array(1.0))


def test_lu_solve_rejects_empty_matrix():
    with pytest.raises(AnalysisError, match="non-empty"):
        lu_solve(np.empty((0, 0)), np.empty(0))


def test_own_lu_reports_tiny_nonzero_pivot():
    """Tiny nonzero pivot warns but does not automatically reject the solve."""
    A = np.diag([1.0, 1e-18])
    b = np.array([1.0, 1.0])

    x, used, details = lu_solve(A, b)

    assert used == "own_lu"
    assert np.allclose(x, [1.0, 1e18], rtol=1e-14)
    assert details["tiny_pivot_steps"] == [2]
    assert len(details["warnings"]) == 1
    assert details["pivot_warning_threshold"] > 0
    assert details["min_to_max_pivot_ratio"] < 1e-17


def test_own_lu_uniformly_scaled_matrix_has_no_tiny_pivot_warning():
    """Uniform scaling alone must not trigger a tiny-pivot warning."""
    A = np.diag([2e-20, 3e-20])
    expected = np.array([2.0, 4.0])
    b = A @ expected

    x, used, details = lu_solve(A, b)

    assert used == "own_lu"
    assert np.allclose(x, expected, rtol=1e-12, atol=1e-12)
    assert details["warnings"] == []
    assert details["tiny_pivot_steps"] == []

