"""Import Tokyo Tower model from data/raw/tokyo_tower.

The importer never writes to data/raw/ -- that directory is read-only.
It reads CSV files (and will support xlsx via pandas in the future)."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

import pandas as pd

from core.model import Model, Node, Member, Support

DATA_DIR = Path(__file__).parent.parent / "data" / "raw" / "tokyo_tower"


def _read_csv_table(filename: str) -> list[dict]:
    """Read a CSV table into a list of dicts. Returns [] if file is missing."""
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [row for row in reader]


def _read_nodes() -> list[Node]:
    rows = _read_csv_table("nodes.csv")
    nodes = []
    for row in rows:
        nodes.append(Node(
            node_id=int(row["node_id"]),
            x=float(row["x_m"]),
            y=float(row["y_m"]),
            z=float(row["z_m"]),
            geometry_status=str(row.get("geometry_status", "CONCEPTUAL_INTERPOLATION")),
        ))
    return nodes


def _read_members() -> list[Member]:
    rows = _read_csv_table("members.csv")
    members = []
    for row in rows:
        members.append(Member(
            member_id=int(row["member_id"]),
            start_node=int(row["start_node"]),
            end_node=int(row["end_node"]),
            group=str(row["group"]),
            section_id=str(row.get("section_id", "UNASSIGNED")),
            material_id=str(row.get("material_id", "UNASSIGNED")),
        ))
    return members


def _read_supports() -> list[Support]:
    rows = _read_csv_table("supports.csv")
    supports = []
    for row in rows:
        supports.append(Support(
            node_id=int(row["node_id"]),
            restraint=str(row.get("restraint", "TBD")),
            status=str(row.get("status", "CONCEPTUAL_SUPPORT_LOCATION_ONLY")),
        ))
    return supports


def _read_visual_context() -> list[dict]:
    """Read visual_context.csv; does not create model entries (separate layer)."""
    return _read_csv_table("visual_context.csv")


def build_model() -> Model:
    """Build a Model from the data/raw/tokyo_tower directory."""
    nodes = _read_nodes()
    members = _read_members()
    supports = _read_supports()

    # Read visual context (documentation only; not part of FEM model)
    visual_context = _read_visual_context()

    # Read metadata
    metadata_path = DATA_DIR / "model_metadata.json"
    metadata = {}
    if metadata_path.exists():
        with open(metadata_path, encoding="utf-8") as f:
            metadata = json.load(f)

    return Model(
        name=metadata.get("name", "Tokyo Tower"),
        nodes=nodes,
        members=members,
        sections=[],  # UNASSIGNED -- decisions made later
        materials=[],  # UNASSIGNED -- decisions made later
        supports=supports,
        metadata=metadata,
    )
