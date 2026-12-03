"""Fake results so the app (track B) can be built before the real solver exists.

Every result carries MOCK_WARNING. Never use these numbers in a report as real results.
"""
from __future__ import annotations

import math
from typing import Dict, Iterable, Optional

from core.results import (
    MOCK_WARNING,
    AnalysisResults,
    MemberResult,
    NodeResult,
    ReactionResult,
)


def make_mock_results(
    node_ids: Iterable[int],
    member_ids: Iterable[int],
    support_ids: Iterable[int],
    z_by_node: Optional[Dict[int, float]] = None,
    case_id: str = "LC1",
    run_id: str = "MOCK-RUN",
    options: Optional[Dict[str, float]] = None,
) -> AnalysisResults:
    """Return plausible fake results for every node, support and member id."""
    node_ids = list(node_ids)
    member_ids = list(member_ids)
    support_ids = list(support_ids)
    z_by_node = z_by_node or {}
    height = max(z_by_node.values(), default=1.0) or 1.0

    nodes: Dict[int, NodeResult] = {}
    max_disp, max_id = 0.0, None
    for nid in node_ids:
        s = (z_by_node.get(nid, 0.0) / height) ** 2  # sway grows with height
        ux, uy, uz = 0.30 * s, 0.05 * s, -0.01 * s  # m
        nodes[nid] = NodeResult(node_id=nid, ux=ux, uy=uy, uz=uz, ry=0.001 * s)
        d = math.sqrt(ux * ux + uy * uy + uz * uz)
        if d > max_disp:
            max_disp, max_id = d, nid

    n_sup = max(len(support_ids), 1)
    reactions = {
        sid: ReactionResult(node_id=sid, fx=-1.0e5 / n_sup, fz=1.0e7 / n_sup)
        for sid in support_ids
    }
    members = {}
    for mid in member_ids:
        n = -1.0e4 * (1 + (mid % 7))  # N, compression, alternating sizes
        members[mid] = MemberResult(member_id=mid, axial_i=n, axial_j=n)

    return AnalysisResults(
        run_id=run_id,
        case_id=case_id,
        nodes=nodes,
        reactions=reactions,
        members=members,
        max_displacement=max_disp,
        max_node_id=max_id,
        equilibrium_error=0.0,
        warnings=[MOCK_WARNING],
        stale=False,
        solver_used="MOCK",
        auto_restrained_dofs={},
        total_member_weight=1.0e7,
        total_applied_gravity=1.0e7,
        options_used=dict(options or {}),
    )
