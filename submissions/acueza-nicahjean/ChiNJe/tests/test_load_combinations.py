import pytest

from core.api import analyze_with_loads
from core.demo_cases import portal_frame_cases
from core.load_combinations import combine_results, envelope, strength_combinations
from core.loading import build_self_weight_loads
from core.property_assignment import resolve_member_properties


def _case_inputs(model):
    config = model.metadata["analysis_config"]
    props = resolve_member_properties(model, member_types=config["member_types"])
    dead = build_self_weight_loads(model, gravity=config["gravity"],
                                   per_member_A=props.per_member_A,
                                   per_member_density=props.per_member_density).nodal_loads
    return dead


def _factored(nodal, member, factors):
    result = {}
    for case, loads in (("D", nodal), ("W", {2: {"ux": 20000.0}}), ("E", {2: {"ux": 10000.0}})):
        factor = factors.get(case, 0.0)
        for nid, comps in loads.items():
            for dof, value in comps.items():
                result.setdefault(nid, {})[dof] = result.get(nid, {}).get(dof, 0.0) + factor * value
    member_load = {}
    for mid, comps in member.items():
        factor = factors.get("L", 0.0)
        member_load[mid] = {dof: factor * value for dof, value in comps.items()}
    return result, member_load


def test_superposition_matches_direct_analysis_for_multiple_combinations():
    model, cases = portal_frame_cases()
    dead = _case_inputs(model)
    selected = [
        {"D": 1.4},
        {"D": 1.2, "L": 1.6},
        {"D": 1.2, "W": 1.0, "L": 1.0},
    ]
    for index, factors in enumerate(selected):
        combined = combine_results(cases, factors)
        nloads, mloads = _factored(dead, {2: {"q_z": -4800.0}}, factors)
        direct = analyze_with_loads(model, nodal_loads=nloads, member_loads=mloads, case_id=f"DIRECT-{index}")
        for nid, comps in combined["nodes"].items():
            for dof, expected in comps.items():
                assert getattr(direct.nodes[nid], dof) == pytest.approx(expected, rel=1e-9, abs=1e-15)
        for nid, comps in combined["reactions"].items():
            for component, expected in comps.items():
                attr = {"fx":"fx", "fy":"fy", "fz":"fz", "mx":"mx", "my":"my", "mz":"mz"}[component]
                assert getattr(direct.reactions[nid], attr) == pytest.approx(expected, rel=1e-9, abs=1e-8)


def test_dead_only_combination_is_1_4_times_dead_result():
    _, cases = portal_frame_cases()
    actual = combine_results(cases, {"D": 1.4})
    for nid, node in cases["D"].nodes.items():
        for dof in ("ux", "uy", "uz", "rx", "ry", "rz"):
            assert actual["nodes"][nid][dof] == pytest.approx(1.4 * getattr(node, dof), rel=1e-12, abs=1e-15)


def test_envelope_matches_brute_force_governing_combination():
    _, cases = portal_frame_cases()
    combos = strength_combinations()
    combined = {c.combination_id: combine_results(cases, c.factors) for c in combos}
    result = envelope(combined)
    for field, components in result.items():
        for component, extrema in components.items():
            candidates = []
            for cid, data in combined.items():
                if field == "member_end_actions":
                    end, index = component.split("[")
                    index = int(index[:-1])
                    candidates.extend((arr[index], cid, mid) for mid, ends in data[field].items() for e, arr in ends.items() if e == end)
                else:
                    candidates.extend((vals[component], cid, eid) for eid, vals in data[field].items())
            assert extrema["max"]["value"] == max(v[0] for v in candidates)
            assert extrema["max"]["combination_id"] == next(v[1] for v in candidates if v[0] == extrema["max"]["value"])
            assert extrema["min"]["value"] == min(v[0] for v in candidates)
            assert extrema["min"]["combination_id"] == next(v[1] for v in candidates if v[0] == extrema["min"]["value"])


def test_invalid_combination_inputs_raise_clear_errors():
    with pytest.raises(ValueError, match="Missing load case"):
        combine_results({}, {"D": 1.4})
    _, cases = portal_frame_cases()
    with pytest.raises(ValueError, match="Missing load case"):
        combine_results(cases, {"UNKNOWN": 1.0})
