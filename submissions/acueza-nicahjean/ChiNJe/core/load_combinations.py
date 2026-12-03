"""Linear load combinations and response envelopes for controlled demos."""

from dataclasses import dataclass
from typing import Any, Dict, Mapping


@dataclass(frozen=True)
class Combination:
    combination_id: str
    description: str
    factors: Dict[str, float]


def strength_combinations():
    """Return requested NSCP 2015 §203.3.1 demonstration combinations."""
    entries = [
        ("C203-1", "1.4D", {"D": 1.4}),
        ("C203-2", "1.2D + 1.6L", {"D": 1.2, "L": 1.6}),
        ("C203-3", "1.2D + 1.0L", {"D": 1.2, "L": 1.0}),
        ("C203-3W", "1.2D + 0.5W", {"D": 1.2, "W": 0.5}),
        ("C203-4", "1.2D + 1.0W + 1.0L", {"D": 1.2, "W": 1.0, "L": 1.0}),
        ("C203-5", "1.2D + 1.0E + 1.0L", {"D": 1.2, "E": 1.0, "L": 1.0}),
        ("C203-6", "0.9D + 1.0W", {"D": 0.9, "W": 1.0}),
        ("C203-7", "0.9D + 1.0E", {"D": 0.9, "E": 1.0}),
    ]
    result = []
    for base_id, description, factors in entries:
        directions = [("+W", 1.0), ("-W", -1.0)] if "W" in factors else [("", 1.0)]
        if "E" in factors:
            directions = [("+E", 1.0), ("-E", -1.0)]
        for suffix, sign in directions:
            signed = dict(factors)
            if "W" in signed:
                signed["W"] *= sign
            if "E" in signed:
                signed["E"] *= sign
            result.append(Combination(base_id + suffix, description + (f" ({suffix})" if suffix else ""), signed))
    return result


def _value(obj, name, default=None):
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _scaled_sum(results_by_case, factors, field, ids, component_names):
    output = {}
    for key in ids:
        output[key] = {}
        for name in component_names:
            output[key][name] = sum(
                float(factor) * float(_value(_value(results_by_case[case], field)[key], name, 0.0))
                for case, factor in factors.items()
            )
    return output


def combine_results(results_by_case, factors):
    """Superpose result fields into a plain dictionary, never AnalysisResults."""
    if not isinstance(factors, Mapping) or not factors:
        raise ValueError("factors must be a non-empty mapping of case IDs to factors")
    missing = [case for case in factors if case not in results_by_case]
    if missing:
        raise ValueError(f"Missing load case result(s): {', '.join(map(str, missing))}")
    first = next(iter(results_by_case.values()))
    node_ids = set(_value(first, "nodes", {}))
    reaction_ids = set(_value(first, "reactions", {}))
    member_ids = set(_value(first, "members", {}))
    end_actions = _value(first, "member_end_actions", {})
    combined = {
        "nodes": _scaled_sum(results_by_case, factors, "nodes", node_ids, ("ux", "uy", "uz", "rx", "ry", "rz")),
        "reactions": _scaled_sum(results_by_case, factors, "reactions", reaction_ids, ("fx", "fy", "fz", "mx", "my", "mz")),
        "members": _scaled_sum(results_by_case, factors, "members", member_ids, ("axial_i", "axial_j")),
        "member_end_actions": {},
    }
    for mid, ends in end_actions.items():
        combined["member_end_actions"][mid] = {}
        for end, actions in ends.items():
            combined["member_end_actions"][mid][end] = [
                sum(float(factors[c]) * float(results_by_case[c].member_end_actions[mid][end][i]) for c in factors)
                for i in range(len(actions))
            ]
    return combined


def envelope(combined_by_id):
    """Return per-component extrema, governing combination, and entity ID."""
    if not combined_by_id:
        raise ValueError("combined_by_id must not be empty")
    records = {}
    for cid, result in combined_by_id.items():
        for field in ("nodes", "reactions", "members"):
            for entity_id, components in result.get(field, {}).items():
                for component, value in components.items():
                    records.setdefault((field, component), []).append((float(value), cid, entity_id))
        for mid, ends in result.get("member_end_actions", {}).items():
            for end, actions in ends.items():
                for index, value in enumerate(actions):
                    records.setdefault(("member_end_actions", f"{end}[{index}]"), []).append((float(value), cid, mid))
    output = {}
    for (field, component), values in records.items():
        low = min(values, key=lambda item: item[0])
        high = max(values, key=lambda item: item[0])
        output.setdefault(field, {})[component] = {
            "max": {"value": high[0], "combination_id": high[1], "entity_id": high[2]},
            "min": {"value": low[0], "combination_id": low[1], "entity_id": low[2]},
        }
    return output
