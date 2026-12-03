
"""Export real or mock analysis results to CSV and JSON.

Internal units: N, m, Pa and radians.
This module does not modify the model or AnalysisResults object.
"""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from core.results import AnalysisResults


def _safe_filename(value: str) -> str:
    """Convert an identifier into a safe filename component."""
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value))
    return cleaned.strip("._-") or "unknown"


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    """Write a CSV file, including headers when there are no records."""
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def export_analysis_results(
    results: AnalysisResults,
    output_directory: str | Path,
) -> dict[str, Path]:
    """Export an AnalysisResults instance to three CSV files and one JSON file.

    Returns:
        Dictionary containing the paths of the generated files:
        displacements, reactions, member_forces, and metadata.

    Raises:
        TypeError: If results is not an AnalysisResults instance.
        OSError: If the output directory or files cannot be created.
        ValueError: If the result data cannot be serialized as valid JSON.
    """
    if not isinstance(results, AnalysisResults):
        raise TypeError("results must be an AnalysisResults instance")

    output_dir = Path(output_directory)
    output_dir.mkdir(parents=True, exist_ok=True)

    run_id = _safe_filename(results.run_id)
    case_id = _safe_filename(results.case_id)
    prefix = f"analysis_{run_id}_{case_id}"

    paths = {
        "displacements": output_dir / f"{prefix}_displacements.csv",
        "reactions": output_dir / f"{prefix}_reactions.csv",
        "member_forces": output_dir / f"{prefix}_member_forces.csv",
        "metadata": output_dir / f"{prefix}_metadata.json",
    }

    common = {
        "run_id": results.run_id,
        "case_id": results.case_id,
        "units": results.units,
        "stale": results.stale,
        "is_mock": results.is_mock,
    }

    displacement_fields = [
        "run_id", "case_id", "units", "stale", "is_mock",
        "node_id", "ux", "uy", "uz", "rx", "ry", "rz",
    ]

    displacement_rows = [
        {
            **common,
            "node_id": node.node_id,
            "ux": node.ux,
            "uy": node.uy,
            "uz": node.uz,
            "rx": node.rx,
            "ry": node.ry,
            "rz": node.rz,
        }
        for _, node in sorted(results.nodes.items())
    ]

    _write_csv(
        paths["displacements"],
        displacement_fields,
        displacement_rows,
    )

    reaction_fields = [
        "run_id", "case_id", "units", "stale", "is_mock",
        "node_id", "fx", "fy", "fz", "mx", "my", "mz",
    ]

    reaction_rows = [
        {
            **common,
            "node_id": reaction.node_id,
            "fx": reaction.fx,
            "fy": reaction.fy,
            "fz": reaction.fz,
            "mx": reaction.mx,
            "my": reaction.my,
            "mz": reaction.mz,
        }
        for _, reaction in sorted(results.reactions.items())
    ]

    _write_csv(paths["reactions"], reaction_fields, reaction_rows)

    member_fields = [
        "run_id", "case_id", "units", "stale", "is_mock",
        "member_id", "axial_i", "axial_j",
    ]

    member_rows = [
        {
            **common,
            "member_id": member.member_id,
            "axial_i": member.axial_i,
            "axial_j": member.axial_j,
        }
        for _, member in sorted(results.members.items())
    ]

    _write_csv(paths["member_forces"], member_fields, member_rows)

    metadata = {
        "export_schema_version": 1,
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "is_mock": results.is_mock,
        "results": results.to_dict(),
    }

    paths["metadata"].write_text(
        json.dumps(
            metadata,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    return paths
