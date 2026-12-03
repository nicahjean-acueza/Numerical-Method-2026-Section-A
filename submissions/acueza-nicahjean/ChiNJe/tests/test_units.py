
"""Tests for the structural solver unit conversion module."""

import math

import pytest

from core.units import UnitConverter, UnitSystem


@pytest.fixture
def converter():
    return UnitConverter()


def test_workbook_factors_loaded(converter):
    """Conversion factors must load from the Excel workbook."""
    assert len(converter.factors) == 17
    assert math.isclose(
        converter.factors["node_length"]["imperial_to_metric"],
        0.3048,
        rel_tol=1e-12,
    )


@pytest.mark.parametrize(
    "quantity, imperial_value, expected_si",
    [
        ("node_length", 10.0, 3.048),
        ("section_length", 10.0, 0.254),
        ("area", 10.0, 0.0064516),
        ("second_moment_of_area", 10.0, 4.162314256e-6),
        ("force", 10.0, 44482.216152605),
        ("moment", 10.0, 13558.179483314),
        ("stress", 10.0, 68947572.93168361),
        ("distributed_load", 10.0, 145939.02937206366),
    ],
)
def test_imperial_to_si(
    converter, quantity, imperial_value, expected_si
):
    """Imperial values must convert correctly into SI."""
    actual = converter.convert_to_si(
        imperial_value,
        quantity,
        UnitSystem.IMPERIAL,
    )

    assert math.isclose(actual, expected_si, rel_tol=1e-10)


@pytest.mark.parametrize(
    "quantity, metric_value, expected_si",
    [
        ("node_length", 10.0, 10.0),
        ("section_length", 10.0, 0.01),
        ("area", 10.0, 1e-5),
        ("second_moment_of_area", 10.0, 1e-11),
        ("force", 10.0, 10000.0),
        ("moment", 10.0, 10000.0),
        ("stress", 10.0, 10e6),
        ("distributed_load", 10.0, 10000.0),
    ],
)
def test_standard_metric_to_si(
    converter, quantity, metric_value, expected_si
):
    """Standard Metric values must convert correctly into SI."""
    actual = converter.convert_to_si(
        metric_value,
        quantity,
        UnitSystem.STANDARD_METRIC,
    )

    assert math.isclose(actual, expected_si, rel_tol=1e-10)


@pytest.mark.parametrize(
    "quantity, si_value, expected_imperial",
    [
        ("node_length", 3.048, 10.0),
        ("section_length", 0.254, 10.0),
        ("area", 0.0064516, 10.0),
        ("force", 44482.216152605, 10.0),
        ("moment", 13558.179483314, 10.0),
        ("stress", 68947572.93168361, 10.0),
        ("distributed_load", 145939.02937206366, 10.0),
    ],
)
def test_si_to_imperial(
    converter, quantity, si_value, expected_imperial
):
    """SI values must convert correctly into Imperial."""
    actual = converter.convert_from_si(
        si_value,
        quantity,
        UnitSystem.IMPERIAL,
    )

    assert math.isclose(actual, expected_imperial, rel_tol=1e-10)


def test_si_passthrough(converter):
    """SI values must remain unchanged."""
    value = 123.456

    assert converter.convert_to_si(
        value, "force", UnitSystem.SI
    ) == value

    assert converter.convert_from_si(
        value, "force", UnitSystem.SI
    ) == value


def test_round_trip_conversion(converter):
    """Imperial to SI and back must recover the original value."""
    original = 25.0

    si_value = converter.convert_to_si(
        original,
        "force",
        UnitSystem.IMPERIAL,
    )

    recovered = converter.convert_from_si(
        si_value,
        "force",
        UnitSystem.IMPERIAL,
    )

    assert math.isclose(recovered, original, rel_tol=1e-12)


def test_unknown_quantity_rejected(converter):
    """Unknown quantities must not silently pass through."""
    with pytest.raises(ValueError):
        converter.convert_to_si(
            10.0, "unknown_quantity", UnitSystem.IMPERIAL
        )


def test_unknown_quantity_rejected_for_si(converter):
    with pytest.raises(ValueError, match="Unsupported conversion quantity"):
        converter.convert_to_si(
            10.0,
            "unknown_quantity",
            UnitSystem.SI,
        )

    with pytest.raises(ValueError, match="Unsupported conversion quantity"):
        converter.convert_from_si(
            10.0,
            "unknown_quantity",
            UnitSystem.SI,
        )


def test_invalid_unit_system_rejected(converter):
    """Invalid unit systems must raise an error."""
    with pytest.raises(ValueError):
        converter.convert_to_si(
            10.0, "force", "UNKNOWN"
        )


@pytest.mark.parametrize("invalid_value", [float("nan"), float("inf")])
def test_non_finite_values_rejected(converter, invalid_value):
    """NaN and infinity must not enter the conversion layer."""
    with pytest.raises(ValueError):
        converter.convert_to_si(
            invalid_value, "force", UnitSystem.IMPERIAL
        )


def test_boolean_value_rejected(converter):
    """Boolean values must not be accepted as numeric input."""
    with pytest.raises(TypeError):
        converter.convert_to_si(
            True, "force", UnitSystem.IMPERIAL
        )
