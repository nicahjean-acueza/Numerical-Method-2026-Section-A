
"""Pytest-qt smoke tests for the Tokyo Tower GUI.

Run with:
python -m pytest tests/test_gui.py -v --tb=short
"""

import sys
import os

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import pytest

from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtCore import Qt


# ============================================================
# GRAPHICS-FREE TEST VIEWPORT
# ============================================================

class StubViewport(QWidget):
    """Graphics-free viewport for GUI smoke tests."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.backend = "stub"
        self.backend_reason = ""
        self.calls = []

        self.node_count_value = 0
        self.member_count_value = 0
        self.current_model = None
        self.results = None
        self.camera_state = {"position": "tower-default"}
        self.camera_restore_count = 0
        self.result_view = "viewport"
        self.layer_visibility = {
            "nodes": True,
            "members": True,
            "node_displacements": False,
            "support_reactions": False,
            "member_axial_forces": False,
            "loads": False,
        }
        self.visualization_data = None

    def set_model(self, model):
        """Accept a model without initializing graphics."""
        self.calls.append("set_model")

        self.current_model = model
        self.node_count_value = len(model.nodes)
        self.member_count_value = len(model.members)

    def set_results(self, model, result):
        self.calls.append(("set_results", result.case_id))
        self.results = result
        self.current_model = model

    def set_layer_visibility(self, layer, visible):
        self.layer_visibility[layer] = bool(visible)

    def set_visualization_data(
        self,
        model,
        displacements=None,
        reactions=None,
        axial_forces=None,
        nodal_loads=None,
    ):
        self.visualization_data = {
            "model": model,
            "displacements": displacements,
            "reactions": reactions,
            "axial_forces": axial_forces,
            "nodal_loads": nodal_loads,
        }

    def capture_camera_state(self):
        return dict(self.camera_state)

    def restore_camera_state(self, state):
        self.camera_restore_count += 1
        self.camera_state = dict(state)

    def fit(self):
        self.calls.append("fit")

    def reset_view(self):
        self.calls.append("reset_view")

    def standard_view(self, name):
        self.calls.append(("standard_view", name))
        self.result_view = "viewport"


# ============================================================
# PYTEST FIXTURES
# ============================================================

@pytest.fixture(scope="function")
def app(qtbot):
    """Create a QApplication and return it."""
    app = QApplication.instance()

    if app is None:
        app = QApplication([])

    yield app


@pytest.fixture(scope="function")
def window(app, qtbot):
    """Create and show the main window with a graphics-free viewport."""

    from gui.main_window import TokyoTowerMainWindow

    win = TokyoTowerMainWindow(
        viewport_factory=lambda parent: StubViewport(parent)
    )

    qtbot.addWidget(win)
    win.show()

    return win


# ============================================================
# NODE TABLE TESTS
# ============================================================

class TestNodeTable:
    """Test the node table has 505 rows."""

    def test_node_table_row_count(self, window, qtbot):
        """The node table must show 505 rows (not 0 or error)."""

        from core.importer import build_model
        from gui.main_window import NodeTableModel

        model = build_model()

        node_model = NodeTableModel(
            model.nodes,
            parent=window
        )

        window.nodes_table.setModel(node_model)

        qtbot.wait(100)

        assert window.nodes_table.model() is not None, \
            "Node table must have a model"

        assert window.nodes_table.model().rowCount() == 505, \
            f"Expected 505 rows, got {window.nodes_table.model().rowCount()}"

    def test_node_table_headers(self, window, qtbot):
        """Node table headers must contain units."""

        from core.importer import build_model
        from gui.main_window import NodeTableModel

        model = build_model()

        node_model = NodeTableModel(
            model.nodes,
            parent=window
        )

        window.nodes_table.setModel(node_model)

        qtbot.wait(100)

        headers = [
            window.nodes_table.model().headerData(
                i,
                Qt.Orientation.Horizontal,
                Qt.ItemDataRole.DisplayRole
            )
            for i in range(node_model.columnCount())
        ]

        assert "X (m)" in headers, \
            f"Expected 'X (m)' in headers, got {headers}"

        assert "Y (m)" in headers, \
            f"Expected 'Y (m)' in headers, got {headers}"

        assert "Z (m)" in headers, \
            f"Expected 'Z (m)' in headers, got {headers}"


# ============================================================
# MEMBER TABLE TESTS
# ============================================================

class TestMemberTable:
    """Test the member table has 1941 rows."""

    def test_member_table_row_count(self, window, qtbot):
        """The member table must show 1941 rows (not 0 or error)."""

        from core.importer import build_model
        from gui.main_window import MemberTableModel

        model = build_model()

        member_model = MemberTableModel(
            model.members,
            parent=window
        )

        window.members_table.setModel(member_model)

        qtbot.wait(100)

        assert window.members_table.model() is not None, \
            "Member table must have a model"

        assert window.members_table.model().rowCount() == 1941, \
            f"Expected 1941 rows, got {window.members_table.model().rowCount()}"


# ============================================================
# STATUS LABEL TESTS
# ============================================================

class TestStatusLabel:
    """Test the status label does not show errors."""

    def test_status_label_no_error(self, window, qtbot):
        """Status label must not contain 'Error' after loading."""

        from core.importer import build_model
        from gui.main_window import NodeTableModel, MemberTableModel

        model = build_model()

        node_model = NodeTableModel(
            model.nodes,
            parent=window
        )

        member_model = MemberTableModel(
            model.members,
            parent=window
        )

        window.nodes_table.setModel(node_model)
        window.members_table.setModel(member_model)

        qtbot.wait(100)

        assert "Error" not in window.status_label.text(), \
            f"Status label contains error: {window.status_label.text()}"

    def test_status_label_shows_counts(self, window, qtbot):
        """Status label must show node/member counts."""

        window.load_model()

        qtbot.wait(100)

        text = window.status_label.text()

        assert "nodes" in text, \
            f"Status should show node counts, got: {text}"

        assert "members" in text, \
            f"Status should show member counts, got: {text}"

        assert window.viewport is not None
        assert window.viewport.backend == "stub"


class TestVisualizationLayers:
    def test_six_layer_controls_are_independent_and_show_hide_all(self, window):
        expected = {
            "nodes",
            "members",
            "node_displacements",
            "support_reactions",
            "member_axial_forces",
            "loads",
        }
        assert set(window.visualization_controls) == expected

        window.visualization_controls["nodes"].setChecked(False)
        assert not window._visualization_visibility["nodes"]
        assert window._visualization_visibility["members"]
        assert window.viewport.layer_visibility["nodes"] is False
        assert window.viewport.layer_visibility["members"] is True

        window.show_all_visualizations_button.click()
        assert all(
            checkbox.isChecked()
            for checkbox in window.visualization_controls.values()
        )

        window.hide_all_visualizations_button.click()
        assert not any(
            checkbox.isChecked()
            for checkbox in window.visualization_controls.values()
        )

    def test_mock_results_are_not_sent_to_engineering_layers(self, window):
        from core.api import analyze_mock

        result = analyze_mock(window.model, case_id="LC1")
        window._display_results(result)

        assert window.viewport.visualization_data["model"] is window.model
        assert window.viewport.visualization_data["displacements"] is None
        assert window.viewport.visualization_data["reactions"] is None
        assert window.viewport.visualization_data["axial_forces"] is None
        assert "MOCK" in window.visualization_status_label.text()

    def test_stale_results_are_not_sent_to_engineering_layers(self, window):
        from core.results import (
            AnalysisResults,
            MemberResult,
            NodeResult,
            ReactionResult,
        )

        model = window.model
        result = AnalysisResults(
            run_id="STALE-GUI-TEST",
            case_id="LC1",
            nodes={
                node.node_id: NodeResult(node.node_id)
                for node in model.nodes
            },
            reactions={
                support.node_id: ReactionResult(support.node_id)
                for support in model.supports
            },
            members={
                member.member_id: MemberResult(member.member_id)
                for member in model.members
            },
            stale=True,
        )

        window._display_results(result)

        assert window.viewport.visualization_data["displacements"] is None
        assert window.viewport.visualization_data["reactions"] is None
        assert window.viewport.visualization_data["axial_forces"] is None
        assert "STALE" in window.visualization_status_label.text()


def test_primary_action_text_has_white_on_dark_cyan_contrast(window):
    stylesheet = window.styleSheet()
    primary_rule = stylesheet.split(
        "QPushButton#primaryAction {",
        1,
    )[1].split("}", 1)[0]
    hover_rule = stylesheet.split(
        "QPushButton#primaryAction:hover {",
        1,
    )[1].split("}", 1)[0]

    assert "color: #FFFFFF;" in primary_rule
    assert "background-color: #007A99;" in primary_rule
    assert "border-color: #4CC9F0;" in primary_rule
    assert "background-color: #008EAE;" in hover_rule


def test_portal_load_result_status_and_active_model_text_are_white(window):
    assert "color: #FFFFFF;" in window.portal_load_label.styleSheet()
    assert "color: #FFFFFF;" in window.warnings_label.styleSheet()
    assert "color: #FFFFFF;" in window.model_info_label.styleSheet()


# ============================================================
# MODEL TABLE INSTANTIATION TESTS
# ============================================================

class TestModelTableInstantiation:
    """Test that table models instantiate correctly."""

    def test_node_table_model_instantiation(self):
        """NodeTableModel must instantiate without error."""

        from core.model import Node
        from gui.main_window import NodeTableModel

        nodes = [
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 1.0, 1.0, 1.0)
        ]

        model = NodeTableModel(nodes)

        assert model.rowCount() == 2
        assert model.columnCount() == 5

    def test_member_table_model_instantiation(self):
        """MemberTableModel must instantiate without error."""

        from core.model import Member
        from gui.main_window import MemberTableModel

        members = [
            Member(1, 1, 2, "LEG_RING"),
            Member(2, 2, 3, "MAIN_LEG")
        ]

        model = MemberTableModel(members)

        assert model.rowCount() == 2
        assert model.columnCount() == 6

# ============================================================
# ANALYSIS RESULTS TAB TESTS
# ============================================================

class TestAnalysisResultsTabs:
    """Test the structural analysis result tables."""

    def test_results_tab_row_counts(self, window):
        from core.api import analyze_mock

        result = analyze_mock(window.model)
        window._display_results(result)

        assert window.displacements_table.model().rowCount() == 505
        assert window.reactions_table.model().rowCount() == 16
        assert window.axial_forces_table.model().rowCount() == 1941

    def test_results_headers_include_units(self, window):
        from core.api import analyze_mock

        result = analyze_mock(window.model)
        window._display_results(result)

        displacement_headers = [
            window.displacements_table.model().headerData(
                i, Qt.Orientation.Horizontal
            )
            for i in range(
                window.displacements_table.model().columnCount()
            )
        ]

        reaction_headers = [
            window.reactions_table.model().headerData(
                i, Qt.Orientation.Horizontal
            )
            for i in range(
                window.reactions_table.model().columnCount()
            )
        ]

        axial_headers = [
            window.axial_forces_table.model().headerData(
                i, Qt.Orientation.Horizontal
            )
            for i in range(
                window.axial_forces_table.model().columnCount()
            )
        ]

        assert "UX (m)" in displacement_headers
        assert "RY (rad)" in displacement_headers
        assert "FX (N)" in reaction_headers
        assert "MX (N\u00b7m)" in reaction_headers
        assert "Axial Force at I (N)" in axial_headers

    def test_missing_result_record_displays_unavailable(self):
        from gui.main_window import ResultTableModel

        model = ResultTableModel(
            records={},
            headers=["Node ID", "UX (m)"],
            fields=["record_id", "ux"],
            expected_ids=[999],
        )

        assert model.rowCount() == 1
        assert model.data(model.index(0, 0)) == "999"
        assert model.data(model.index(0, 1)) == "Unavailable"

    def test_mock_demo_is_visibly_labeled(self, window):
        window.analyze_mock_demo()

        assert window.results is not None
        assert window.results.is_mock is True
        assert window.results.solver_used == "MOCK"
        assert window.result_banner.isVisible()
        assert window.result_banner.text() == (
            "MOCK RESULTS, NOT A REAL ANALYSIS. These demonstration "
            "values must not be used for structural design, "
            "verification, or certification."
        )
        banner_style = window.result_banner.styleSheet().upper()
        assert "#B4232D" in banner_style
        assert "#FFFFFF" in banner_style

    def test_failed_analysis_clears_previous_results(
        self, window, monkeypatch
    ):
        import gui.main_window as main_window_module
        from core.errors import AnalysisError

        # First populate the tables with explicit mock demo results.
        window.analyze_mock_demo()

        assert window.results is not None
        assert window.displacements_table.model() is not None

        # Simulate a real-analysis failure.
        def failed_analysis(*args, **kwargs):
            raise AnalysisError("Test analysis failure")

        monkeypatch.setattr(
            main_window_module,
            "analyze",
            failed_analysis,
        )

        window.analyze()

        assert window.results is None
        assert window.displacements_table.model() is None
        assert window.reactions_table.model() is None
        assert window.axial_forces_table.model() is None
        assert window.result_banner.isVisible()
        assert "ANALYSIS FAILED" in window.result_banner.text()
# ============================================================
# CONTROLLED PORTAL FRAME DEMO TESTS (TASK 4)
# ============================================================

class TestPortalFrameDemo:

    def test_switching_result_views_and_back_is_stable(self, window):
        window.run_portal_frame_demo()

        window.data_tabs.setCurrentWidget(window.displacements_table)
        assert window.data_tabs.currentWidget() is window.displacements_table
        assert window.results is not None

        window.data_tabs.setCurrentWidget(window.reactions_table)
        assert window.data_tabs.currentWidget() is window.reactions_table

        window.data_tabs.setCurrentWidget(window.axial_forces_table)
        assert window.data_tabs.currentWidget() is window.axial_forces_table
        assert window.results.case_id == "B3_DEMO_LATERAL"

        window.viewport.result_view = "viewport"
        assert window.viewport.result_view == "viewport"

    def test_previous_results_cleared_before_model_switch(self, window):
        window.run_portal_frame_demo()
        assert window.results is not None
        window.model_combo.setCurrentIndex(2)

        window.model_combo.setCurrentIndex(0)

        assert window.results is None
        assert window._result_model is None
        assert window.displacements_table.model() is None
        assert window.reactions_table.model() is None
        assert window.axial_forces_table.model() is None
        assert window.viewport.current_model is window.model
        assert window.model.num_nodes == 505

    def test_portal_failure_shows_synchronization_warning(
        self, window, monkeypatch
    ):
        def failed_set_model(model):
            raise RuntimeError("geometry sync failed")

        monkeypatch.setattr(window.viewport, "set_model", failed_set_model)

        window.run_portal_frame_demo()

        assert window.results is None
        assert window._result_model is None
        assert window.result_banner.isVisible()
        assert "SYNCHRONIZATION FAILED" in window.result_banner.text()
        assert "geometry sync failed" in window.warnings_label.text()

    def test_demo_loads_expected_model_and_result_rows(self, window):
        window.run_portal_frame_demo()

        assert window.results is not None
        assert window.results.case_id == "B3_DEMO_LATERAL"
        assert window.results.is_mock is False
        assert window.results.solver_used == "own_lu"

        assert window._result_model.num_nodes == 4
        assert window._result_model.num_members == 3
        assert window._result_model.num_supports == 2

        assert window.displacements_table.model().rowCount() == 4
        assert window.reactions_table.model().rowCount() == 2
        assert window.axial_forces_table.model().rowCount() == 3

    def test_demo_20kn_benchmark(self, window):
        window.portal_load_spin.setValue(20000.0)
        window.run_portal_frame_demo()

        assert window.results is not None
        assert window.results.is_mock is False
        assert window.results.solver_used == "own_lu"

        assert window.results.nodes[2].ux == pytest.approx(
            0.005337469768531836,
            rel=1e-6,
        )

        assert window.results.reactions[1].fx == pytest.approx(
            -10003.935950219724,
            rel=1e-6,
        )

        assert window.results.reactions[4].fx == pytest.approx(
            -9996.064049780523,
            rel=1e-6,
        )

        assert not window.result_banner.isVisible()

    def test_changing_load_updates_displacement(self, window):
        window.portal_load_spin.setValue(10000.0)
        window.run_portal_frame_demo()

        first_displacement = window.results.nodes[2].ux

        window.portal_load_spin.setValue(20000.0)
        window.run_portal_frame_demo()

        second_displacement = window.results.nodes[2].ux

        assert second_displacement != pytest.approx(first_displacement)
        assert second_displacement == pytest.approx(
            2.0 * first_displacement,
            rel=1e-6,
        )

    def test_changing_portal_load_marks_results_stale_and_hides_overlays(
        self, window
    ):
        window.run_portal_frame_demo()
        original_result = window.results

        assert original_result.stale is False
        assert window.viewport.visualization_data["displacements"] is not None

        window.portal_load_spin.setValue(10000.0)

        assert window.results is original_result
        assert window.results.stale is True
        assert "Stale: YES" in window.results_info_label.text()
        assert window.result_banner.isVisible()
        assert "STALE RESULTS" in window.result_banner.text()
        assert window.export_action.isEnabled()
        assert window.viewport.visualization_data["displacements"] is None
        assert window.viewport.visualization_data["reactions"] is None
        assert window.viewport.visualization_data["axial_forces"] is None

    def test_rerunning_portal_analysis_replaces_stale_results(self, window):
        window.run_portal_frame_demo()
        window.portal_load_spin.setValue(10000.0)

        stale_result = window.results
        assert stale_result.stale is True

        window.run_portal_frame_demo()

        assert window.results is not stale_result
        assert window.results.stale is False
        assert window.results.nodes[2].ux != stale_result.nodes[2].ux
        assert "Stale: NO" in window.results_info_label.text()
        assert window.result_banner.isHidden()
        assert window.viewport.visualization_data["displacements"] is not None

    def test_demo_replaces_active_model_and_viewport_geometry(self, window):
        original_model = window.model
        window.run_portal_frame_demo()

        assert window.model is not original_model
        assert window.model.num_nodes == 4
        assert window.viewport.current_model is window.model
        assert window.viewport.node_count_value == 4
        assert window.viewport.member_count_value == 3
        assert window._active_model_key == "portal"
        assert "Controlled Portal Frame Benchmark" in (
            window.model_info_label.text()
        )
        assert window._result_model.num_nodes == 4

    def test_demo_failure_clears_results_without_mock_fallback(
        self, window, monkeypatch
    ):
        import core.demo_models as demo_models

        window.run_portal_frame_demo()

        assert window.results is not None

        def failed_demo(*args, **kwargs):
            raise RuntimeError("Portal demo test failure")

        monkeypatch.setattr(
            demo_models,
            "run_portal_frame_demo",
            failed_demo,
        )

        window.run_portal_frame_demo()

        assert window.results is None
        assert window.displacements_table.model() is None
        assert window.reactions_table.model() is None
        assert window.axial_forces_table.model() is None
        assert window.result_banner.isVisible()
        assert "MOCK RESULTS" not in window.result_banner.text()


class TestTowerModelSelection:
    """Test switching between the original and educational Tower models."""

    def test_switching_back_restores_tower_geometry_and_camera(self, window):
        original_model = window._tower_model
        window.viewport.camera_state = {"position": "tower-custom"}

        window.model_combo.setCurrentIndex(2)
        window.run_portal_frame_demo()
        assert window.viewport.current_model is window.model
        assert window.viewport.node_count_value == 4

        window.model_combo.setCurrentIndex(0)

        assert window.model is original_model
        assert window.viewport.current_model is original_model
        assert window.viewport.node_count_value == 505
        assert window.viewport.member_count_value == 1941
        assert window.viewport.camera_restore_count >= 1
        assert window.viewport.camera_state == {
            "position": "tower-custom"
        }

    def test_selecting_educational_json_updates_model_information(self, window):
        window.model_combo.setCurrentIndex(1)

        assert window.model is not None
        assert window.model.num_nodes == 505
        assert window.model.num_members == 1941
        assert window.model.num_supports == 16

        assert window.model_source_format == "JSON"
        assert window.model_source_path.endswith(
            "models\\tower_educational.json"
        )
        assert "Geometry: conceptual, NOT AS-BUILT" in (
            window.model_info_label.text()
        )
        assert "ANALYSIS READINESS: BLOCKED" in (
            window.model_properties_label.text()
        )
        assert window.model_display_name == "Educational Tower (JSON)"
        assert len(window.model.sections) == 13
        assert len(window.model.materials) == 1
        assert "EDUCATIONAL ASSUMPTIONS" in (
            window.model_properties_label.text()
        )
        assert "not source-verified engineering data" in (
            window.model_properties_label.text()
        )
        assert "1941/1941" in window.model_properties_label.text()
        panel = window.model_properties_label.text()
        assert "Supports: 16 conceptual locations" in panel
        assert "ASSUMED_PINNED_UX_UY_UZ" in panel
        assert "NOT source-verified" in panel
        assert "D8 interim hold remains" in panel
        assert "no approved load basis" in panel
        assert "Identical to Original Tower" in panel
        assert "0 coordinate mismatches" in panel
        assert "0 connectivity mismatches" in panel
        assert "ANALYSIS READINESS: BLOCKED." in panel
        assert "NOT ANALYSIS READY" in window.model_combo.itemText(1)
        assert isinstance(window.model_warnings, list)

    def test_switching_back_restores_original_csv_model(self, window):
        window.model_combo.setCurrentIndex(1)
        assert window.model_source_format == "JSON"

        window.model_combo.setCurrentIndex(0)

        assert window.model_source_format == "CSV importer"
        assert window.model_display_name == "Original Tower (CSV)"
        assert window.model.num_nodes == 505
        assert window.model.num_members == 1941
        assert "Original Tower (CSV)" in window.model_info_label.text()
        assert "Section definitions: 0" in (
            window.model_properties_label.text()
        )
        assert "Material definitions: 0" in (
            window.model_properties_label.text()
        )
        assert "0/1941" in window.model_properties_label.text()
        assert "SOURCE DATA ONLY" in window.model_properties_label.text()
        panel = window.model_properties_label.text()
        assert "Supports: 16 conceptual locations" in panel
        assert "Restraints: TBD" in panel
        assert "NOT source-verified" in panel
        assert "D8 stability diagnostic UNSTABLE" in panel
        assert "no approved load basis" in panel
        assert "ANALYSIS READINESS: BLOCKED." in panel
        assert "NOT ANALYSIS READY" in window.model_combo.itemText(0)
        assert "data/raw/tokyo_tower" in (
            window.model_info_label.text()
        )

    def test_switching_models_clears_previous_results(self, window):
        window.analyze_mock_demo()
        assert window.results is not None

        window.model_combo.setCurrentIndex(1)

        assert window.results is None
        assert window._result_model is None
        assert window.displacements_table.model() is None
        assert window.reactions_table.model() is None
        assert window.axial_forces_table.model() is None
        assert "No analysis results" in window.results_info_label.text()

    def test_educational_model_remains_blocked_from_real_analysis(self, window):
        from core.api import analyze
        from core.errors import AnalysisReadinessError

        window.model_combo.setCurrentIndex(1)

        assert "NOT ANALYSIS READY" in (
            window.model.metadata["classification"]
        )
        metadata_before = dict(window.model.metadata)

        with pytest.raises(AnalysisReadinessError):
            analyze(window.model, case_id="LC1")

        assert "analysis_readiness" not in window.model.metadata
        assert "analysis_config" not in window.model.metadata
        assert window.model.metadata == metadata_before

        window.analyze_mock_demo()
        assert window.results is not None
        assert window.displacements_table.model() is not None
        window.analyze()

        assert window.results is None
        assert window._result_model is None
        assert window.displacements_table.model() is None
        assert window.reactions_table.model() is None
        assert window.axial_forces_table.model() is None
        assert window.result_banner.isVisible()
        assert window.result_banner.text() == (
            "ANALYSIS BLOCKED: Real analysis cannot proceed because "
            "this model is classified as NOT ANALYSIS READY."
        )
        assert "blocked" in window.results_info_label.text().lower()

    def test_original_model_is_blocked_from_real_analysis(self, window):
        from core.api import analyze
        from core.errors import AnalysisReadinessError

        assert window.model_source_format == "CSV importer"
        assert "NOT ANALYSIS READY" in (
            window.model.metadata["classification"]
        )

        with pytest.raises(AnalysisReadinessError):
            analyze(window.model, case_id="LC1")

        window.analyze_mock_demo()
        assert window.results is not None
        assert window.displacements_table.model() is not None
        window.analyze()

        assert window.results is None
        assert window._result_model is None
        assert window.displacements_table.model() is None
        assert window.reactions_table.model() is None
        assert window.axial_forces_table.model() is None
        assert window.result_banner.isVisible()
        assert window.result_banner.text() == (
            "ANALYSIS BLOCKED: Real analysis cannot proceed because "
            "this model is classified as NOT ANALYSIS READY."
        )
        assert "blocked" in window.results_info_label.text().lower()


class TestGeometryComparisonConditions:
    """Test that identical geometry is reported only when IDs and data match."""

    @staticmethod
    def make_model(node_ids=(1, 2), coordinates=None,
                   member_ids=(1,), connectivity=None):
        from types import SimpleNamespace

        if coordinates is None:
            coordinates = {
                node_id: (float(index), 0.0, 0.0)
                for index, node_id in enumerate(node_ids)
            }

        if connectivity is None:
            connectivity = {
                member_id: (1, 2)
                for member_id in member_ids
            }

        nodes = [
            SimpleNamespace(
                node_id=node_id,
                x=coordinates[node_id][0],
                y=coordinates[node_id][1],
                z=coordinates[node_id][2],
            )
            for node_id in node_ids
        ]

        members = [
            SimpleNamespace(
                member_id=member_id,
                start_node=connectivity[member_id][0],
                end_node=connectivity[member_id][1],
            )
            for member_id in member_ids
        ]

        return SimpleNamespace(nodes=nodes, members=members)

    def compare(self, model, reference):
        from gui.main_window import TokyoTowerMainWindow

        return TokyoTowerMainWindow._geometry_comparison_text(
            model,
            reference,
        )

    def test_matching_ids_and_geometry_report_identical(self):
        reference = self.make_model()
        model = self.make_model()

        text = self.compare(model, reference)

        assert "Identical to Original Tower" in text
        assert "0 coordinate mismatches" in text
        assert "0 connectivity mismatches" in text
        assert "Differences detected" not in text

    def test_coordinate_mismatch_does_not_report_identical(self):
        reference = self.make_model()
        model = self.make_model(
            coordinates={
                1: (0.0, 0.0, 0.0),
                2: (2.0, 0.0, 0.0),
            }
        )

        text = self.compare(model, reference)

        assert "Identical to Original Tower" not in text
        assert "1 coordinate mismatches" in text
        assert "Differences detected" in text

    def test_node_id_mismatch_does_not_report_identical(self):
        reference = self.make_model()
        model = self.make_model(node_ids=(1, 3))

        text = self.compare(model, reference)

        assert "Identical to Original Tower" not in text
        assert "Differences detected" in text
        assert "coordinate mismatches" in text

    def test_member_connectivity_mismatch_does_not_report_identical(self):
        reference = self.make_model()
        model = self.make_model(
            connectivity={
                1: (1, 3),
            }
        )

        text = self.compare(model, reference)

        assert "Identical to Original Tower" not in text
        assert "1 connectivity mismatches" in text
        assert "Differences detected" in text

    def test_member_id_mismatch_does_not_report_identical(self):
        reference = self.make_model()
        model = self.make_model(member_ids=(2,))

        text = self.compare(model, reference)

        assert "Identical to Original Tower" not in text
        assert "Differences detected" in text
        assert "connectivity mismatches" in text


class TestExportResults:

    def _mock_exporters(self, monkeypatch, module, calls, failing=None):
        for name in ("export_png", "export_dxf", "export_html", "export_pdf",
                     "export_analysis_results"):
            def fake(*args, _name=name, **kwargs):
                calls.append((_name, args, kwargs))
                if _name == failing:
                    raise OSError("simulated failure")
                if _name == "export_analysis_results":
                    from core.exporters import export_analysis_results
                    return export_analysis_results(*args, **kwargs)
                path = args[2] if _name in ("export_html", "export_pdf") else args[1]
                from pathlib import Path
                path = Path(path)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"test export")
                return path
            monkeypatch.setattr(module, name, fake)

    def test_export_action_tracks_displayed_results(self, window):
        assert not window.export_action.isEnabled()

        window.analyze_mock_demo()

        assert window.export_action.isEnabled()

        window._clear_results_after_failure("test clear")

        assert not window.export_action.isEnabled()

    def test_export_action_disables_if_result_model_is_missing(self, window):
        window.analyze_mock_demo()
        assert window.export_action.isEnabled()

        window._result_model = None
        window._update_export_action_state()

        assert not window.export_action.isEnabled()

    def test_export_blocked_without_results(self, window, monkeypatch):
        import gui.main_window as module

        warnings = []
        monkeypatch.setattr(module.QMessageBox, "warning",
                            lambda *args: warnings.append(args))
        window.export_results()
        assert warnings
        assert "no analysis result" in warnings[0][2].lower()

    def test_export_unavailable_without_result_model(self, window, monkeypatch):
        import gui.main_window as module

        window.analyze_mock_demo()
        window._result_model = None
        warnings = []
        monkeypatch.setattr(module.QMessageBox, "warning",
                            lambda *args: warnings.append(args))
        window.export_results()
        assert warnings
        assert "result model" in warnings[0][2].lower()

    def test_stale_export_requires_confirmation(self, window, monkeypatch, tmp_path):
        import gui.main_window as module

        window.analyze_mock_demo()
        window.results.stale = True
        prompts = []
        calls = []
        monkeypatch.setattr(module.QMessageBox, "question", lambda *args: (
            prompts.append(args) or module.QMessageBox.StandardButton.No))
        monkeypatch.setattr(module.QFileDialog, "getExistingDirectory",
                            lambda *args: str(tmp_path))
        self._mock_exporters(monkeypatch, module, calls)
        window.export_results()
        assert prompts and "stale" in prompts[0][2].lower()
        assert calls == []

    def test_mock_export_declined(self, window, monkeypatch, tmp_path):
        import gui.main_window as module

        window.analyze_mock_demo()
        questions = []
        exporter_calls = []

        monkeypatch.setattr(
            module.QMessageBox, "question",
            lambda *args: (
                questions.append(args)
                or module.QMessageBox.StandardButton.No
            ),
        )
        monkeypatch.setattr(
            module.QFileDialog, "getExistingDirectory",
            lambda *args: str(tmp_path),
        )
        self._mock_exporters(monkeypatch, module, exporter_calls)

        window.export_results()
        assert questions
        assert "MOCK" in questions[0][2]
        assert exporter_calls == []

    def test_all_eight_outputs_use_result_model(self, window, monkeypatch, tmp_path):
        import gui.main_window as module

        calls = []
        messages = []
        warnings = []
        window.run_portal_frame_demo()
        pairing_model = window._result_model
        window.model = object()
        prompts = []

        monkeypatch.setattr(
            module.QMessageBox, "question",
            lambda *args: (prompts.append(args) or module.QMessageBox.StandardButton.Yes),
        )
        monkeypatch.setattr(
            module.QFileDialog, "getExistingDirectory",
            lambda *args: str(tmp_path),
        )

        self._mock_exporters(monkeypatch, module, calls)
        monkeypatch.setattr(
            module.QMessageBox, "information",
            lambda *args: messages.append(args),
        )
        monkeypatch.setattr(
            module.QMessageBox, "warning",
            lambda *args: warnings.append(args),
        )

        window.export_results()
        assert len(calls) == 5
        assert calls[0][1][0] is pairing_model
        assert calls[1][1][0] is pairing_model
        assert calls[1][2]["results"] is window.results
        assert calls[2][1][0] is pairing_model
        assert calls[3][1][0] is pairing_model
        assert calls[4][1][0] is window.results
        assert window.results.case_id in calls[2][2]["title"]
        assert window.results.run_id in str(calls[0][1][1])
        assert len(messages) == 1
        assert messages[0][1] == "Export Complete"
        assert warnings == []
        import re
        safe = lambda value: re.sub(
            r"[^A-Za-z0-9_.-]+", "_", str(value)
        ).strip("._-") or "unknown"
        visual_stem = "_".join((
            safe(window._result_context)[:28],
            safe(window.results.case_id),
            safe(window.results.run_id),
        ))
        analysis_stem = (
            f"analysis_{safe(window.results.run_id)}_"
            f"{safe(window.results.case_id)}"
        )
        expected_filenames = {
            *(f"{visual_stem}.{extension}" for extension in (
                "png", "dxf", "html", "pdf"
            )),
            *(f"{analysis_stem}_{suffix}" for suffix in (
                "displacements.csv",
                "reactions.csv",
                "member_forces.csv",
                "metadata.json",
            )),
        }
        actual_filenames = {
            path.name for path in tmp_path.rglob("*") if path.is_file()
        }
        assert actual_filenames == expected_filenames
        assert all(filename in messages[0][2] for filename in expected_filenames)

    def test_overwrite_decline_prevents_export(self, window, monkeypatch, tmp_path):
        import gui.main_window as module
        window.run_portal_frame_demo()
        calls = []
        prompts = []
        def decline_overwrite(*args):
            prompts.append(args)
            return module.QMessageBox.StandardButton.No
        monkeypatch.setattr(module.QMessageBox, "question", decline_overwrite)
        monkeypatch.setattr(module.QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
        self._mock_exporters(monkeypatch, module, calls)
        # Predictable export directory and filename from context/case/run.
        import re
        safe = lambda value: re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value)).strip("._-") or "unknown"
        stem = "_".join((safe(window._result_context)[:28], safe(window.results.case_id), safe(window.results.run_id)))
        existing = tmp_path / f"{stem}.png"
        existing.touch()
        window.export_results()
        assert prompts and "Overwrite" in prompts[-1][1]
        assert calls == []

    def test_partial_failures_report_exact_outputs(self, window, monkeypatch, tmp_path):
        import gui.main_window as module
        window.analyze_mock_demo()
        calls, reports = [], []
        monkeypatch.setattr(module.QMessageBox, "question", lambda *args: module.QMessageBox.StandardButton.Yes)
        monkeypatch.setattr(module.QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
        self._mock_exporters(monkeypatch, module, calls, failing="export_pdf")
        monkeypatch.setattr(module.QMessageBox, "warning", lambda *args: reports.append(args))
        window.export_results()
        assert reports and "FAILED" in reports[0][2]
        assert "simulated failure" in reports[0][2]
        assert ".pdf" in reports[0][2]
        assert "SUCCESS" in reports[0][2]

    def test_partial_csv_json_export_reports_each_file(self, window, monkeypatch, tmp_path):
        import gui.main_window as module
        from core.exporters import export_analysis_results as real_export

        window.analyze_mock_demo()
        monkeypatch.setattr(module.QMessageBox, "question", lambda *args: module.QMessageBox.StandardButton.Yes)
        monkeypatch.setattr(module.QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
        calls = []
        reports = []
        self._mock_exporters(monkeypatch, module, calls)
        monkeypatch.setattr(module.QMessageBox, "warning", lambda *args: reports.append(args))

        def partial_analysis_export(results, output_directory):
            paths = real_export(results, output_directory)
            paths["member_forces"].unlink()
            paths["metadata"].unlink()
            raise OSError("simulated CSV/JSON failure")

        monkeypatch.setattr(module, "export_analysis_results", partial_analysis_export)
        window.export_results()

        assert reports
        report = reports[0][2]
        analysis_dir = tmp_path / "analysis_Tokyo_Tower_LC1_MOCK-RUN"
        assert f"SUCCESS — {analysis_dir / 'analysis_MOCK-RUN_LC1_displacements.csv'}" in report
        assert f"SUCCESS — {analysis_dir / 'analysis_MOCK-RUN_LC1_reactions.csv'}" in report
        assert f"FAILED — {analysis_dir / 'analysis_MOCK-RUN_LC1_member_forces.csv'}: simulated CSV/JSON failure" in report
        assert f"FAILED — {analysis_dir / 'analysis_MOCK-RUN_LC1_metadata.json'}: simulated CSV/JSON failure" in report

    @pytest.mark.parametrize(
        ("result_key", "unexpected_filename"),
        [
            ("displacements", "unexpected.csv"),
            ("metadata", "unexpected.json"),
        ],
    )
    def test_analysis_export_unexpected_path_is_reported_as_failure(
        self, window, monkeypatch, tmp_path, result_key, unexpected_filename
    ):
        import gui.main_window as module
        from core.exporters import export_analysis_results as real_export

        window.analyze_mock_demo()
        monkeypatch.setattr(
            module.QMessageBox, "question",
            lambda *args: module.QMessageBox.StandardButton.Yes,
        )
        monkeypatch.setattr(
            module.QFileDialog, "getExistingDirectory",
            lambda *args: str(tmp_path),
        )
        self._mock_exporters(monkeypatch, module, [])
        reports = []
        monkeypatch.setattr(
            module.QMessageBox, "warning", lambda *args: reports.append(args)
        )
        returned_paths = {}
        expected_paths = {}
        unexpected_path = tmp_path / unexpected_filename

        def unexpected_analysis_export(results, output_directory):
            returned_paths.update(real_export(results, output_directory))
            expected_paths[result_key] = returned_paths[result_key]
            unexpected_path.write_bytes(expected_paths[result_key].read_bytes())
            returned_paths[result_key] = unexpected_path
            return returned_paths

        monkeypatch.setattr(
            module, "export_analysis_results", unexpected_analysis_export
        )
        window.export_results()

        assert reports
        report = reports[0][2]
        expected_path = expected_paths[result_key]
        assert (
            f"FAILED — {expected_path}: exporter returned unexpected path "
            f"{unexpected_path}."
        ) in report
        assert f"SUCCESS — {unexpected_path}" not in report
        assert f"SUCCESS — {expected_path}" not in report
        assert "SUCCESS —" in report

    def test_analysis_export_malformed_csv_path_is_reported_as_failure(
        self, window, monkeypatch, tmp_path
    ):
        import gui.main_window as module
        from core.exporters import export_analysis_results as real_export

        window.analyze_mock_demo()
        monkeypatch.setattr(
            module.QMessageBox, "question",
            lambda *args: module.QMessageBox.StandardButton.Yes,
        )
        monkeypatch.setattr(
            module.QFileDialog, "getExistingDirectory",
            lambda *args: str(tmp_path),
        )
        self._mock_exporters(monkeypatch, module, [])
        reports = []
        monkeypatch.setattr(
            module.QMessageBox, "warning", lambda *args: reports.append(args)
        )
        returned_paths = {}

        def malformed_analysis_export(results, output_directory):
            returned_paths.update(real_export(results, output_directory))
            returned_paths["displacements"] = None
            return returned_paths

        monkeypatch.setattr(
            module, "export_analysis_results", malformed_analysis_export
        )
        window.export_results()

        assert reports
        report = reports[0][2]
        analysis_dir = tmp_path / "analysis_Tokyo_Tower_LC1_MOCK-RUN"
        expected_csv = analysis_dir / "analysis_MOCK-RUN_LC1_displacements.csv"
        assert (
            f"FAILED — {expected_csv}: exporter returned invalid path None:"
        ) in report
        assert f"SUCCESS — {expected_csv}" not in report
        assert f"SUCCESS — {analysis_dir / 'analysis_MOCK-RUN_LC1_reactions.csv'}" in report
        assert f"SUCCESS — {analysis_dir / 'analysis_MOCK-RUN_LC1_member_forces.csv'}" in report
        assert f"SUCCESS — {analysis_dir / 'analysis_MOCK-RUN_LC1_metadata.json'}" in report

    def test_successful_export_with_missing_csv_reports_returned_path(
        self, window, monkeypatch, tmp_path
    ):
        import gui.main_window as module
        from core.exporters import export_analysis_results as real_export

        window.analyze_mock_demo()
        monkeypatch.setattr(module.QMessageBox, "question", lambda *args: module.QMessageBox.StandardButton.Yes)
        monkeypatch.setattr(module.QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
        self._mock_exporters(monkeypatch, module, [])
        reports = []
        monkeypatch.setattr(module.QMessageBox, "warning", lambda *args: reports.append(args))
        returned_paths = {}

        def missing_csv(results, output_directory):
            returned_paths.update(real_export(results, output_directory))
            returned_paths["displacements"].unlink()
            return returned_paths

        monkeypatch.setattr(module, "export_analysis_results", missing_csv)
        window.export_results()

        assert reports
        report = reports[0][2]
        assert f"FAILED — {returned_paths['displacements']}: output is missing or incomplete" in report
        assert f"SUCCESS — {returned_paths['reactions']}" in report
        assert f"SUCCESS — {returned_paths['member_forces']}" in report
        assert f"SUCCESS — {returned_paths['metadata']}" in report

    def test_successful_export_with_incomplete_json_reports_failure(
        self, window, monkeypatch, tmp_path
    ):
        import gui.main_window as module
        from core.exporters import export_analysis_results as real_export

        window.analyze_mock_demo()
        monkeypatch.setattr(module.QMessageBox, "question", lambda *args: module.QMessageBox.StandardButton.Yes)
        monkeypatch.setattr(module.QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
        self._mock_exporters(monkeypatch, module, [])
        reports = []
        monkeypatch.setattr(module.QMessageBox, "warning", lambda *args: reports.append(args))
        returned_paths = {}

        def incomplete_json(results, output_directory):
            returned_paths.update(real_export(results, output_directory))
            returned_paths["metadata"].write_text("{ incomplete", encoding="utf-8")
            return returned_paths

        monkeypatch.setattr(module, "export_analysis_results", incomplete_json)
        window.export_results()

        assert reports
        report = reports[0][2]
        assert f"FAILED — {returned_paths['metadata']}: output is missing or incomplete" in report
        assert f"SUCCESS — {returned_paths['displacements']}" in report

    @pytest.mark.parametrize(
        ("output_name", "path_key", "field", "wrong_value"),
        [
            ("Displacements CSV", "displacements", "units", "wrong-units"),
            ("Displacements CSV", "displacements", "stale", "True"),
            ("Displacements CSV", "displacements", "is_mock", "False"),
            ("Reactions CSV", "reactions", "units", "wrong-units"),
            ("Reactions CSV", "reactions", "stale", "True"),
            ("Reactions CSV", "reactions", "is_mock", "False"),
            ("Member Forces CSV", "member_forces", "units", "wrong-units"),
            ("Member Forces CSV", "member_forces", "stale", "True"),
            ("Member Forces CSV", "member_forces", "is_mock", "False"),
        ],
    )
    def test_csv_validation_checks_units_and_status_flags(
        self, window, tmp_path, output_name, path_key, field, wrong_value
    ):
        import csv
        from core.exporters import export_analysis_results

        window.analyze_mock_demo()
        results = window.results
        paths = export_analysis_results(results, tmp_path)
        path = paths[path_key]
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            headers = reader.fieldnames
            rows = list(reader)
        rows[0][field] = wrong_value
        with path.open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

        assert not window._analysis_export_file_complete(
            output_name, path, results
        )

    @pytest.mark.parametrize(
        ("path_key", "output_name", "field"),
        [
            ("displacements", "Displacements CSV", "ux"),
            ("reactions", "Reactions CSV", "fx"),
            ("member_forces", "Member Forces CSV", "axial_i"),
        ],
    )
    @pytest.mark.parametrize(
        "invalid_value", ["", "not-a-number", "NaN", "inf", "-Infinity"]
    )
    def test_csv_validation_rejects_invalid_numerical_values(
        self, window, tmp_path, path_key, output_name, field, invalid_value
    ):
        import csv
        from core.exporters import export_analysis_results

        window.analyze_mock_demo()
        results = window.results
        path = export_analysis_results(results, tmp_path)[path_key]
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            headers = reader.fieldnames
            rows = list(reader)
        rows[0][field] = invalid_value
        with path.open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

        assert not window._analysis_export_file_complete(
            output_name, path, results
        )

    @pytest.mark.parametrize(
        ("path_key", "output_name", "record_id_field"),
        [
            ("displacements", "Displacements CSV", "node_id"),
            ("reactions", "Reactions CSV", "node_id"),
            ("member_forces", "Member Forces CSV", "member_id"),
        ],
    )
    @pytest.mark.parametrize("mutation", ["incorrect", "duplicate"])
    def test_csv_validation_rejects_incorrect_or_duplicate_record_ids(
        self, window, tmp_path, path_key, output_name, record_id_field,
        mutation
    ):
        import csv
        from core.exporters import export_analysis_results

        window.analyze_mock_demo()
        results = window.results
        path = export_analysis_results(results, tmp_path)[path_key]
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            headers = reader.fieldnames
            rows = list(reader)
        if mutation == "incorrect":
            rows[0][record_id_field] = "not-a-result-id"
        else:
            assert len(rows) > 1
            rows[1][record_id_field] = rows[0][record_id_field]
        with path.open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

        assert not window._analysis_export_file_complete(
            output_name, path, results
        )

    def test_export_exception_does_not_claim_preexisting_files(
        self, window, monkeypatch, tmp_path
    ):
        import gui.main_window as module
        from core.exporters import export_analysis_results as real_export

        window.analyze_mock_demo()
        analysis_dir = tmp_path / "analysis_Tokyo_Tower_LC1_MOCK-RUN"
        paths = real_export(window.results, analysis_dir)
        prompts, reports, calls = [], [], []
        monkeypatch.setattr(
            module.QMessageBox, "question",
            lambda *args: (prompts.append(args)
                           or module.QMessageBox.StandardButton.Yes),
        )
        monkeypatch.setattr(
            module.QFileDialog, "getExistingDirectory",
            lambda *args: str(tmp_path),
        )
        monkeypatch.setattr(
            module.QMessageBox, "warning", lambda *args: reports.append(args)
        )
        self._mock_exporters(
            monkeypatch, module, calls, failing="export_analysis_results"
        )

        window.export_results()

        assert any("Overwrite" in prompt[1] for prompt in prompts)
        report = reports[0][2]
        for key in ("displacements", "reactions", "member_forces", "metadata"):
            assert f"FAILED — {paths[key]}: simulated failure" in report
            assert f"SUCCESS — {paths[key]}" not in report

    def test_visual_exports_without_files_are_reported_as_failures(
        self, window, monkeypatch, tmp_path
    ):
        import gui.main_window as module

        window.run_portal_frame_demo()
        reports = []
        monkeypatch.setattr(
            module.QFileDialog, "getExistingDirectory",
            lambda *args: str(tmp_path),
        )
        monkeypatch.setattr(
            module.QMessageBox, "warning", lambda *args: reports.append(args)
        )
        monkeypatch.setattr(
            module.QMessageBox, "information", lambda *args: pytest.fail(
                "missing visual files must not produce overall success"
            ),
        )
        monkeypatch.setattr(module, "export_png", lambda model, path, **kwargs: path)
        monkeypatch.setattr(
            module, "export_dxf", lambda model, path, **kwargs: path
        )
        monkeypatch.setattr(module, "export_html", lambda model, results, path, **kwargs: path)
        monkeypatch.setattr(module, "export_pdf", lambda model, results, path, **kwargs: path)

        window.export_results()

        report = reports[0][2]
        for extension in (".png", ".dxf", ".html", ".pdf"):
            failed_line = next(
                line for line in report.splitlines()
                if "FAILED" in line and f"{extension}:" in line
            )
            assert "missing, empty, or not a file" in failed_line

    def test_visual_export_unexpected_path_is_reported_as_failure(
        self, window, monkeypatch, tmp_path
    ):
        import gui.main_window as module

        window.run_portal_frame_demo()
        reports = []
        calls = []
        self._mock_exporters(monkeypatch, module, calls)
        monkeypatch.setattr(
            module.QFileDialog, "getExistingDirectory",
            lambda *args: str(tmp_path),
        )
        monkeypatch.setattr(
            module.QMessageBox, "warning", lambda *args: reports.append(args)
        )
        unexpected = tmp_path / "unexpected.png"

        def unexpected_png(model, path, **kwargs):
            unexpected.write_bytes(b"valid but unexpected")
            return unexpected

        monkeypatch.setattr(module, "export_png", unexpected_png)
        window.export_results()

        report = reports[0][2]
        assert "FAILED —" in report
        assert str(unexpected) in report
        assert "exporter returned unexpected path" in report
        assert "SUCCESS —" in report

    @pytest.mark.parametrize(
        ("location", "field", "wrong_value"),
        [
            ("results", "run_id", "wrong-run"),
            ("results", "case_id", "wrong-case"),
            ("results", "units", "wrong-units"),
            ("results", "stale", True),
            ("metadata", "is_mock", False),
        ],
    )
    def test_valid_json_with_incorrect_metadata_is_rejected(
        self, window, tmp_path, location, field, wrong_value
    ):
        import json
        from core.exporters import export_analysis_results

        window.analyze_mock_demo()
        results = window.results
        path = export_analysis_results(results, tmp_path)["metadata"]
        metadata = json.loads(path.read_text(encoding="utf-8"))
        target = metadata if location == "metadata" else metadata["results"]
        target[field] = wrong_value
        path.write_text(json.dumps(metadata), encoding="utf-8")

        assert not window._analysis_export_file_complete(
            "Metadata JSON", path, results
        )

    def test_valid_json_missing_required_result_field_is_rejected(
        self, window, tmp_path
    ):
        import json
        from core.exporters import export_analysis_results

        window.analyze_mock_demo()
        results = window.results
        path = export_analysis_results(results, tmp_path)["metadata"]
        metadata = json.loads(path.read_text(encoding="utf-8"))
        del metadata["results"]["equilibrium_error"]
        path.write_text(json.dumps(metadata), encoding="utf-8")

        assert not window._analysis_export_file_complete(
            "Metadata JSON", path, results
        )

    @pytest.mark.parametrize(
        ("record_group", "field"),
        [
            ("results", "max_displacement"),
            ("nodes", "ux"),
            ("reactions", "fx"),
            ("members", "axial_i"),
        ],
    )
    @pytest.mark.parametrize(
        "invalid_value", ["not-a-number", float("nan"), float("inf")]
    )
    def test_valid_json_with_invalid_numerical_result_is_rejected(
        self, window, tmp_path, record_group, field, invalid_value
    ):
        import json
        from core.exporters import export_analysis_results

        window.analyze_mock_demo()
        results = window.results
        path = export_analysis_results(results, tmp_path)["metadata"]
        metadata = json.loads(path.read_text(encoding="utf-8"))
        payload = metadata["results"]
        if record_group == "results":
            payload[field] = invalid_value
        else:
            record_id = str(next(iter(getattr(results, record_group))))
            payload[record_group][record_id][field] = invalid_value
        path.write_text(json.dumps(metadata), encoding="utf-8")

        assert not window._analysis_export_file_complete(
            "Metadata JSON", path, results
        )

