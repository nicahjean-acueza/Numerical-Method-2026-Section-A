
"""Tests for group-based self-weight generation."""

import pytest

from core.errors import AnalysisError
from core.model import Model, Node, Member
from core.loading import build_self_weight_loads


RHO = 7850.0
G = 9.815
A0 = 0.02


def _test_model():
    """Two connected members with different section groups."""

    return Model(
        name="Self-weight test",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 3.0, 0.0, 0.0),
            Node(3, 3.0, 4.0, 0.0),
        ],
        members=[
            Member(1, 1, 2, "MAIN_LEG"),
            Member(2, 2, 3, "LEG_RING"),
        ],
    )


def test_member_areas_match_group_ratios():
    model = _test_model()

    result = build_self_weight_loads(model)

    assert result.per_member_A == pytest.approx([
        A0,
        A0 * 0.35,
    ])

    assert result.group_areas["MAIN_LEG"] == pytest.approx(A0)
    assert result.group_areas["LEG_RING"] == pytest.approx(A0 * 0.35)


def test_member_weights_match_independent_calculation():
    model = _test_model()

    result = build_self_weight_loads(model)

    expected_main_leg = RHO * G * A0 * 3.0

    expected_leg_ring = RHO * G * (A0 * 0.35) * 4.0

    assert result.member_weights[1] == pytest.approx(
        expected_main_leg, rel=1e-12
    )

    assert result.member_weights[2] == pytest.approx(
        expected_leg_ring, rel=1e-12
    )


def test_each_member_weight_is_split_equally_between_endpoints():
    model = _test_model()

    result = build_self_weight_loads(model)

    W1 = result.member_weights[1]
    W2 = result.member_weights[2]

    assert result.nodal_loads[1]["uz"] == pytest.approx(-W1 / 2.0)

    assert result.nodal_loads[2]["uz"] == pytest.approx(
        -(W1 / 2.0 + W2 / 2.0)
    )

    assert result.nodal_loads[3]["uz"] == pytest.approx(-W2 / 2.0)


def test_total_applied_gravity_equals_total_member_weight():
    model = _test_model()

    result = build_self_weight_loads(model)

    assert result.total_applied_gravity == pytest.approx(
        result.total_member_weight,
        rel=1e-12,
    )

    assert result.load_check_error < 1e-12


def test_member_area_list_preserves_model_order():
    model = _test_model()

    result = build_self_weight_loads(model)

    assert len(result.per_member_A) == len(model.members)

    for index, member in enumerate(model.members):
        assert result.per_member_A[index] == pytest.approx(
            result.group_areas[member.group]
        )


def test_group_ratio_override_is_respected():
    model = _test_model()

    result = build_self_weight_loads(
        model,
        options={
            "A0": 0.03,
            "RATIO_LEG_RING": 0.50,
        },
    )

    assert result.per_member_A == pytest.approx([
        0.03,
        0.015,
    ])

    assert result.options_used["A0"] == pytest.approx(0.03)
    assert result.options_used["RATIO_LEG_RING"] == pytest.approx(0.50)


def test_unknown_member_group_raises():
    model = _test_model()
    model.members[0].group = "UNKNOWN_GROUP"

    with pytest.raises(AnalysisError, match="Unknown member group"):
        build_self_weight_loads(model)


def test_zero_length_member_raises():
    model = Model(
        name="Zero-length test",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 0.0, 0.0, 0.0),
        ],
        members=[
            Member(1, 1, 2, "MAIN_LEG"),
        ],
    )

    with pytest.raises(AnalysisError, match="zero or invalid length"):
        build_self_weight_loads(model)


@pytest.mark.parametrize(
    "density,gravity",
    [
        (0.0, 9.815),
        (7850.0, 0.0),
        (float("nan"), 9.815),
        (7850.0, float("inf")),
    ],
)
def test_invalid_density_or_gravity_raises(density, gravity):
    model = _test_model()

    with pytest.raises(AnalysisError):
        build_self_weight_loads(
            model,
            density=density,
            gravity=gravity,
        )


def test_unconnected_node_receives_no_gravity_load():
    model = _test_model()
    model.nodes.append(Node(4, 100.0, 100.0, 100.0))

    result = build_self_weight_loads(model)

    assert 4 not in result.nodal_loads

def test_assigned_member_areas_and_densities_calculate_individual_weights():
    model = _test_model()

    areas = [0.002, 0.004]
    densities = [7850.0, 7700.0]
    gravity = 9.81

    result = build_self_weight_loads(
        model,
        gravity=gravity,
        per_member_A=areas,
        per_member_density=densities,
    )

    expected_member_1 = densities[0] * gravity * areas[0] * 3.0
    expected_member_2 = densities[1] * gravity * areas[1] * 4.0

    assert result.area_source == "ASSIGNED_SECTIONS"
    assert result.per_member_A == pytest.approx(areas)
    assert result.per_member_density == pytest.approx(densities)

    assert result.member_weights[1] == pytest.approx(expected_member_1)
    assert result.member_weights[2] == pytest.approx(expected_member_2)

    assert result.total_member_weight == pytest.approx(
        expected_member_1 + expected_member_2
    )

    assert result.total_applied_gravity == pytest.approx(
        result.total_member_weight
    )

    assert result.load_check_error < 1e-12

    assert result.density is None
    assert result.options_used == {}


def test_assigned_self_weight_requires_both_property_arrays():
    model = _test_model()

    with pytest.raises(
        AnalysisError,
        match="must be provided together",
    ):
        build_self_weight_loads(
            model,
            per_member_A=[0.002, 0.004],
        )


def test_assigned_self_weight_rejects_wrong_array_length():
    model = _test_model()

    with pytest.raises(
        AnalysisError,
        match="exactly 2 values",
    ):
        build_self_weight_loads(
            model,
            per_member_A=[0.002],
            per_member_density=[7850.0, 7700.0],
        )


def test_assigned_self_weight_rejects_invalid_density():
    model = _test_model()

    with pytest.raises(
        AnalysisError,
        match="finite and positive",
    ):
        build_self_weight_loads(
            model,
            per_member_A=[0.002, 0.004],
            per_member_density=[7850.0, float("nan")],
        )