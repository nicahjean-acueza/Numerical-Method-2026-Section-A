"""Model data classes for the Tokyo Tower solver.

Internal units: N, m, Pa. Display units: kN, m, mm.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Node:
    node_id: int
    x: float
    y: float
    z: float
    geometry_status: str = "CONCEPTUAL_INTERPOLATION"

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "x": self.x,
            "y": self.y,
            "z": self.z,
            "geometry_status": self.geometry_status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Node:
        return cls(
            node_id=int(data["node_id"]),
            x=float(data["x"]),
            y=float(data["y"]),
            z=float(data["z"]),
            geometry_status=str(data.get("geometry_status", "CONCEPTUAL_INTERPOLATION")),
        )


@dataclass
class Member:
    member_id: int
    start_node: int
    end_node: int
    group: str
    section_id: str = "UNASSIGNED"
    material_id: str = "UNASSIGNED"

    def to_dict(self) -> dict:
        return {
            "member_id": self.member_id,
            "start_node": self.start_node,
            "end_node": self.end_node,
            "group": self.group,
            "section_id": self.section_id,
            "material_id": self.material_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Member:
        return cls(
            member_id=int(data["member_id"]),
            start_node=int(data["start_node"]),
            end_node=int(data["end_node"]),
            group=str(data["group"]),
            section_id=str(data.get("section_id", "UNASSIGNED")),
            material_id=str(data.get("material_id", "UNASSIGNED")),
        )


@dataclass
class Section:
    section_id: str
    description: str = ""
    outside_diameter: Optional[float] = None
    wall_thickness: Optional[float] = None
    area: Optional[float] = None

    # Legacy field retained for backward compatibility.
    moment_of_inertia: Optional[float] = None

    torsional_constant: Optional[float] = None
    notes: str = ""

    # New explicit local-axis second moments of area.
    moment_of_inertia_y: Optional[float] = None
    moment_of_inertia_z: Optional[float] = None

    def to_dict(self) -> dict:
        return {
            "section_id": self.section_id,
            "description": self.description,
            "outside_diameter": self.outside_diameter,
            "wall_thickness": self.wall_thickness,
            "area": self.area,
            "moment_of_inertia": self.moment_of_inertia,
            "torsional_constant": self.torsional_constant,
            "notes": self.notes,
            "moment_of_inertia_y": self.moment_of_inertia_y,
            "moment_of_inertia_z": self.moment_of_inertia_z,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Section":
        return cls(
            section_id=str(data.get("section_id", "UNASSIGNED")),
            description=str(data.get("description", "")),
            outside_diameter=(
                float(data["outside_diameter"])
                if data.get("outside_diameter") is not None else None
            ),
            wall_thickness=(
                float(data["wall_thickness"])
                if data.get("wall_thickness") is not None else None
            ),
            area=(
                float(data["area"])
                if data.get("area") is not None else None
            ),
            moment_of_inertia=(
                float(data["moment_of_inertia"])
                if data.get("moment_of_inertia") is not None else None
            ),
            torsional_constant=(
                float(data["torsional_constant"])
                if data.get("torsional_constant") is not None else None
            ),
            notes=str(data.get("notes", "")),
            moment_of_inertia_y=(
                float(data["moment_of_inertia_y"])
                if data.get("moment_of_inertia_y") is not None else None
            ),
            moment_of_inertia_z=(
                float(data["moment_of_inertia_z"])
                if data.get("moment_of_inertia_z") is not None else None
            ),
        )


@dataclass
class Material:
    material_id: str
    description: str = ""
    elastic_modulus: Optional[float] = None
    poissons_ratio: Optional[float] = None
    density: Optional[float] = None
    yield_strength: Optional[float] = None
    notes: str = ""

    def to_dict(self) -> dict:
        return {
            "material_id": self.material_id,
            "description": self.description,
            "elastic_modulus": self.elastic_modulus,
            "poissons_ratio": self.poissons_ratio,
            "density": self.density,
            "yield_strength": self.yield_strength,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Material:
        return cls(
            material_id=str(data.get("material_id", "UNASSIGNED")),
            description=str(data.get("description", "")),
            elastic_modulus=float(data["elastic_modulus"]) if data.get("elastic_modulus") is not None else None,
            poissons_ratio=float(data["poissons_ratio"]) if data.get("poissons_ratio") is not None else None,
            density=float(data["density"]) if data.get("density") is not None else None,
            yield_strength=float(data["yield_strength"]) if data.get("yield_strength") is not None else None,
            notes=str(data.get("notes", "")),
        )


@dataclass
class Support:
    node_id: int
    restraint: str = "TBD"
    status: str = "CONCEPTUAL_SUPPORT_LOCATION_ONLY"

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "restraint": self.restraint,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Support:
        return cls(
            node_id=int(data["node_id"]),
            restraint=str(data.get("restraint", "TBD")),
            status=str(data.get("status", "CONCEPTUAL_SUPPORT_LOCATION_ONLY")),
        )
@dataclass
class Model:
    name: str
    nodes: list = field(default_factory=list)
    members: list = field(default_factory=list)
    sections: list = field(default_factory=list)
    materials: list = field(default_factory=list)
    supports: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

    @property
    def node_ids(self):
        return {n.node_id for n in self.nodes}

    @property
    def num_nodes(self) -> int:
        return len(self.nodes)

    @property
    def num_members(self) -> int:
        return len(self.members)

    @property
    def num_supports(self) -> int:
        return len(self.supports)


    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "nodes": [n.to_dict() for n in self.nodes],
            "members": [m.to_dict() for m in self.members],
            "sections": [s.to_dict() for s in self.sections],
            "materials": [mat.to_dict() for mat in self.materials],
            "supports": [s.to_dict() for s in self.supports],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Model:
        model = cls(
            name=str(data.get("name", "Tokyo Tower")),
            nodes=[Node.from_dict(d) for d in data.get("nodes", [])],
            members=[Member.from_dict(d) for d in data.get("members", [])],
            sections=[Section.from_dict(d) for d in data.get("sections", [])],
            materials=[Material.from_dict(d) for d in data.get("materials", [])],
            supports=[Support.from_dict(d) for d in data.get("supports", [])],
            metadata=data.get("metadata", {}),
        )
        return model

    def save(self, path: str) -> None:
        import json
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, path: str) -> Model:
        import json
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)
