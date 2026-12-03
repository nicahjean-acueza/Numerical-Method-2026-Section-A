"""Shear, moment and axial diagram values at stations along frame members.

Thin wrapper over Frame3D.station_actions. Units: N, m, N.m.
Sign conventions are those of Frame3D.station_actions
(axial positive = tension).
"""

from __future__ import annotations

import numpy as np

ACTIONS = ("axial", "shear_y", "shear_z", "torsion", "moment_y", "moment_z")


def member_diagram(element, u_start, u_end, q_y=0.0, q_z=0.0, n_stations=11):
    """Section actions at n_stations equally spaced points on one member.

    u_start, u_end: global 6-DOF displacement vectors at each end node.
    Returns {"x": [...], "axial": [...], "shear_y": [...], ...}.
    """
    if int(n_stations) < 2:
        raise ValueError("n_stations must be at least 2.")

    xs = np.linspace(0.0, element.length, int(n_stations))
    out = {"x": [float(x) for x in xs]}
    for name in ACTIONS:
        out[name] = []

    for x in xs:
        a = element.station_actions(x, u_start, u_end, q_y=q_y, q_z=q_z)
        for name in ACTIONS:
            out[name].append(a[name])
    return out


def model_diagrams(elements, u_full, node_index, member_loads=None,
                   n_stations=11):
    """Diagrams for every frame member.

    elements:     {member_id: Frame3D}
    u_full:       global displacement vector (6 DOF per node)
    node_index:   {node_id: 0-based node index}
    member_loads: {member_id: {"q_y": N/m, "q_z": N/m}} or None
    """
    member_loads = member_loads or {}
    result = {}
    for mid, el in elements.items():
        i = node_index[el.start_node_id]
        j = node_index[el.end_node_id]
        u_i = u_full[6 * i:6 * i + 6]
        u_j = u_full[6 * j:6 * j + 6]
        q = member_loads.get(mid, {})
        result[mid] = member_diagram(
            el, u_i, u_j,
            q_y=q.get("q_y", 0.0), q_z=q.get("q_z", 0.0),
            n_stations=n_stations,
        )
    return result


def extremes(diagram, action):
    """(max, min) of one action over a member diagram."""
    values = diagram[action]
    return max(values), min(values)

def diagram_from_end_forces(f_i, length, q_y=0.0, q_z=0.0, n_stations=11):
    """Same equations as Frame3D.station_actions, from local end forces at i."""
    if int(n_stations) < 2:
        raise ValueError("n_stations must be at least 2.")
    xs = np.linspace(0.0, float(length), int(n_stations))
    out = {"x": [float(x) for x in xs]}
    out["axial"] = [-float(f_i[0])] * len(xs)
    out["torsion"] = [-float(f_i[3])] * len(xs)
    out["shear_y"] = [float(f_i[1] + q_y * x) for x in xs]
    out["moment_z"] = [float(f_i[5] - f_i[1] * x - q_y * x**2 / 2.0) for x in xs]
    out["shear_z"] = [float(f_i[2] + q_z * x) for x in xs]
    out["moment_y"] = [float(f_i[4] + f_i[2] * x + q_z * x**2 / 2.0) for x in xs]
    return out


def diagrams_from_result(model, result, member_loads=None, n_stations=11):
    """Diagrams for all frame members of a solve_structure() result.

    member_loads must be the same {member_id: {"q_y", "q_z"}} (local axes)
    that was passed to solve_structure.
    """
    member_loads = member_loads or {}
    xyz = {n.node_id: (n.x, n.y, n.z) for n in model.nodes}
    out = {}
    for m in model.members:
        mid = m.member_id
        if mid not in result.member_end_actions:
            continue  # truss member: axial force only
        a = np.array(xyz[m.start_node], dtype=float)
        b = np.array(xyz[m.end_node], dtype=float)
        q = member_loads.get(mid, {})
        out[mid] = diagram_from_end_forces(
            result.member_end_actions[mid]["i"],
            float(np.linalg.norm(b - a)),
            q.get("q_y", 0.0), q.get("q_z", 0.0), n_stations,
        )
    return out