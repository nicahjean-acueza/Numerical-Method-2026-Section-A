import pytest

from core.stability import _classify_eigenvalue


@pytest.mark.parametrize(
    "eigenvalue, expected",
    [
        (-1.0000001e-9, "negative"),
        (-1.0e-9, "zero_energy"),
        (0.0, "zero_energy"),
        (1.0e-9, "zero_energy"),
        (1.0000001e-9, "unresolved"),
        (5.0e-9, "unresolved"),
        (1.0e-8, "soft"),
        (1.0e-5, "soft"),
        (1.0000001e-5, "regular"),
    ],
)
def test_eigenvalue_classification_boundaries(eigenvalue, expected):
    assert _classify_eigenvalue(eigenvalue) == expected
