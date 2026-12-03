from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from core.api import (
    analyze,
    analyze_mock,
    baseline_assumptions,
    describe_model,
    list_cases,
)

from core.errors import AnalysisError
from core.mock_results import make_mock_results
from core.options import DEFAULT_A0, GROUP_RATIOS, resolve_options
from core.results import MOCK_WARNING, AnalysisResults


@dataclass
class FakeNode:
    node_id: int
    x_m: float
    y_m: float
    z_m: float


@dataclass
class FakeMember:
    member_id: int
    start_node: int
    end_node: int


@dataclass
class FakeSupport:
    node_id: int
    restraint: str = "TBD"


def fake_model():
    nodes = [FakeNode(i, 0.0, 0.0, 10.0 * i) for i in range(1, 6)]
    members = [FakeMember(i, i, i + 1) for i in range(1, 5)]
    supports = [FakeSupport(1), FakeSupport(2)]
    return SimpleNamespace(nodes=nodes, members=members, supports=supports)


def test_describe_model_list_style():
    node_ids, member_ids, support_ids, z = describe_model(fake_model())
    assert node_ids == [1, 2, 3, 4, 5]
    assert member_ids == [1, 2, 3, 4]
    assert support_ids == [1, 2]
    assert z[5] == 50.0


def test_describe_model_dict_style():
    model = SimpleNamespace(
        nodes={1: (0, 0, 0), 2: (0, 0, 7.5)},
        members={10: (1, 2)},
        supports={1: "TBD"},
    )
    node_ids, member_ids, support_ids, z = describe_model(model)
    assert node_ids == [1, 2] and member_ids == [10] and support_ids == [1]
    assert z[2] == 7.5


def test_mock_covers_every_id():
    res = analyze_mock(fake_model())
    assert set(res.nodes) == {1, 2, 3, 4, 5}
    assert set(res.members) == {1, 2, 3, 4}
    assert set(res.reactions) == {1, 2}
    assert res.max_node_id == 5
    assert res.max_displacement > 0


def test_mock_is_labeled():
    res = analyze_mock(fake_model())
    assert res.is_mock
    assert MOCK_WARNING in res.warnings


def test_json_round_trip():
    res = make_mock_results([1, 2, 3], [1, 2], [1], z_by_node={1: 0.0, 2: 5.0, 3: 10.0})
    back = AnalysisResults.from_json(res.to_json())
    assert back == res
    assert all(isinstance(k, int) for k in back.nodes)
    assert back.units == "N,m,Pa"
    assert back.stale is False


def test_new_reporting_fields_default_and_round_trip():
    res = analyze_mock(fake_model(), options={"A0": 0.02})
    assert res.solver_used == "MOCK"
    assert res.options_used["A0"] == 0.02

    ratio_keys = [
        key
        for key in res.options_used
        if key.startswith("RATIO_")
    ]

    assert len(ratio_keys) == 13
    assert res.auto_restrained_dofs == {}
    assert res.load_check_error == 0.0
    res.auto_restrained_dofs = {3: ["rx", "ry", "rz"]}
    back = AnalysisResults.from_json(res.to_json())
    assert back.auto_restrained_dofs == {3: ["rx", "ry", "rz"]}
    assert back == res


def test_old_json_without_new_fields_still_loads():
    res = analyze_mock(fake_model())
    d = res.to_dict()
    for k in ("solver_used", "auto_restrained_dofs", "total_member_weight",
              "total_applied_gravity", "options_used"):
        d.pop(k)
    back = AnalysisResults.from_dict(d)
    assert back.solver_used == "" and back.load_check_error is None


def test_cases_and_assumptions_available():
    assert ("LC1", "Self-weight (gravity, -Z)") in list_cases()
    texts = " ".join(baseline_assumptions())
    assert "PROVISIONAL" in texts and "PLACEHOLDER" in texts and "pinned" in texts

def test_list_cases_contains_only_lc1():
    assert list_cases() == [
        ("LC1", "Self-weight (gravity, -Z)")
    ]


def test_lc2_is_rejected():
    with pytest.raises(AnalysisError, match="not implemented"):
        analyze(fake_model(), case_id="LC2")


def test_resolve_options_defaults():
    options = resolve_options()

    assert options["A0"] == DEFAULT_A0
    assert len(GROUP_RATIOS) == 13

    for group, ratio in GROUP_RATIOS.items():
        assert options[f"RATIO_{group}"] == ratio


def test_resolve_options_overrides():
    options = resolve_options({
        "A0": 0.04,
        "RATIO_MAIN_LEG": 0.80,
    })

    assert options["A0"] == 0.04
    assert options["RATIO_MAIN_LEG"] == 0.80
    assert options["RATIO_SHAFT_LEG"] == 1.00
    assert len(options) == 14


@pytest.mark.parametrize(
    "invalid_options",
    [
        {"UNKNOWN_OPTION": 1.0},
        {"A0": -0.02},
        {"A0": 0},
        {"A0": float("nan")},
        {"A0": float("inf")},
        {"A0": float("-inf")},
        {"A0": True},
        {"A0": "0.02"},
        [],
        "not a dictionary",
    ],
)
def test_invalid_options_raise_analysis_error(invalid_options):
    with pytest.raises(AnalysisError):
        resolve_options(invalid_options)

def test_api_returns_complete_resolved_options():
    results = analyze_mock(fake_model(), options={"A0": 0.04})

    expected = resolve_options({"A0": 0.04})

    assert results.options_used == expected


def test_resolved_options_survive_json_round_trip():
    results = analyze_mock(fake_model(), options={"A0": 0.04})

    restored = AnalysisResults.from_json(results.to_json())

    assert restored.options_used == results.options_used
    assert len(restored.options_used) == 14