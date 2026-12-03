"""Own dense LU decomposition with partial pivoting (vectorized).

Direct stiffness linear algebra for the 3D truss solver. No Qt imports here;
units are N, m, Pa (unit-agnostic: the solver's E/A supply the stiffness
scale). Only our own LU is used for production solves.

Public API
----------
lu_solve(A, b)
    Solve A x = b with our own LU + partial pivoting.
    Returns (x, solver_used, details). On singular input raises
    core.errors.AnalysisError (never fabricated results).
lu_factor(A)
    LU factorization with partial pivoting => (L, U, piv, pivot_magnitudes).
    L is unit-lower, U is upper, piv is the row permutation. Raises on a
    zero pivot (exact singularity).
"""


from __future__ import annotations

import numpy as np

from core.errors import AnalysisError

# Absolute magnitude below which a pivot is treated as a zero pivot
# (exact singularity). Double-precision round-off for a well-scaled
# system is ~1e-16, so 0.0 is a strict, non-fudged singularity test.
ZERO_PIVOT_ABS = 0.0

# Proposed scale-relative threshold for the stability diagnostic
# (core/stability.py).
ZERO_DIAG_TOL_REL = 1e-10



def _diagnose_pivots(pivot_magnitudes, matrix_norm_inf, n):
    """Report tiny pivots without automatically declaring singularity.

    The threshold is a warning heuristic, not a singularity tolerance
    or a condition-number estimate.
    """
    threshold = (
        np.finfo(float).eps * max(int(n), 1) * float(matrix_norm_inf)
    )

    tiny_indices = np.flatnonzero(pivot_magnitudes <= threshold)
    maximum = float(np.max(pivot_magnitudes))
    minimum = float(np.min(pivot_magnitudes))

    pivot_ratio = minimum / maximum if maximum > 0 else 0.0
    warnings = []

    if tiny_indices.size:
        steps = [int(i) + 1 for i in tiny_indices]
        magnitudes = [float(pivot_magnitudes[i]) for i in tiny_indices]

        warnings.append(
            f"Tiny LU pivot(s) at elimination step(s) {steps}; "
            f"magnitudes={magnitudes}; warning threshold={threshold:.6e}. "
            "This warning does not by itself establish singularity. "
            "The pivot ratio is not a condition-number estimate."
        )

    return {
        "matrix_inf_norm": float(matrix_norm_inf),
        "pivot_warning_threshold": float(threshold),
        "tiny_pivot_indices": [int(i) for i in tiny_indices],
        "tiny_pivot_steps": [int(i) + 1 for i in tiny_indices],
        "tiny_pivot_magnitudes": [
            float(pivot_magnitudes[i]) for i in tiny_indices
        ],
        "min_pivot_magnitude": minimum,
        "max_pivot_magnitude": maximum,
        "min_to_max_pivot_ratio": float(pivot_ratio),
        "warnings": warnings,
    }


def lu_factor(A):
    """LU factorization with partial pivoting.

    Parameters
    ----------
    A : (n, n) array_like
        Square matrix.

    Returns
    -------
    L : (n, n) ndarray
        Unit lower triangular factor.
    U : (n, n) ndarray
        Upper triangular factor.
    piv : (n,) ndarray of int
        Row permutation such that L @ U == P @ A, where P is the
        permutation matrix implied by piv (piv[k] = original row now at
        position k).
    pivot_magnitudes : (n,) ndarray of float
        Magnitude of each pivot used during elimination.

    Raises
    ------
    AnalysisError
        If a zero pivot is encountered (matrix is exactly singular).
    """
    try:
        A = np.array(A, dtype=float, copy=True)
    except (TypeError, ValueError, OverflowError) as exc:
        raise AnalysisError(
            f"lu_factor: matrix must contain numeric values: {exc}"
        ) from exc

    if A.ndim != 2:
        raise AnalysisError(
            f"lu_factor: matrix must be 2-D, got ndim={A.ndim}."
        )

    n = A.shape[0]
    if A.shape[1] != n:
        raise AnalysisError(
            f"lu_factor: matrix must be square, got shape {A.shape}."
        )

    if n == 0:
        raise AnalysisError("lu_factor: matrix must be non-empty.")

    if not np.all(np.isfinite(A)):
        raise AnalysisError(
            "lu_factor: matrix contains NaN/inf values."
        )

    piv = np.arange(n, dtype=int)
    pivot_magnitudes = np.empty(n, dtype=float)

    for k in range(n - 1):
        # Partial pivoting: choose row with largest |A[k:, k]|.
        p = k + int(np.argmax(np.abs(A[k:, k])))
        pivot_magnitudes[k] = abs(A[p, k])

        if pivot_magnitudes[k] <= ZERO_PIVOT_ABS:
            raise AnalysisError(
                "Singular matrix: zero pivot at column=%d row=%d. "
                "LU decomposition cannot proceed."
                % (k, p)
            )

        if p != k:
            A[[k, p]] = A[[p, k]]
            piv[k], piv[p] = piv[p], piv[k]

        # Store multipliers and perform the Schur complement update using
        # vectorised numpy operations (no triple Python loops).
        if A[k, k] != 0.0:
            A[k + 1 :, k] /= A[k, k]
            A[k + 1 :, k + 1 :] -= np.outer(
                A[k + 1 :, k], A[k, k + 1 :]
            )

    pivot_magnitudes[n - 1] = abs(A[n - 1, n - 1])
    if pivot_magnitudes[n - 1] <= ZERO_PIVOT_ABS:
        raise AnalysisError(
            "Singular matrix: zero pivot at column=%d row=%d. "
            "LU decomposition cannot proceed."
            % (n - 1, n - 1)
        )

    L = np.tril(A)
    np.fill_diagonal(L, 1.0)
    U = np.triu(A)
    return L, U, piv, pivot_magnitudes


def lu_solve(A, b):
    """Solve A x = b using our own LU decomposition with partial pivoting.

    Parameters
    ----------
    A : (n, n) array_like
        Square matrix.
    b : (n,) array_like
        Right-hand side vector (unit-agnostic; length n).

    Returns
    -------
    x : (n,) ndarray
        Solution vector.
    solver_used : str
        Always "own_lu" (never a NumPy solver embedded here).
    details : dict
        Diagnostics including "n" and the pivot magnitudes.

    Raises
    ------
    AnalysisError
        If A is singular (zero pivot), or if A/b contain NaN/inf values,
        or shapes are incompatible.
    """
    try:
        A = np.array(A, dtype=float, copy=True)
    except (TypeError, ValueError, OverflowError) as exc:
        raise AnalysisError(
            f"lu_solve: matrix must contain numeric values: {exc}"
        ) from exc

    try:
        b = np.array(b, dtype=float, copy=True)
    except (TypeError, ValueError, OverflowError) as exc:
        raise AnalysisError(
            f"lu_solve: right-hand side must contain numeric values: {exc}"
        ) from exc

    if A.ndim != 2:
        raise AnalysisError(
            f"lu_solve: A must be 2-D, got ndim={A.ndim}."
        )

    n_rows, n_cols = A.shape

    if n_rows != n_cols:
        raise AnalysisError(
            f"lu_solve: A must be square, got shape {A.shape}."
        )

    if n_rows == 0:
        raise AnalysisError("lu_solve: matrix must be non-empty.")

    if b.ndim == 1:
        b = b.reshape(-1, 1)
    elif b.ndim != 2:
        raise AnalysisError(
            f"lu_solve: b must be 1-D or 2-D, got ndim={b.ndim}."
        )

    if b.shape[1] == 0:
        raise AnalysisError("lu_solve: right-hand side must be non-empty.")

    if n_rows != b.shape[0]:
        raise AnalysisError(
            f"lu_solve: incompatible shapes A {A.shape} and b {b.shape}."
        )

    if not np.all(np.isfinite(A)) or not np.all(np.isfinite(b)):
        raise AnalysisError(
            "lu_solve: matrix or right-hand side contains NaN/inf values."
        )

    with np.errstate(over="ignore", invalid="ignore"):
        matrix_norm_inf = float(np.linalg.norm(A, ord=np.inf))

    if not np.isfinite(matrix_norm_inf):
        raise AnalysisError(
            "lu_solve: matrix infinity norm overflowed; "
            "rescale the system before solving."
        )

    # Keep row swaps on A and b consistent (b is swapped in lockstep).
    b = b.copy()
    pivot_magnitudes = np.empty(n_rows, dtype=float)

    for k in range(n_rows - 1):
        p = k + int(np.argmax(np.abs(A[k:, k])))
        pivot_magnitudes[k] = abs(A[p, k])

        if pivot_magnitudes[k] <= ZERO_PIVOT_ABS:
            raise AnalysisError(
                "Singular matrix: zero pivot at column=%d row=%d. "
                "The system has no unique solution." % (k, p)
            )

        if p != k:
            A[[k, p]] = A[[p, k]]
            b[[k, p]] = b[[p, k]]

        if A[k, k] != 0.0:
            A[k + 1 :, k] /= A[k, k]
            A[k + 1 :, k + 1 :] -= np.outer(
                A[k + 1 :, k], A[k, k + 1 :]
            )

    pivot_magnitudes[n_rows - 1] = abs(A[n_rows - 1, n_rows - 1])
    if pivot_magnitudes[n_rows - 1] <= ZERO_PIVOT_ABS:
        raise AnalysisError(
            "Singular matrix: zero pivot at column=%d row=%d. "
            "The system has no unique solution." % (n_rows - 1, n_rows - 1)
        )

    # Forward substitution (unit-lower L stored below the diagonal).
    for i in range(n_rows):
        b[i] -= A[i, :i] @ b[:i]

    # Backward substitution (upper triangular U stored in the upper part).
    for i in range(n_rows - 1, -1, -1):
        b[i] = (b[i] - A[i, i + 1 :] @ b[i + 1 :]) / A[i, i]

    x = b.ravel()

    pivot_diagnostics = _diagnose_pivots(
        pivot_magnitudes,
        matrix_norm_inf,
        n_rows,
    )

    details = {
        "n": int(n_rows),
        "pivot_magnitudes": pivot_magnitudes.copy(),
        "singular": False,
        "solver": "own_lu",
        **pivot_diagnostics,
    }

    return x, "own_lu", details
