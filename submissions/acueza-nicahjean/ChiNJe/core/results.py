"""Shared results format for the Tokyo Tower solver.

Contract between the solver and the GUI/reporting layers.
No Qt imports here.

Internal units: N, m, Pa and radians.
Changes to this contract should be additive.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional


UNITS = "N,m,Pa"
MOCK_WARNING = "MOCK RESULTS, NOT A REAL ANALYSIS"


@dataclass
class NodeResult:
    node_id: int
    ux: float = 0.0
    uy: float = 0.0
    uz: float = 0.0
    rx: float = 0.0
    ry: float = 0.0
    rz: float = 0.0


@dataclass
class ReactionResult:
    node_id: int
    fx: float = 0.0
    fy: float = 0.0
    fz: float = 0.0
    mx: float = 0.0
    my: float = 0.0
    mz: float = 0.0


@dataclass
class MemberResult:
    member_id: int
    axial_i: float = 0.0
    axial_j: float = 0.0


@dataclass
class AnalysisResults:
    run_id: str
    case_id: str
    units: str = UNITS

    nodes: Dict[int, NodeResult] = field(default_factory=dict)
    reactions: Dict[int, ReactionResult] = field(default_factory=dict)
    members: Dict[int, MemberResult] = field(default_factory=dict)

    max_displacement: float = 0.0
    max_node_id: Optional[int] = None
    equilibrium_error: float = 0.0

    warnings: List[str] = field(default_factory=list)
    stale: bool = False

    # Solver identification and automatic rotational restraints.
    solver_used: str = ""
    auto_restrained_dofs: Dict[int, List[str]] = field(default_factory=dict)

    # LC1 load-accounting fields.
    total_member_weight: Optional[float] = None
    total_applied_gravity: Optional[float] = None
    options_used: Dict[str, float] = field(default_factory=dict)

    # Additive fields: preserve detailed frame results.
    # Each member contains local end actions at ends "i" and "j".
    member_end_actions: Dict[int, Dict[str, List[float]]] = field(
        default_factory=dict
    )
    member_types: Dict[int, str] = field(default_factory=dict)

    @property
    def is_mock(self) -> bool:
        return any("MOCK" in warning for warning in self.warnings)

    @property
    def load_check_error(self) -> Optional[float]:
        """Relative difference between applied gravity and member weight."""
        if self.total_member_weight and self.total_applied_gravity is not None:
            return abs(
                self.total_applied_gravity - self.total_member_weight
            ) / abs(self.total_member_weight)

        return None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "AnalysisResults":
        return cls(
            run_id=data["run_id"],
            case_id=data["case_id"],
            units=data.get("units", UNITS),

            nodes={
                int(key): NodeResult(**value)
                for key, value in data.get("nodes", {}).items()
            },
            reactions={
                int(key): ReactionResult(**value)
                for key, value in data.get("reactions", {}).items()
            },
            members={
                int(key): MemberResult(**value)
                for key, value in data.get("members", {}).items()
            },

            max_displacement=data.get("max_displacement", 0.0),
            max_node_id=data.get("max_node_id"),
            equilibrium_error=data.get("equilibrium_error", 0.0),

            warnings=list(data.get("warnings", [])),
            stale=bool(data.get("stale", False)),

            solver_used=data.get("solver_used", ""),
            auto_restrained_dofs={
                int(key): list(value)
                for key, value in data.get("auto_restrained_dofs", {}).items()
            },

            total_member_weight=data.get("total_member_weight"),
            total_applied_gravity=data.get("total_applied_gravity"),
            options_used=dict(data.get("options_used", {})),

            member_end_actions={
                int(member_id): {
                    str(end): [float(value) for value in actions]
                    for end, actions in ends.items()
                }
                for member_id, ends in data.get(
                    "member_end_actions", {}
                ).items()
            },
            member_types={
                int(key): str(value)
                for key, value in data.get("member_types", {}).items()
            },
        )

    def to_json(self, indent: Optional[int] = None) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, text: str) -> "AnalysisResults":
        return cls.from_dict(json.loads(text))