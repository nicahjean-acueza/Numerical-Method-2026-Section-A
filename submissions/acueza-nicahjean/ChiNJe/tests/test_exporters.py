
import csv
import json

import pytest

from core.exporters import export_analysis_results
from core.results import (
    AnalysisResults,
    MemberResult,
    NodeResult,
    ReactionResult,
)


@pytest.fixture
def sample_results():
    return AnalysisResults(
        run_id="test-run-001",
        case_id="PORTAL_DEMO",
        solver_used="own_lu",
        nodes={
            1: NodeResult(node_id=1),
            2: NodeResult(
                node_id=2,
                ux=0.006,
                uz=0.000002,
                ry=0.001,
            ),
        },
        reactions={
            1: ReactionResult(
                node_id=1,
                fx=-10000.0,
                fz=-5000.0,
                my=-24000.0,
            ),
        },
        members={
            1: MemberResult(
                member_id=1,
                axial_i=5000.0,
                axial_j=5000.0,
            ),
        },
        member_end_actions={
            1: {
                "i": [1.0, 2.0, 3.0],
                "j": [4.0, 5.0, 6.0],
            },
        },
        member_types={1: "frame3d"},
    )


def test_export_creates_all_four_files(tmp_path, sample_results):
    paths = export_analysis_results(sample_results, tmp_path)

    assert set(paths) == {
        "displacements",
        "reactions",
        "member_forces",
        "metadata",
    }

    for path in paths.values():
        assert path.exists()
        assert path.stat().st_size > 0


def test_displacement_csv_contents(tmp_path, sample_results):
    paths = export_analysis_results(sample_results, tmp_path)

    with paths["displacements"].open(
        newline="", encoding="utf-8-sig"
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 2
    assert rows[1]["node_id"] == "2"
    assert float(rows[1]["ux"]) == pytest.approx(0.006)
    assert float(rows[1]["ry"]) == pytest.approx(0.001)
    assert rows[1]["units"] == "N,m,Pa"


def test_reaction_csv_contents(tmp_path, sample_results):
    paths = export_analysis_results(sample_results, tmp_path)

    with paths["reactions"].open(
        newline="", encoding="utf-8-sig"
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert float(rows[0]["fx"]) == pytest.approx(-10000.0)
    assert float(rows[0]["my"]) == pytest.approx(-24000.0)


def test_member_force_csv_contents(tmp_path, sample_results):
    paths = export_analysis_results(sample_results, tmp_path)

    with paths["member_forces"].open(
        newline="", encoding="utf-8-sig"
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["member_id"] == "1"
    assert float(rows[0]["axial_i"]) == pytest.approx(5000.0)
    assert float(rows[0]["axial_j"]) == pytest.approx(5000.0)


def test_metadata_preserves_complete_results(tmp_path, sample_results):
    paths = export_analysis_results(sample_results, tmp_path)

    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8"))
    results = metadata["results"]

    assert metadata["is_mock"] is False
    assert results["run_id"] == "test-run-001"
    assert results["case_id"] == "PORTAL_DEMO"
    assert results["solver_used"] == "own_lu"

    assert results["member_end_actions"]["1"]["i"] == [1.0, 2.0, 3.0]
    assert results["member_types"]["1"] == "frame3d"


def test_mock_and_stale_status_are_preserved(tmp_path, sample_results):
    sample_results.warnings.append("MOCK RESULTS, NOT A REAL ANALYSIS")
    sample_results.stale = True

    paths = export_analysis_results(sample_results, tmp_path)

    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8"))

    assert metadata["is_mock"] is True
    assert metadata["results"]["stale"] is True

    with paths["displacements"].open(
        newline="", encoding="utf-8-sig"
    ) as file:
        rows = list(csv.DictReader(file))

    assert rows[0]["is_mock"] == "True"
    assert rows[0]["stale"] == "True"


def test_empty_results_still_create_csv_headers(tmp_path):
    results = AnalysisResults(
        run_id="empty-run",
        case_id="EMPTY",
    )

    paths = export_analysis_results(results, tmp_path)

    for key in ("displacements", "reactions", "member_forces"):
        with paths[key].open(
            newline="", encoding="utf-8-sig"
        ) as file:
            rows = list(csv.DictReader(file))
            assert rows == []


def test_invalid_results_type_is_rejected(tmp_path):
    with pytest.raises(TypeError):
        export_analysis_results({}, tmp_path)


def test_repeated_export_uses_same_run_filenames(tmp_path, sample_results):
    first = export_analysis_results(sample_results, tmp_path)
    second = export_analysis_results(sample_results, tmp_path)

    assert first == second
