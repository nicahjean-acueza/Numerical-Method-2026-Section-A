
"""Main GUI window for the Tokyo Tower Solver.

Displays the imported tower model, 3D viewport, and analysis results.
"""

from __future__ import annotations

import os
import sys
import csv
import json
import math
from pathlib import Path
import re

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QTableView,
    QAbstractItemView,
    QSplitter,
    QTabWidget,
    QDoubleSpinBox,
    QGroupBox,
    QCheckBox,
    QScrollArea,
    QFrame,
    QFileDialog,
    QMessageBox,
)
from PyQt6.QtCore import Qt, QAbstractTableModel

from core.api import analyze, analyze_mock
from core.errors import AnalysisReadinessError
from core.exporters import export_analysis_results
from core.exporters_extra import (
    export_dxf, export_html, export_pdf, export_png,
)


class NodeTableModel(QAbstractTableModel):
    """Table model for displaying nodes."""

    def __init__(self, nodes, parent=None):
        super().__init__(parent)
        self.nodes = nodes
        self.headers = [
            "Node ID",
            "X (m)",
            "Y (m)",
            "Z (m)",
            "Geometry Status",
        ]

    def rowCount(self, parent=None):
        return len(self.nodes)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None

        node = self.nodes[index.row()]
        col = index.column()

        if col == 0:
            return str(node.node_id)
        elif col == 1:
            return f"{node.x:.3f}"
        elif col == 2:
            return f"{node.y:.3f}"
        elif col == 3:
            return f"{node.z:.3f}"
        elif col == 4:
            return node.geometry_status

        return None

    def headerData(
        self,
        section,
        orientation,
        role=Qt.ItemDataRole.DisplayRole,
    ):
        if role != Qt.ItemDataRole.DisplayRole:
            return None

        if (
            orientation == Qt.Orientation.Horizontal
            and section < len(self.headers)
        ):
            return self.headers[section]

        return None


class MemberTableModel(QAbstractTableModel):
    """Table model for displaying members."""

    def __init__(self, members, parent=None):
        super().__init__(parent)
        self.members = members
        self.headers = [
            "Member ID",
            "Start Node",
            "End Node",
            "Group",
            "Section",
            "Material",
        ]

    def rowCount(self, parent=None):
        return len(self.members)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None

        member = self.members[index.row()]
        col = index.column()

        if col == 0:
            return str(member.member_id)
        elif col == 1:
            return str(member.start_node)
        elif col == 2:
            return str(member.end_node)
        elif col == 3:
            return member.group
        elif col == 4:
            return member.section_id
        elif col == 5:
            return member.material_id

        return None

    def headerData(
        self,
        section,
        orientation,
        role=Qt.ItemDataRole.DisplayRole,
    ):
        if role != Qt.ItemDataRole.DisplayRole:
            return None

        if (
            orientation == Qt.Orientation.Horizontal
            and section < len(self.headers)
        ):
            return self.headers[section]

        return None


class ResultTableModel(QAbstractTableModel):
    """Reusable table model for structural analysis results."""

    def __init__(
        self,
        records,
        headers,
        fields,
        expected_ids=None,
        parent=None,
    ):
        super().__init__(parent)

        self.records = records or {}
        self.headers = headers
        self.fields = fields

        if expected_ids is None:
            expected_ids = self.records.keys()

        self.record_ids = sorted(expected_ids)

    def rowCount(self, parent=None):
        return len(self.record_ids)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None

        record_id = self.record_ids[index.row()]
        field = self.fields[index.column()]
        record = self.records.get(record_id)

        if field == "record_id":
            return str(record_id)

        if record is None:
            return "Unavailable"

        value = getattr(record, field, None)

        if value is None:
            return "Unavailable"

        if isinstance(value, float):
            return f"{value:.6g}"

        return str(value)

    def headerData(
        self,
        section,
        orientation,
        role=Qt.ItemDataRole.DisplayRole,
    ):
        if role != Qt.ItemDataRole.DisplayRole:
            return None

        if (
            orientation == Qt.Orientation.Horizontal
            and section < len(self.headers)
        ):
            return self.headers[section]

        return None


class TokyoTowerMainWindow(QMainWindow):
    """Main window with model tables, 3D viewport, and result tabs."""

    def __init__(self, viewport_factory=None):
        super().__init__()

        self.setWindowTitle("ChiNJe — Structural Analysis Workspace")
        self.setMinimumSize(1100, 700)

        file_menu = self.menuBar().addMenu("File")
        self.export_action = file_menu.addAction("Export Results...")
        self.export_action.triggered.connect(self.export_results)
        self.export_action.setEnabled(False)

        self.model = None
        self.results = None
        self.viewport = None
        self._viewport_factory = viewport_factory
        self._result_model = None
        self._result_context = "Tokyo Tower"
        self._active_model_key = None
        self._active_model_name = None
        self._tower_model = None
        self._tower_viewport_state = None
        self._portal_viewport_state = None
        self._portal_model = None
        self._synchronization_warning = None
        self._viewport_model_synchronized = False
        self._visualization_visibility = {
            "nodes": True,
            "members": True,
            "node_displacements": False,
            "support_reactions": False,
            "member_axial_forces": False,
            "loads": False,
        }
        self._visualization_loads = None
        self._visualization_render_error = None

        # Model source information is kept in the GUI.
        self.model_source_path = None
        self.model_source_format = None
        self.model_warnings = []
        self.model_display_name = None

        central_widget = QWidget()
        central_widget.setObjectName("centralWidget")
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(14, 12, 14, 10)
        main_layout.setSpacing(12)

        header = QFrame()
        header.setObjectName("appHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 12, 18, 12)
        header_layout.setSpacing(14)

        brand_layout = QVBoxLayout()
        brand_layout.setSpacing(1)
        brand_label = QLabel("ChiNJe")
        brand_label.setObjectName("brandName")
        brand_descriptor = QLabel("STRUCTURAL ANALYSIS WORKSPACE")
        brand_descriptor.setObjectName("brandDescriptor")
        brand_layout.addWidget(brand_label)
        brand_layout.addWidget(brand_descriptor)
        header_layout.addLayout(brand_layout)
        header_layout.addStretch()

        self.header_model_label = QLabel("MODEL  |  Loading…")
        self.header_model_label.setObjectName("headerModel")
        header_layout.addWidget(self.header_model_label)
        main_layout.addWidget(header)

        workspace_splitter = QSplitter(Qt.Orientation.Horizontal)
        workspace_splitter.setChildrenCollapsible(False)

        control_scroll = QScrollArea()
        control_scroll.setObjectName("controlScroll")
        control_scroll.setMinimumWidth(300)
        control_scroll.setWidgetResizable(True)
        control_scroll.setFrameShape(QFrame.Shape.NoFrame)
        control_panel = QWidget()
        control_panel.setObjectName("controlPanel")
        control_layout = QVBoxLayout(control_panel)
        control_layout.setContentsMargins(2, 2, 10, 2)
        control_layout.setSpacing(10)

        model_group = QGroupBox("MODEL")
        model_layout = QVBoxLayout(model_group)
        model_layout.setSpacing(7)
        model_layout.addWidget(QLabel("Active model"))

        self.model_combo = QComboBox()
        self.model_combo.addItem(
            "Original Tower (CSV) - NOT ANALYSIS READY",
            userData="csv",
        )
        self.model_combo.addItem(
            "Educational Tower (JSON) - NOT ANALYSIS READY",
            userData="tower_educational.json",
        )
        self.model_combo.addItem(
            "Controlled Portal Frame Benchmark",
            userData="portal",
        )
        self.model_combo.currentIndexChanged.connect(
            lambda _index: self.load_model()
        )

        model_layout.addWidget(self.model_combo)
        self.counts_label = QLabel(
            "Nodes: --   Members: --   Supports: --"
        )
        self.counts_label.setObjectName("countsLabel")
        model_layout.addWidget(self.counts_label)

        self.model_info_label = QLabel(
            "Model information: No model loaded."
        )
        self.model_info_label.setWordWrap(True)
        self.model_info_label.setObjectName("secondaryInfo")
        self.model_info_label.setStyleSheet("color: #FFFFFF;")
        model_layout.addWidget(self.model_info_label)

        self.model_properties_label = QLabel(
            "Properties and analysis readiness: No model loaded."
        )
        self.model_properties_label.setWordWrap(True)
        self.model_properties_label.setStyleSheet(
            "padding: 8px; border: 1px solid #71393c; "
            "border-radius: 5px; background-color: #2a2026; "
            "color: #f0d7d9; font-weight: bold;"
        )
        model_layout.addWidget(self.model_properties_label)

        self.model_warnings_label = QLabel("")
        self.model_warnings_label.setWordWrap(True)
        self.model_warnings_label.setStyleSheet(
            "color: #f2c879; font-weight: bold;"
        )
        model_layout.addWidget(self.model_warnings_label)
        control_layout.addWidget(model_group)

        visualization_group = QGroupBox("VIEW LAYERS")
        visualization_layout = QVBoxLayout(visualization_group)
        visualization_layout.setSpacing(5)
        self.visualization_controls = {}
        visualization_labels = (
            ("nodes", "Nodes"),
            ("members", "Members"),
            ("node_displacements", "Node Displacements"),
            ("support_reactions", "Support Reactions"),
            ("member_axial_forces", "Member Axial Forces"),
            ("loads", "Loads"),
        )
        for layer, label in visualization_labels:
            checkbox = QCheckBox(label)
            checkbox.setObjectName(f"visualization_{layer}")
            checkbox.setChecked(
                self._visualization_visibility[layer]
            )
            checkbox.toggled.connect(
                lambda visible, layer=layer:
                    self._set_visualization_visibility(layer, visible)
            )
            self.visualization_controls[layer] = checkbox
            visualization_layout.addWidget(checkbox)

        visibility_buttons = QHBoxLayout()
        self.show_all_visualizations_button = QPushButton("Show All")
        self.show_all_visualizations_button.setObjectName("viewAction")
        self.show_all_visualizations_button.clicked.connect(
            lambda: self._set_all_visualization_visibility(True)
        )
        self.hide_all_visualizations_button = QPushButton("Hide All")
        self.hide_all_visualizations_button.setObjectName("viewAction")
        self.hide_all_visualizations_button.clicked.connect(
            lambda: self._set_all_visualization_visibility(False)
        )
        visibility_buttons.addWidget(self.show_all_visualizations_button)
        visibility_buttons.addWidget(self.hide_all_visualizations_button)
        visualization_layout.addLayout(visibility_buttons)

        self.visualization_status_label = QLabel(
            "Visualization data unavailable until a model is loaded."
        )
        self.visualization_status_label.setWordWrap(True)
        self.visualization_status_label.setObjectName("secondaryInfo")
        visualization_layout.addWidget(self.visualization_status_label)

        self.visualization_legend_label = QLabel(
            "Nodes: point markers. Members: existing member-group colors."
        )
        self.visualization_legend_label.setWordWrap(True)
        self.visualization_legend_label.setObjectName("secondaryInfo")
        visualization_layout.addWidget(self.visualization_legend_label)
        control_layout.addWidget(visualization_group)

        analysis_group = QGroupBox("ANALYSIS")
        analysis_layout = QVBoxLayout(analysis_group)
        analysis_layout.setSpacing(7)
        reload_button = QPushButton("Reload Model")
        reload_button.setObjectName("secondaryAction")
        reload_button.clicked.connect(self.load_model)
        analysis_layout.addWidget(reload_button)

        analyze_button = QPushButton("Analyze")
        analyze_button.setObjectName("primaryAction")
        analyze_button.setToolTip(
            "Run real structural analysis. Does not use mock fallback."
        )
        analyze_button.clicked.connect(self.analyze)
        analysis_layout.addWidget(analyze_button)

        mock_button = QPushButton("Run MOCK Demo")
        mock_button.setObjectName("mockAction")
        mock_button.setToolTip(
            "Run demonstration results only. Not real structural analysis."
        )
        mock_button.clicked.connect(self.analyze_mock_demo)
        analysis_layout.addWidget(mock_button)

        self.demo_info_label = QLabel(
            "Portal Frame Demo: Not run. The demo runs separately and "
            "does not replace the Tokyo Tower model or viewport."
        )
        self.demo_info_label.setWordWrap(True)
        self.demo_info_label.setObjectName("secondaryInfo")
        analysis_layout.addWidget(self.demo_info_label)

        portal_load_layout = QHBoxLayout()
        self.portal_load_label = QLabel("Portal lateral load (N)")
        self.portal_load_label.setStyleSheet("color: #FFFFFF;")
        portal_load_layout.addWidget(self.portal_load_label)
        self.portal_load_spin = QDoubleSpinBox()
        self.portal_load_spin.setRange(-1000000000.0, 1000000000.0)
        self.portal_load_spin.setDecimals(2)
        self.portal_load_spin.setSingleStep(1000.0)
        self.portal_load_spin.setValue(20000.0)
        self.portal_load_spin.setToolTip(
            "Horizontal nodal load applied at node 2 of the controlled "
            "portal-frame benchmark."
        )
        self.portal_load_spin.valueChanged.connect(
            self._portal_load_value_changed
        )
        portal_load_layout.addWidget(self.portal_load_spin)
        analysis_layout.addLayout(portal_load_layout)

        self.portal_demo_button = QPushButton("Run Portal Frame Demo")
        self.portal_demo_button.setObjectName("secondaryAction")
        self.portal_demo_button.setToolTip(
            "Run the separate controlled portal-frame benchmark with the "
            "real solver. Does not modify the Tokyo Tower model."
        )
        self.portal_demo_button.clicked.connect(
            self.run_portal_frame_demo
        )
        analysis_layout.addWidget(self.portal_demo_button)
        control_layout.addWidget(analysis_group)

        status_group = QGroupBox("RESULT STATUS")
        status_layout = QVBoxLayout(status_group)
        self.results_info_label = QLabel(
            "Results: No analysis results available."
        )
        self.results_info_label.setWordWrap(True)
        self.results_info_label.setObjectName("secondaryInfo")
        status_layout.addWidget(self.results_info_label)

        self.warnings_label = QLabel("")
        self.warnings_label.setWordWrap(True)
        self.warnings_label.setStyleSheet("color: #FFFFFF;")
        status_layout.addWidget(self.warnings_label)
        control_layout.addWidget(status_group)
        control_layout.addStretch()

        control_scroll.setWidget(control_panel)
        workspace_splitter.addWidget(control_scroll)

        workspace = QWidget()
        workspace.setObjectName("workspace")
        workspace.setMinimumWidth(700)
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(8)

        viewport_toolbar = QHBoxLayout()
        viewport_title = QLabel("3D MODEL VIEW")
        viewport_title.setObjectName("sectionTitle")
        viewport_toolbar.addWidget(viewport_title)
        viewport_toolbar.addStretch()
        fit_button = QPushButton("Fit")
        fit_button.setObjectName("viewAction")
        fit_button.clicked.connect(self.fit)
        viewport_toolbar.addWidget(fit_button)

        reset_button = QPushButton("Reset View")
        reset_button.setObjectName("viewAction")
        reset_button.clicked.connect(self.reset_view)
        viewport_toolbar.addWidget(reset_button)

        self.view_combo = QComboBox()
        self.view_combo.setObjectName("viewSelector")
        self.view_combo.addItems([
            "front",
            "back",
            "left",
            "right",
            "top",
            "bottom",
            "isometric",
        ])
        self.view_combo.currentTextChanged.connect(self.standard_view)
        viewport_toolbar.addWidget(self.view_combo)
        workspace_layout.addLayout(viewport_toolbar)

        self.viewport_host = QWidget()
        self.viewport_host.setObjectName("viewportHost")
        self.viewport_layout = QVBoxLayout(self.viewport_host)
        self.viewport_layout.setContentsMargins(0, 0, 0, 0)

        self.data_tabs = QTabWidget()

        self.nodes_table = self._create_table()
        self.members_table = self._create_table()
        self.displacements_table = self._create_table()
        self.reactions_table = self._create_table()
        self.axial_forces_table = self._create_table()

        self.data_tabs.addTab(self.nodes_table, "Nodes")
        self.data_tabs.addTab(self.members_table, "Members")
        self.data_tabs.addTab(
            self.displacements_table,
            "Node Displacements",
        )
        self.data_tabs.addTab(
            self.reactions_table,
            "Support Reactions",
        )
        self.data_tabs.addTab(
            self.axial_forces_table,
            "Member Axial Forces",
        )

        self.result_banner = QLabel("")
        self.result_banner.setWordWrap(True)
        self.result_banner.setObjectName("resultBanner")
        self.result_banner.setStyleSheet(
            "background-color: #B4232D; color: #FFFFFF; "
            "border: 1px solid #F97066; border-radius: 5px; "
            "font-weight: bold; padding: 9px;"
        )
        self.result_banner.hide()

        results_splitter = QSplitter(Qt.Orientation.Vertical)
        results_splitter.setChildrenCollapsible(False)
        results_splitter.addWidget(self.viewport_host)
        results_splitter.addWidget(self.data_tabs)
        results_splitter.setStretchFactor(0, 3)
        results_splitter.setStretchFactor(1, 2)
        results_splitter.setSizes([330, 220])
        workspace_layout.addWidget(self.result_banner)
        workspace_layout.addWidget(results_splitter, 1)

        workspace_splitter.addWidget(workspace)
        workspace_splitter.setStretchFactor(0, 0)
        workspace_splitter.setStretchFactor(1, 1)
        workspace_splitter.setSizes([320, 740])
        main_layout.addWidget(workspace_splitter, 1)

        self.status_label = QLabel("Status: Waiting for model")
        self.status_label.setObjectName("statusLabel")
        main_layout.addWidget(self.status_label)

        self.setStyleSheet("""
            QMainWindow, QWidget#centralWidget {
                background-color: #121820;
                color: #EDF5FA;
                font-family: "Segoe UI";
                font-size: 10pt;
            }
            QMenuBar {
                color: #C4D0DC;
                background-color: #121820;
                padding: 3px;
            }
            QMenuBar::item:selected {
                color: #FFFFFF;
                background-color: #263546;
            }
            QMenu {
                color: #EDF5FA;
                background-color: #1B2430;
                border: 1px solid #344558;
            }
            QMenu::item:selected {
                background-color: #24536A;
            }
            QFrame#appHeader {
                background-color: #1B2430;
                border: 1px solid #2D3A49;
                border-radius: 9px;
            }
            QLabel#brandName {
                color: #4CC9F0;
                font-size: 23pt;
                font-weight: 700;
            }
            QLabel#brandDescriptor {
                color: #9FB1C2;
                font-size: 8pt;
                font-weight: 600;
                letter-spacing: 1px;
            }
            QLabel#headerModel {
                color: #EDF5FA;
                background-color: #202C3A;
                border: 1px solid #344558;
                border-radius: 6px;
                padding: 8px 12px;
                font-weight: 600;
            }
            QGroupBox {
                color: #9FB1C2;
                background-color: #1B2430;
                border: 1px solid #2D3A49;
                border-radius: 7px;
                margin-top: 11px;
                padding: 10px 9px 9px 9px;
                font-weight: 700;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLabel#countsLabel {
                color: #4CC9F0;
                font-weight: 700;
            }
            QLabel#secondaryInfo {
                color: #C4D0DC;
            }
            QLabel#sectionTitle {
                color: #EDF5FA;
                font-size: 11pt;
                font-weight: 700;
            }
            QLabel#statusLabel {
                color: #9FB1C2;
                font-size: 9pt;
                padding-top: 2px;
            }
            QPushButton {
                color: #EDF5FA;
                background-color: #263546;
                border: 1px solid #3B5064;
                border-radius: 5px;
                padding: 7px 10px;
                min-height: 20px;
            }
            QPushButton:hover {
                background-color: #31465B;
                border-color: #4CC9F0;
            }
            QPushButton:pressed {
                background-color: #1A2937;
            }
            QPushButton#primaryAction {
                color: #FFFFFF;
                background-color: #007A99;
                border-color: #4CC9F0;
                font-weight: 700;
            }
            QPushButton#primaryAction:hover {
                background-color: #008EAE;
            }
            QPushButton#mockAction {
                color: #FFE8E8;
                background-color: #54272D;
                border-color: #A34A55;
                font-weight: 700;
            }
            QPushButton#mockAction:hover {
                background-color: #6A3038;
            }
            QCheckBox {
                color: #DCE7F0;
                spacing: 7px;
                padding: 3px 1px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
            QCheckBox::indicator:unchecked {
                background-color: #141D27;
                border: 1px solid #53677A;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                background-color: #4CC9F0;
                border: 1px solid #4CC9F0;
                border-radius: 3px;
            }
            QComboBox, QDoubleSpinBox {
                color: #EDF5FA;
                background-color: #141D27;
                border: 1px solid #3B5064;
                border-radius: 4px;
                padding: 5px 7px;
                min-height: 20px;
            }
            QComboBox QAbstractItemView {
                color: #EDF5FA;
                background-color: #1B2430;
                selection-background-color: #24536A;
            }
            QTabWidget::pane {
                background-color: #1B2430;
                border: 1px solid #2D3A49;
                border-radius: 4px;
            }
            QTabBar::tab {
                color: #9FB1C2;
                background-color: #18212B;
                border: 1px solid #2D3A49;
                padding: 7px 11px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                color: #EDF5FA;
                background-color: #263546;
                border-bottom-color: #4CC9F0;
            }
            QTableView {
                color: #DCE7F0;
                background-color: #141D27;
                alternate-background-color: #19232E;
                gridline-color: #2D3A49;
                selection-background-color: #24536A;
                selection-color: #FFFFFF;
                border: none;
            }
            QHeaderView::section {
                color: #C5D3DF;
                background-color: #202C3A;
                border: none;
                border-right: 1px solid #2D3A49;
                border-bottom: 1px solid #2D3A49;
                padding: 6px;
                font-weight: 600;
            }
            QScrollArea, QWidget#controlPanel {
                background-color: #121820;
                border: none;
            }
            QSplitter::handle {
                background-color: #263546;
            }
            QSplitter::handle:hover {
                background-color: #4CC9F0;
            }
        """)

        self.load_model()


    def _set_visualization_visibility(self, layer, visible):
        self._visualization_visibility[layer] = bool(visible)
        if self.viewport is not None:
            set_visibility = getattr(
                self.viewport,
                "set_layer_visibility",
                None,
            )
            if set_visibility is not None:
                try:
                    set_visibility(layer, bool(visible))
                except Exception as exc:
                    self._visualization_render_error = str(exc)
        self._update_visualization_controls()

    def _set_all_visualization_visibility(self, visible):
        for checkbox in self.visualization_controls.values():
            checkbox.setChecked(bool(visible))

    @staticmethod
    def _record_value(record, field):
        if isinstance(record, dict):
            return record.get(field)
        return getattr(record, field, None)

    def _records_have_fields(self, records, ids, fields):
        if not isinstance(records, dict) or not ids:
            return False
        if not set(ids).issubset(records):
            return False
        for record_id in ids:
            record = records[record_id]
            for field in fields:
                value = self._record_value(record, field)
                if value is None:
                    return False
                try:
                    if not math.isfinite(float(value)):
                        return False
                except (TypeError, ValueError):
                    return False
        return True

    def _base_result_unavailable_reason(self):
        if self.results is None or self._result_model is None:
            return "No analysis results are available."
        if self._result_model is not self.model:
            return "Results do not match the active model."
        if getattr(self.results, "is_mock", False):
            return "MOCK results are excluded from engineering overlays."
        if getattr(self.results, "stale", False):
            return "STALE results are excluded from visualization."
        return None

    def _visualization_layer_availability(self):
        availability = {}
        backend_available = (
            self.viewport is not None
            and getattr(self.viewport, "backend", None) != "unavailable"
            and getattr(
                self.viewport,
                "set_layer_visibility",
                None,
            ) is not None
            and getattr(
                self.viewport,
                "set_visualization_data",
                None,
            ) is not None
        )
        if self.model is None:
            return {
                layer: (False, "No model is loaded.")
                for layer in self.visualization_controls
            }
        if not backend_available:
            return {
                layer: (
                    False,
                    "3D viewport is unavailable or lacks layer support.",
                )
                for layer in self.visualization_controls
            }

        if not self._viewport_model_synchronized:
            availability["nodes"] = (
                False,
                "Model node geometry is not synchronized with the viewport.",
            )
            availability["members"] = (
                False,
                "Model member geometry is not synchronized with the viewport.",
            )
        else:
            availability["nodes"] = (
                True,
                "Model node coordinates available.",
            )
            availability["members"] = (
                True,
                "Model member connectivity and group data available.",
            )

        reason = self._base_result_unavailable_reason()
        if reason is None:
            node_ids = [node.node_id for node in self.model.nodes]
            support_ids = [support.node_id for support in self.model.supports]
            member_ids = [member.member_id for member in self.model.members]

            displacement_fields = ("ux", "uy", "uz")
            reactions_fields = ("fx", "fy", "fz", "mx", "my", "mz")
            axial_fields = ("axial_i", "axial_j")

            displacement_ok = self._records_have_fields(
                self.results.nodes,
                node_ids,
                displacement_fields,
            )
            reaction_ok = self._records_have_fields(
                self.results.reactions,
                support_ids,
                reactions_fields,
            )
            axial_ok = self._records_have_fields(
                self.results.members,
                member_ids,
                axial_fields,
            )
            if axial_ok:
                axial_ok = all(
                    float(self._record_value(
                        self.results.members[member_id],
                        "axial_i",
                    )) == float(self._record_value(
                        self.results.members[member_id],
                        "axial_j",
                    ))
                    for member_id in member_ids
                )
            availability["node_displacements"] = (
                displacement_ok,
                "Complete finite displacement results available."
                if displacement_ok
                else "Displacement records are incomplete or invalid.",
            )
            availability["support_reactions"] = (
                reaction_ok,
                "Complete finite support reaction results available."
                if reaction_ok
                else "Support reaction records are incomplete or invalid.",
            )
            availability["member_axial_forces"] = (
                axial_ok,
                "Finite axial results available; positive=tension, "
                "negative=compression."
                if axial_ok
                else "Axial records are incomplete, invalid, or have "
                "unequal end values; no force diagram is inferred.",
            )
        else:
            for layer in (
                "node_displacements",
                "support_reactions",
                "member_axial_forces",
            ):
                availability[layer] = (False, reason)

        loads_available = (
            self._active_model_key == "portal"
            and isinstance(self._visualization_loads, dict)
            and bool(self._visualization_loads)
        )
        availability["loads"] = (
            loads_available,
            "Configured portal benchmark nodal force input available. "
            "Nodal moments, "
            "distributed member loads, and self-weight vectors are "
            "unavailable."
            if loads_available
            else "Applied loads are unavailable for this model/run.",
        )
        return availability

    def _sync_visualization_data(self):
        if self.viewport is None or self.model is None:
            self._update_visualization_controls()
            return
        setter = getattr(
            self.viewport,
            "set_visualization_data",
            None,
        )
        if setter is None:
            self._update_visualization_controls()
            return

        availability = self._visualization_layer_availability()
        try:
            setter(
                self.model,
                displacements=(
                    self.results.nodes
                    if availability["node_displacements"][0]
                    else None
                ),
                reactions=(
                    {
                        support_id: self.results.reactions[support_id]
                        for support_id in (
                            support.node_id for support in self.model.supports
                        )
                    }
                    if availability["support_reactions"][0]
                    else None
                ),
                axial_forces=(
                    self.results.members
                    if availability["member_axial_forces"][0]
                    else None
                ),
                nodal_loads=(
                    self._visualization_loads
                    if availability["loads"][0]
                    else None
                ),
            )
            self._visualization_render_error = None
        except Exception as exc:
            self._visualization_render_error = str(exc)
        self._update_visualization_controls()

    def _portal_load_value_changed(self, value):
        if self._active_model_key != "portal":
            return
        from core.demo_models import portal_frame_demo_loads

        self._visualization_loads = portal_frame_demo_loads(float(value))
        if (
            self.results is not None
            and self._result_model is self.model
        ):
            self.results.stale = True
            self.results_info_label.setText(
                f"Results: {self._result_context} | "
                f"Case {self.results.case_id} | "
                f"Solver: {self.results.solver_used or 'Unavailable'} | "
                f"Units: {self.results.units} | Stale: YES"
            )
            if not self.results.is_mock:
                self.result_banner.setText(
                    "STALE RESULTS: These results may not reflect "
                    "the current model inputs."
                )
                self.result_banner.show()
        self._sync_visualization_data()

    def _update_visualization_controls(self):
        if not hasattr(self, "visualization_controls"):
            return
        availability = self._visualization_layer_availability()
        status_lines = []
        for layer, checkbox in self.visualization_controls.items():
            available, reason = availability[layer]
            state = "Available" if available else "Unavailable"
            checkbox.setToolTip(f"{state}: {reason}")
            status_lines.append(
                f"{checkbox.text()}: {state} — {reason}"
            )
        self.visualization_status_label.setText(
            "\n".join(status_lines)
            + (
                f"\nVisualization rendering error: "
                f"{self._visualization_render_error}"
                if self._visualization_render_error
                else ""
            )
        )
        self._update_visualization_legend(availability)

    def _update_visualization_legend(self, availability):
        legend_lines = []
        for layer, description in (
            ("nodes", "Node markers"),
            ("members", "Member group colors"),
        ):
            if self._visualization_visibility[layer]:
                legend_lines.append(f"{description}: visible")

        if (
            self._visualization_visibility["node_displacements"]
            and availability["node_displacements"][0]
        ):
            displacements = self.results.nodes
            maximum = max(
                math.sqrt(
                    sum(
                        float(self._record_value(displacements[node_id], field)) ** 2
                        for field in ("ux", "uy", "uz")
                    )
                )
                for node_id in (
                    node.node_id for node in self.model.nodes
                )
            )
            diagonal = math.sqrt(
                sum(
                    (
                        max(getattr(node, axis) for node in self.model.nodes)
                        - min(getattr(node, axis) for node in self.model.nodes)
                    ) ** 2
                    for axis in ("x", "y", "z")
                )
            )
            scale = 0.12 * diagonal / maximum if maximum else 1.0
            legend_lines.append(
                f"Displacements: cyan deformed shape; max "
                f"{maximum:.6g} m; display scale {scale:.4g}× "
                "(visual only)."
            )

        if (
            self._visualization_visibility["support_reactions"]
            and availability["support_reactions"][0]
        ):
            force_max = max(
                math.sqrt(sum(
                    float(self._record_value(
                        self.results.reactions[node_id], field
                    )) ** 2
                    for field in ("fx", "fy", "fz")
                ))
                for node_id in (
                    support.node_id for support in self.model.supports
                )
            )
            moment_max = max(
                math.sqrt(sum(
                    float(self._record_value(
                        self.results.reactions[node_id], field
                    )) ** 2
                    for field in ("mx", "my", "mz")
                ))
                for node_id in (
                    support.node_id for support in self.model.supports
                )
            )
            legend_lines.append(
                f"Support reactions: amber force arrows, max "
                f"{force_max / 1000.0:.6g} kN; moment arcs, max "
                f"{moment_max / 1000.0:.6g} kN·m. Glyph sizes are "
                "display-scaled."
            )

        if (
            self._visualization_visibility["member_axial_forces"]
            and availability["member_axial_forces"][0]
        ):
            values = [
                float(self._record_value(
                    self.results.members[member.member_id],
                    "axial_i",
                ))
                for member in self.model.members
            ]
            maximum = max((abs(value) for value in values), default=0.0)
            legend_lines.append(
                f"Axial force: cyan = tension (+), coral = compression "
                "(-), gray = exact zero; max "
                f"{maximum / 1000.0:.6g} kN. No along-member variation "
                "is inferred."
            )

        if (
            self._visualization_visibility["loads"]
            and availability["loads"][0]
        ):
            force_max = max(
                math.sqrt(sum(
                    float(record.get(field, 0.0)) ** 2
                    for field in ("ux", "uy", "uz")
                ))
                for record in self._visualization_loads.values()
            )
            moment_max = max(
                math.sqrt(sum(
                    float(record.get(field, 0.0)) ** 2
                    for field in ("rx", "ry", "rz")
                ))
                for record in self._visualization_loads.values()
            )
            legend_lines.append(
                f"Configured portal load input: green arrows, max "
                f"{force_max / 1000.0:.6g} kN; moment arcs, max "
                f"{moment_max / 1000.0:.6g} kN·m. Distributed loads "
                "and self-weight vectors unavailable."
            )

        self.visualization_legend_label.setText(
            "\n".join(legend_lines)
            if legend_lines
            else "Turn on an available layer to show its contextual legend."
        )

    def export_results(self):
        """Export current results after validating their model and status."""

        if self.results is None or self._result_model is None:
            QMessageBox.warning(
                self, "Export Unavailable",
                "There is no analysis result or result model available to "
                "export. Run an analysis first.",
            )
            return

        if self.results.stale:
            answer = QMessageBox.question(
                self, "Confirm Stale Results Export",
                "These results are stale and may not match the current "
                "model. Export them anyway? Stale status will be shown in "
                "the exported filenames and reports.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        if self.results.is_mock:
            answer = QMessageBox.question(
                self,
                "Confirm MOCK Export",
                "These are MOCK Demo results, NOT real structural analysis. "
                "They must not be used for structural design, verification, "
                "or certification.\n\nDo you explicitly want to export them?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        out_dir = QFileDialog.getExistingDirectory(
            self, "Choose Export Folder", str(Path.cwd())
        )
        if not out_dir:
            return

        results = self.results
        model = self._result_model
        safe = lambda value: re.sub(
            r"[^A-Za-z0-9_.-]+", "_", str(value)
        ).strip("._-") or "unknown"
        stale_tag = "_STALE" if results.stale else ""
        stem = "_".join((
            safe(self._result_context)[:28],
            safe(results.case_id),
            safe(results.run_id),
        )) + stale_tag
        title = (
            f"{self._result_context} — Case {results.case_id} — "
            f"Run {results.run_id}{' — STALE RESULTS' if results.stale else ''}"
        )
        output_dir = Path(out_dir)
        analysis_stem = "_".join(
            safe(value)[:12].strip("._-") or "unknown"
            for value in (self._result_context, results.case_id, results.run_id)
        )
        analysis_dir = output_dir / f"analysis_{analysis_stem}{stale_tag}"
        targets = {
            "PNG": output_dir / f"{stem}.png",
            "DXF": output_dir / f"{stem}.dxf",
            "HTML": output_dir / f"{stem}.html",
            "PDF": output_dir / f"{stem}.pdf",
            "Displacements CSV": analysis_dir / f"analysis_{safe(results.run_id)}_{safe(results.case_id)}_displacements.csv",
            "Reactions CSV": analysis_dir / f"analysis_{safe(results.run_id)}_{safe(results.case_id)}_reactions.csv",
            "Member Forces CSV": analysis_dir / f"analysis_{safe(results.run_id)}_{safe(results.case_id)}_member_forces.csv",
            "Metadata JSON": analysis_dir / f"analysis_{safe(results.run_id)}_{safe(results.case_id)}_metadata.json",
        }
        existing = [str(path) for path in targets.values() if path.exists()]
        if existing:
            answer = QMessageBox.question(
                self, "Confirm Overwrite",
                "These export files already exist. Overwrite them?\n\n" +
                "\n".join(existing),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        exporters = [
            ("PNG", lambda: export_png(model, targets["PNG"], results=results)),
            ("DXF", lambda: export_dxf(model, targets["DXF"], results=results)),
            ("HTML", lambda: export_html(model, results, targets["HTML"], title=title)),
            ("PDF", lambda: export_pdf(model, results, targets["PDF"], title=title)),
            ("Analysis CSV/JSON", lambda: export_analysis_results(results, analysis_dir)),
        ]
        analysis_output_names = (
            ("displacements", "Displacements CSV"),
            ("reactions", "Reactions CSV"),
            ("member_forces", "Member Forces CSV"),
            ("metadata", "Metadata JSON"),
        )
        analysis_before = {
            output_name: self._export_file_state(targets[output_name])
            for _, output_name in analysis_output_names
        }
        lines = []
        failures = []
        for name, exporter in exporters:
            try:
                produced = exporter()
                if name == "Analysis CSV/JSON":
                    result_paths = produced if isinstance(produced, dict) else {}
                    for result_key, output_name in analysis_output_names:
                        if result_key not in result_paths:
                            path = targets[output_name]
                            message = (
                                f"FAILED — {path}: exporter did not return "
                                "this output path."
                            )
                            lines.append(message)
                            failures.append(message)
                            continue
                        expected_path = targets[output_name]
                        returned_path = result_paths[result_key]
                        try:
                            path = Path(returned_path)
                            returned_resolved = path.resolve()
                            expected_resolved = expected_path.resolve()
                        except (
                            TypeError, ValueError, OSError, RuntimeError
                        ) as exc:
                            message = (
                                f"FAILED — {expected_path}: exporter returned "
                                f"invalid path {returned_path!r}: {exc}"
                            )
                            lines.append(message)
                            failures.append(message)
                            continue
                        if returned_resolved != expected_resolved:
                            message = (
                                f"FAILED — {expected_path}: exporter returned "
                                f"unexpected path {path}."
                            )
                            lines.append(message)
                            failures.append(message)
                            continue
                        if self._analysis_export_file_complete(
                            output_name, path, results
                        ):
                            lines.append(f"SUCCESS — {path}")
                        else:
                            message = (
                                f"FAILED — {path}: output is missing or "
                                "incomplete after export."
                            )
                            lines.append(message)
                            failures.append(message)
                else:
                    expected_path = targets[name]
                    error = self._visual_export_file_error(
                        expected_path, produced
                    )
                    if error is None:
                        lines.append(f"SUCCESS — {expected_path}")
                    else:
                        message = f"FAILED — {expected_path}: {error}"
                        lines.append(message)
                        failures.append(message)
            except Exception as exc:
                if name == "Analysis CSV/JSON":
                    for _, output_name in analysis_output_names:
                        path = targets[output_name]
                        complete = self._analysis_export_file_complete(
                            output_name, path, results
                        )
                        changed = (
                            self._export_file_state(path)
                            != analysis_before[output_name]
                        )
                        if complete and changed:
                            lines.append(f"SUCCESS — {path}")
                        else:
                            message = f"FAILED — {path}: {exc}"
                            lines.append(message)
                            failures.append(message)
                else:
                    path = targets[name]
                    message = f"FAILED — {path}: {exc}"
                    lines.append(message)
                    failures.append(message)

        summary = "Export results:\n\n" + "\n".join(lines)
        if failures:
            QMessageBox.warning(self, "Export Partially Failed", summary)
            self.status_label.setText(
                f"Export completed with {len(failures)} failed output(s)."
            )
        else:
            QMessageBox.information(self, "Export Complete", summary)
            self.status_label.setText("Export completed: 8 outputs.")

    @staticmethod
    def _export_file_state(path):
        """Return a lightweight state marker for a file before export."""

        try:
            stat = path.stat()
            if not path.is_file():
                return ("not-file", stat.st_size, stat.st_mtime_ns)
            return (stat.st_size, stat.st_mtime_ns)
        except OSError:
            return None

    @staticmethod
    def _visual_export_file_error(expected_path, produced_path):
        """Describe whether a visual exporter produced its confirmed file."""

        try:
            returned_path = Path(produced_path)
        except (TypeError, ValueError):
            return "exporter did not return a valid path"
        if returned_path.resolve() != expected_path.resolve():
            return f"exporter returned unexpected path {returned_path}"
        if not returned_path.is_file() or returned_path.stat().st_size == 0:
            return "output is missing, empty, or not a file"
        return None

    @staticmethod
    def _analysis_export_file_complete(output_name, path, results):
        """Check whether a file left by a failed analysis export is complete."""

        try:
            if not path.is_file() or path.stat().st_size == 0:
                return False
            if output_name == "Metadata JSON":
                with path.open(encoding="utf-8") as file:
                    metadata = json.load(file)
                if not isinstance(metadata, dict):
                    return False
                saved = metadata.get("results")
                expected_results = results.to_dict()

                def is_finite_json_number(value):
                    if not isinstance(value, (int, float)) or isinstance(
                        value, bool
                    ):
                        return False
                    try:
                        return math.isfinite(float(value))
                    except (OverflowError, ValueError):
                        return False

                def matches_result_value(saved_value, expected_value):
                    if isinstance(expected_value, dict):
                        if not isinstance(saved_value, dict):
                            return False
                        expected_keys = {str(key) for key in expected_value}
                        if set(saved_value) != expected_keys:
                            return False
                        return all(
                            matches_result_value(
                                saved_value[str(key)], value
                            )
                            for key, value in expected_value.items()
                        )
                    if isinstance(expected_value, list):
                        return (
                            isinstance(saved_value, list)
                            and len(saved_value) == len(expected_value)
                            and all(
                                matches_result_value(saved_item, expected_item)
                                for saved_item, expected_item in zip(
                                    saved_value, expected_value
                                )
                            )
                        )
                    if isinstance(expected_value, bool):
                        return (
                            type(saved_value) is bool
                            and saved_value is expected_value
                        )
                    if isinstance(expected_value, int):
                        return (
                            type(saved_value) is int
                            and saved_value == expected_value
                        )
                    if isinstance(expected_value, float):
                        return (
                            is_finite_json_number(saved_value)
                            and saved_value == expected_value
                        )
                    return (
                        type(saved_value) is type(expected_value)
                        and saved_value == expected_value
                    )

                return (
                    metadata.get("export_schema_version") == 1
                    and isinstance(metadata.get("exported_at_utc"), str)
                    and bool(metadata["exported_at_utc"])
                    and isinstance(saved, dict)
                    and saved.get("run_id") == results.run_id
                    and saved.get("case_id") == results.case_id
                    and saved.get("units") == results.units
                    and saved.get("stale") is results.stale
                    and metadata.get("is_mock") is results.is_mock
                    and matches_result_value(saved, expected_results)
                )

            expected = {
                "Displacements CSV": ("nodes", {
                    "run_id", "case_id", "units", "stale", "is_mock",
                    "node_id", "ux", "uy", "uz", "rx", "ry", "rz",
                }, "node_id", ("ux", "uy", "uz", "rx", "ry", "rz")),
                "Reactions CSV": ("reactions", {
                    "run_id", "case_id", "units", "stale", "is_mock",
                    "node_id", "fx", "fy", "fz", "mx", "my", "mz",
                }, "node_id", ("fx", "fy", "fz", "mx", "my", "mz")),
                "Member Forces CSV": ("members", {
                    "run_id", "case_id", "units", "stale", "is_mock",
                    "member_id", "axial_i", "axial_j",
                }, "member_id", ("axial_i", "axial_j")),
            }
            (
                record_name,
                expected_headers,
                record_id_field,
                numerical_fields,
            ) = expected[output_name]

            def parse_csv_bool(value):
                normalized = str(value).strip().casefold()
                if normalized == "true":
                    return True
                if normalized == "false":
                    return False
                return None

            def is_finite_number(value):
                if not isinstance(value, str) or not value.strip():
                    return False
                try:
                    return math.isfinite(float(value))
                except (TypeError, ValueError, OverflowError):
                    return False

            with path.open(encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                rows = list(reader)
                headers = reader.fieldnames or ()
            records = getattr(results, record_name)
            expected_ids = [
                str(getattr(record, record_id_field))
                for record in records.values()
            ]
            exported_ids = [row.get(record_id_field) for row in rows]
            return (
                set(headers) == expected_headers
                and len(headers) == len(expected_headers)
                and len(rows) == len(records)
                and len(expected_ids) == len(set(expected_ids))
                and len(exported_ids) == len(set(exported_ids))
                and set(exported_ids) == set(expected_ids)
                and all(
                    None not in row
                    and row.get("run_id") == results.run_id
                    and row.get("case_id") == results.case_id
                    and row.get("units") == results.units
                    and parse_csv_bool(row.get("stale")) is results.stale
                    and parse_csv_bool(row.get("is_mock")) is results.is_mock
                    and all(
                        is_finite_number(row.get(field))
                        for field in numerical_fields
                    )
                    for row in rows
                )
            )
        except (OSError, ValueError, KeyError, TypeError, csv.Error):
            return False

    @staticmethod
    def _create_table():
        """Create a consistently configured read-only table."""

        table = QTableView()
        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        table.setAlternatingRowColors(True)
        table.setSortingEnabled(False)
        return table

    @staticmethod
    def _support_ids_for_model(model, result=None):
        """Get support node IDs for a specified model."""

        if model is None:
            return []

        support_ids = []

        for support in getattr(model, "supports", []):
            if isinstance(support, int):
                support_ids.append(support)
            elif isinstance(support, dict):
                node_id = support.get("node_id")
                if node_id is not None:
                    support_ids.append(int(node_id))
            else:
                node_id = getattr(support, "node_id", None)
                if node_id is not None:
                    support_ids.append(int(node_id))

        if not support_ids and result is not None:
            support_ids = list(result.reactions.keys())

        return sorted(set(support_ids))

    def _support_ids(self):
        """Get support node IDs from the current Tower model."""

        return self._support_ids_for_model(self.model, self.results)

    @staticmethod
    def _geometry_comparison_text(model, reference_model):
        reference_nodes = {
            node.node_id: (node.x, node.y, node.z)
            for node in reference_model.nodes
        }
        model_nodes = {
            node.node_id: (node.x, node.y, node.z)
            for node in model.nodes
        }

        node_ids_match = set(reference_nodes) == set(model_nodes)

        coordinate_mismatches = sum(
            reference_nodes.get(node_id) != model_nodes.get(node_id)
            for node_id in set(reference_nodes) | set(model_nodes)
        )

        reference_members = {
            member.member_id: tuple(sorted((
                member.start_node,
                member.end_node,
            )))
            for member in reference_model.members
        }
        model_members = {
            member.member_id: tuple(sorted((
                member.start_node,
                member.end_node,
            )))
            for member in model.members
        }

        member_ids_match = (
            set(reference_members) == set(model_members)
        )

        connectivity_mismatches = sum(
            reference_members.get(member_id)
            != model_members.get(member_id)
            for member_id in (
                set(reference_members) | set(model_members)
            )
        )

        comparison = (
            "\nGeometry comparison vs Original Tower CSV (data only): "
            f"{len(reference_nodes)} reference / {len(model_nodes)} "
            f"educational nodes; {coordinate_mismatches} coordinate "
            f"mismatches; {len(reference_members)} reference / "
            f"{len(model_members)} educational members; "
            f"{connectivity_mismatches} connectivity mismatches. "
        )

        identical_geometry = (
            node_ids_match
            and member_ids_match
            and coordinate_mismatches == 0
            and connectivity_mismatches == 0
        )

        if identical_geometry:
            comparison += (
                "Identical to Original Tower in the compared geometry "
                "data only. "
            )
        else:
            comparison += (
                "Differences detected in the compared geometry data. "
            )

        comparison += (
            "This does not validate as-built geometry or compare "
            "properties/restraints."
        )

        return comparison

    def load_model(self):
        """Load the selected Tower model and update its GUI displays."""

        self._viewport_model_synchronized = False
        self.header_model_label.setText(
            "MODEL  |  Loading selected model…"
        )
        self.results = None
        self._result_model = None
        self._clear_result_tables()
        self.results_info_label.setText(
            "Results: No analysis results available."
        )
        self.result_banner.hide()
        self._visualization_loads = None
        self._sync_visualization_data()

        viewport_sync_attempted = False
        try:
            selected_source = self.model_combo.currentData()
            geometry_reference_model = None

            if selected_source == "portal":
                self.run_portal_frame_demo()
                return

            if selected_source == "tower_educational.json":
                self.header_model_label.setText(
                    "MODEL  |  Loading Educational Tower (JSON)"
                )
                from core.json_model_loader import load_json_model
                from core.importer import build_model

                project_root = Path(__file__).resolve().parents[1]
                json_path = (
                    project_root / "models" / "tower_educational.json"
                )

                load_result = load_json_model(json_path)

                model = load_result.model
                geometry_reference_model = build_model()
                source_path = load_result.source_path
                source_format = load_result.source_format.upper()
                model_warnings = list(load_result.warnings)
                display_name = "Educational Tower (JSON)"

            else:
                self.header_model_label.setText(
                    "MODEL  |  Loading Original Tower (CSV)"
                )
                if self._tower_model is not None:
                    model = self._tower_model
                else:
                    from core.importer import build_model

                    model = build_model()
                    self._tower_model = model

                project_root = Path(__file__).resolve().parents[1]
                source_path = str(
                    project_root / "data" / "raw" / "tokyo_tower"
                )
                source_format = "CSV importer"
                model_warnings = []
                display_name = "Original Tower (CSV)"

            # Update the active model only after loading succeeds.
            self._capture_tower_viewport_state()
            if self._active_model_key != "tower":
                self._capture_portal_viewport_state()
            self.results = None
            self._result_model = None
            self._clear_result_tables()
            self.results_info_label.setText(
                "Results: No analysis results available."
            )
            self.result_banner.hide()
            self._active_model_key = "tower"
            self._active_model_name = display_name
            self._synchronization_warning = None
            self.model = model
            self._result_context = "Tokyo Tower"

            self.model_source_path = source_path
            self.model_source_format = source_format
            self.model_warnings = model_warnings
            self.model_display_name = display_name
            self.header_model_label.setText(
                f"MODEL  |  {display_name}"
            )

            # Clear results belonging to the previously selected model.
            self.result_banner.hide()
            self.results_info_label.setText(
                "Results: No analysis results available."
            )
            self.warnings_label.clear()
            self._clear_result_tables()

            self.counts_label.setText(
                f"Nodes: {model.num_nodes}   "
                f"Members: {model.num_members}   "
                f"Supports: {model.num_supports}"
            )

            classification = getattr(model, "metadata", {}).get(
                "classification",
                "Not specified",
            )

            project_root = Path(__file__).resolve().parents[1]
            try:
                source_display_path = (
                    Path(source_path)
                    .resolve()
                    .relative_to(project_root.resolve())
                    .as_posix()
                )
            except ValueError:
                source_display_path = str(source_path)

            self.model_info_label.setText(
                f"Model: {display_name}\n"
                f"Source format: {source_format}\n"
                f"Source: {source_display_path}\n"
                "Geometry: conceptual, NOT AS-BUILT"
            )

            metadata = getattr(model, "metadata", {}) or {}
            section_definitions = len(
                getattr(model, "sections", []) or []
            )
            material_definitions = len(
                getattr(model, "materials", []) or []
            )

            assigned_sections = sum(
                str(member.section_id).strip().upper()
                not in ("", "UNASSIGNED", "NONE")
                for member in model.members
            )
            assigned_materials = sum(
                str(member.material_id).strip().upper()
                not in ("", "UNASSIGNED", "NONE")
                for member in model.members
            )

            if selected_source == "tower_educational.json":
                property_provenance = (
                    "EDUCATIONAL ASSUMPTIONS - section and material "
                    "assignments are not source-verified engineering data."
                )
                support_text = (
                    f"Supports: {len(model.supports)} conceptual locations. "
                    "Restraints: ASSUMED_PINNED_UX_UY_UZ; "
                    "educational assumptions, NOT source-verified."
                )
                readiness_reasons = (
                    "section, material and support assignments are "
                    "educational assumptions; D8 interim hold remains; "
                    "no approved load basis. Not a verified analysis "
                    "of the actual structure."
                )
                geometry_comparison = self._geometry_comparison_text(
                    model,
                    geometry_reference_model,
                )
            else:
                property_provenance = (
                    "SOURCE DATA ONLY - no section or material assignments "
                    "are provided by the original CSV model."
                )
                support_text = (
                    f"Supports: {len(model.supports)} conceptual locations. "
                    "Restraints: TBD; NOT source-verified."
                )
                readiness_reasons = (
                    "D8 stability diagnostic UNSTABLE (interim hold); "
                    "support restraints not source-verified; no section "
                    "or material data; no approved load basis."
                )
                geometry_comparison = ""

            classification_text = str(classification).upper()
            if (
                "NOT ANALYSIS READY" in classification_text
                or "NOT AS-BUILT" in classification_text
            ):
                readiness_text = (
                    "BLOCKED. Reasons: " + readiness_reasons
                )
            elif not metadata.get("analysis_readiness"):
                readiness_text = (
                    "NOT ESTABLISHED - explicit analysis readiness "
                    "has not been declared."
                )
            else:
                readiness_text = (
                    "Readiness metadata declared; the analysis API "
                    "must still validate the model."
                )

            self.model_properties_label.setText(
                "PROPERTY ASSIGNMENTS\n"
                f"Section definitions: {section_definitions}\n"
                f"Material definitions: {material_definitions}\n"
                f"Members with section assignments: "
                f"{assigned_sections}/{model.num_members}\n"
                f"Members with material assignments: "
                f"{assigned_materials}/{model.num_members}\n"
                f"Property provenance: {property_provenance}\n"
                f"{support_text}"
                f"{geometry_comparison}\n\n"
                f"ANALYSIS READINESS: {readiness_text}"
            )
            self.model_properties_label.setStyleSheet(
                "padding: 8px; border: 1px solid #71393c; "
                "border-radius: 5px; background-color: #2a2026; "
                "color: #f0d7d9; font-weight: bold;"
            )

            if model_warnings:
                self.model_warnings_label.setText(
                    "Model loading warnings:\n"
                    + "\n".join(
                        f"- {warning}" for warning in model_warnings
                    )
                )
            else:
                self.model_warnings_label.clear()

            self.demo_info_label.setText(
                "Portal Frame Demo: Separate controlled benchmark; "
                "not loaded into the Tower viewport."
            )

            self.nodes_table.setModel(
                NodeTableModel(model.nodes, parent=self)
            )
            self.members_table.setModel(
                MemberTableModel(model.members, parent=self)
            )

            if self.viewport is None:
                if self._viewport_factory is not None:
                    self.viewport = self._viewport_factory(
                        self.viewport_host
                    )
                    viewport_sync_attempted = True
                    self.viewport.set_model(model)
                    self._viewport_model_synchronized = True

                    if hasattr(self.viewport, "calls"):
                        self.viewport.calls.clear()
                else:
                    from gui.viewport import create_viewport

                    self.viewport = create_viewport(
                        parent=self.viewport_host,
                        model=model,
                    )
                    self._viewport_model_synchronized = (
                        getattr(self.viewport, "backend", None)
                        != "unavailable"
                    )

                self.viewport_layout.addWidget(self.viewport)
            else:
                viewport_sync_attempted = True
                self.viewport.set_model(model)
                self._viewport_model_synchronized = True
            if self._viewport_model_synchronized:
                self.viewport.show()
            self._restore_viewport_state(self._tower_viewport_state)

            self.status_label.setText(
                f"Status: {display_name} loaded successfully - "
                f"{model.num_nodes} nodes, "
                f"{model.num_members} members, "
                f"{model.num_supports} supports"
            )
            self._sync_visualization_data()

        except Exception as exc:
            self._viewport_model_synchronized = False
            if (
                viewport_sync_attempted
                and self.viewport is not None
            ):
                self.viewport.hide()
            self.header_model_label.setText("MODEL  |  Load failed")
            self.status_label.setText(
                f"Status: Error loading model: {exc}"
            )
            self._sync_visualization_data()

    def _clear_result_tables(self):
        """Remove all previously displayed result tables."""

        for table in (
            self.displacements_table,
            self.reactions_table,
            self.axial_forces_table,
        ):
            table.setModel(None)
        self._update_export_action_state()

    def _capture_viewport_state(self):
        """Capture the active viewport camera without changing geometry."""

        if self.viewport is None:
            return None

        capture = getattr(self.viewport, "capture_camera_state", None)
        if capture is None:
            return None

        try:
            return capture()
        except Exception as exc:
            self._report_synchronization_warning(
                f"Could not capture viewport state: {exc}"
            )
            return None

    def _restore_viewport_state(self, state):
        """Restore a saved camera when the viewport supports it."""

        if state is None or self.viewport is None:
            return

        restore = getattr(self.viewport, "restore_camera_state", None)
        if restore is None:
            return

        try:
            restore(state)
        except Exception as exc:
            self._report_synchronization_warning(
                f"Could not restore viewport state: {exc}"
            )

    def _capture_tower_viewport_state(self):
        if self._active_model_key == "tower":
            self._tower_viewport_state = self._capture_viewport_state()

    def _capture_portal_viewport_state(self):
        if self._active_model_key == "portal":
            self._portal_viewport_state = self._capture_viewport_state()

    def _report_synchronization_warning(self, message):
        """Keep mismatched model and result displays from appearing valid."""

        self._viewport_model_synchronized = False
        self.header_model_label.setText(
            "MODEL  |  Synchronization failed"
        )
        self._synchronization_warning = message
        self.results = None
        self._result_model = None
        self._visualization_loads = None
        self._clear_result_tables()
        self.results_info_label.setText(
            "Results: Unavailable due to model/viewport synchronization failure."
        )
        self.warnings_label.setText(
            "SYNCHRONIZATION WARNING:\n" + message
        )
        self.result_banner.setText(
            "SYNCHRONIZATION FAILED: " + message
        )
        self.result_banner.show()
        self._sync_visualization_data()

    def _update_export_action_state(self):
        """Enable exports only while results and their displayed model exist."""

        displayed = all(
            table.model() is not None
            for table in (
                self.displacements_table,
                self.reactions_table,
                self.axial_forces_table,
            )
        )
        self.export_action.setEnabled(
            self.results is not None
            and self._result_model is not None
            and displayed
        )

    def _display_results(self, result, model=None, context=None):
        """Populate result tables using the model that was analyzed."""

        result_model = model if model is not None else self.model

        if result_model is None:
            self._clear_result_tables()
            return

        active_identity = getattr(result_model, "name", None)
        if self._active_model_key == "portal" and (
            result_model is not self._portal_model
        ):
            self._report_synchronization_warning(
                "The portal result model does not match the active "
                "portal viewport model."
            )
            return
        if (
            self._active_model_key == "tower"
            and result_model is not self.model
        ):
            self._report_synchronization_warning(
                "The analysis result model does not match the active "
                "Tower model."
            )
            return

        node_ids = [node.node_id for node in result_model.nodes]
        member_ids = [
            member.member_id for member in result_model.members
        ]
        support_ids = self._support_ids_for_model(
            result_model,
            result,
        )

        displacement_model = ResultTableModel(
            records=result.nodes,
            headers=[
                "Node ID", "UX (m)", "UY (m)", "UZ (m)",
                "RX (rad)", "RY (rad)", "RZ (rad)",
            ],
            fields=[
                "record_id", "ux", "uy", "uz", "rx", "ry", "rz",
            ],
            expected_ids=node_ids,
            parent=self,
        )

        reaction_model = ResultTableModel(
            records=result.reactions,
            headers=[
                "Node ID", "FX (N)", "FY (N)", "FZ (N)",
                "MX (N·m)", "MY (N·m)", "MZ (N·m)",
            ],
            fields=[
                "record_id", "fx", "fy", "fz", "mx", "my", "mz",
            ],
            expected_ids=support_ids,
            parent=self,
        )

        axial_model = ResultTableModel(
            records=result.members,
            headers=[
                "Member ID",
                "Axial Force at I (N)",
                "Axial Force at J (N)",
            ],
            fields=["record_id", "axial_i", "axial_j"],
            expected_ids=member_ids,
            parent=self,
        )

        self.displacements_table.setModel(displacement_model)
        self.reactions_table.setModel(reaction_model)
        self.axial_forces_table.setModel(axial_model)

        self.results = result
        self._result_model = result_model
        self._result_context = context or "Tokyo Tower"
        self._update_export_action_state()
        self._sync_visualization_data()

        solver = result.solver_used or "Unavailable"
        stale_text = "YES" if result.stale else "NO"

        self.results_info_label.setText(
            f"Results: {self._result_context} | "
            f"Case {result.case_id} | Solver: {solver} | "
            f"Units: {result.units} | Stale: {stale_text}"
        )

        if result.warnings:
            self.warnings_label.setText(
                "Warnings:\n" + "\n".join(
                    f"- {warning}" for warning in result.warnings
                )
            )
        else:
            self.warnings_label.setText("Warnings: None reported.")

        if result.is_mock:
            self.result_banner.setText(
                "MOCK RESULTS, NOT A REAL ANALYSIS. These demonstration "
                "values must not be used for structural design, "
                "verification, or certification."
            )
            self.result_banner.show()
        elif result.stale:
            self.result_banner.setText(
                "STALE RESULTS: These results may not reflect "
                "the current model inputs."
            )
            self.result_banner.show()
        else:
            self.result_banner.hide()

    def _clear_results_after_failure(
        self,
        message,
        readiness_refusal=False,
    ):
        """Clear results and distinguish blocked analysis from failures."""

        self.results = None
        self._result_model = None
        self._clear_result_tables()

        self.warnings_label.clear()

        if readiness_refusal:
            self.results_info_label.setText(
                "Results: Unavailable because real analysis is blocked."
            )
            self.result_banner.setText(
                "ANALYSIS BLOCKED: Real analysis cannot proceed because "
                "this model is classified as NOT ANALYSIS READY."
            )
            self.status_label.setText(
                "Analysis blocked: this model is classified as NOT "
                "ANALYSIS READY."
            )
        else:
            self.results_info_label.setText(
                "Results: Unavailable because analysis failed."
            )
            self.result_banner.setText(f"ANALYSIS FAILED: {message}")
            self.status_label.setText(f"Analysis failed: {message}")

        self.result_banner.show()
        self._sync_visualization_data()

    def analyze(self):
        """Run real structural analysis on the currently loaded Tower."""

        if self.model is None:
            self._clear_results_after_failure("No model is loaded.")
            return

        self.results = None
        self._result_model = None
        self._clear_result_tables()
        self._sync_visualization_data()

        try:
            result = analyze(self.model, case_id="LC1")
            self._display_results(
                result,
                model=self.model,
                context="Tokyo Tower",
            )
            self.status_label.setText(
                f"Tower analysis completed for {result.case_id} - "
                f"Solver: {result.solver_used or 'Unavailable'}"
            )
        except AnalysisReadinessError as exc:
            self._clear_results_after_failure(
                str(exc),
                readiness_refusal=True,
            )
        except Exception as exc:
            self._clear_results_after_failure(str(exc))

    def analyze_mock_demo(self):
        """Run an explicitly requested MOCK demonstration on the Tower."""

        if self.model is None:
            self._clear_results_after_failure("No model is loaded.")
            return

        self.results = None
        self._result_model = None
        self._clear_result_tables()
        self._sync_visualization_data()

        try:
            result = analyze_mock(self.model, case_id="LC1")
            self._display_results(
                result,
                model=self.model,
                context="Tokyo Tower MOCK demo",
            )
            self.status_label.setText(
                "MOCK demonstration completed. These are not real "
                "analysis results."
            )
        except Exception as exc:
            self._clear_results_after_failure(str(exc))

    def run_portal_frame_demo(self):
        """Run the separate controlled portal-frame benchmark."""

        self._viewport_model_synchronized = False
        if hasattr(self, "model_combo"):
            portal_index = self.model_combo.findData("portal")
            if portal_index >= 0:
                self.model_combo.blockSignals(True)
                self.model_combo.setCurrentIndex(portal_index)
                self.model_combo.blockSignals(False)

        self.header_model_label.setText(
            "MODEL  |  Loading Controlled Portal Frame Benchmark"
        )
        self.results = None
        self._result_model = None
        self._clear_result_tables()
        self.result_banner.hide()
        self._visualization_loads = None
        self._sync_visualization_data()
        self._capture_tower_viewport_state()

        portal_model_synchronized = False
        try:
            from core.demo_models import (
                portal_frame_demo_loads,
                run_portal_frame_demo,
            )
            from core.model import Model

            project_root = Path(__file__).resolve().parents[1]
            demo_path = project_root / "models" / "demo_portal_frame.json"

            if not demo_path.is_file():
                raise FileNotFoundError(
                    f"Portal frame demo model not found: {demo_path}"
                )

            demo_model = Model.load(str(demo_path))
            lateral_force_n = float(self.portal_load_spin.value())

            if self._tower_model is None:
                self._tower_model = self.model

            try:
                if self.viewport is None:
                    if self._viewport_factory is not None:
                        self.viewport = self._viewport_factory(
                            self.viewport_host
                        )
                        self.viewport_layout.addWidget(self.viewport)
                    else:
                        from gui.viewport import create_viewport

                        self.viewport = create_viewport(
                            parent=self.viewport_host,
                            model=demo_model,
                        )
                        self.viewport_layout.addWidget(self.viewport)

                self.viewport.set_model(demo_model)
                portal_model_synchronized = True
                self._viewport_model_synchronized = True
                self.viewport.show()
            except Exception as exc:
                self._report_synchronization_warning(
                    "Portal frame geometry could not be synchronized "
                    f"with the viewport: {exc}"
                )
                return

            self.model = demo_model
            self.nodes_table.setModel(
                NodeTableModel(demo_model.nodes, parent=self)
            )
            self.members_table.setModel(
                MemberTableModel(demo_model.members, parent=self)
            )
            self.counts_label.setText(
                f"Nodes: {demo_model.num_nodes}   "
                f"Members: {demo_model.num_members}   "
                f"Supports: {demo_model.num_supports}"
            )
            self.model_info_label.setText(
                "Active Model: Controlled Portal Frame Benchmark\n"
                "Source: models/demo_portal_frame.json\n"
                "Geometry: controlled benchmark, NOT the Tokyo Tower"
            )
            self.model_properties_label.setText(
                "PROPERTY ASSIGNMENTS\n"
                "Section: B3_SECTION\n"
                "Material: B3_MATERIAL\n"
                "Members with section/material assignments: 3/3\n"
                "Supports: 2 fixed benchmark restraints\n"
                "ANALYSIS READINESS: READY_FOR_LINEAR_STATIC"
            )
            self.model_warnings_label.clear()
            self._result_context = (
                "Controlled Portal Frame Benchmark "
                f"(lateral load {lateral_force_n:g} N)"
            )
            self._active_model_key = "portal"
            self._active_model_name = "Controlled Portal Frame Benchmark"
            self.header_model_label.setText(
                "MODEL  |  Controlled Portal Frame Benchmark"
            )
            self._portal_model = demo_model
            self._visualization_loads = portal_frame_demo_loads(
                lateral_force_n
            )
            self._restore_viewport_state(self._portal_viewport_state)
            self._sync_visualization_data()

            result = run_portal_frame_demo(
                model=demo_model,
                lateral_force_n=lateral_force_n,
            )

            set_results = getattr(self.viewport, "set_results", None)
            if set_results is not None:
                try:
                    set_results(demo_model, result)
                except Exception as exc:
                    self._report_synchronization_warning(
                        "Portal frame result display could not be "
                        f"synchronized with the viewport: {exc}"
                    )
                    return

            self._display_results(
                result,
                model=demo_model,
                context=self._result_context,
            )

            self.demo_info_label.setText(
                "Active Model: Controlled Portal Frame Benchmark. "
                f"{demo_model.num_nodes} nodes, "
                f"{demo_model.num_members} members, "
                f"{demo_model.num_supports} supports. "
                "The viewport geometry, result tables, and analysis "
                "metadata are synchronized."
            )

            self.status_label.setText(
                f"Portal frame benchmark completed - "
                f"Case: {result.case_id}, "
                f"Solver: {result.solver_used or 'Unavailable'}, "
                f"Mock: {result.is_mock}"
            )

        except Exception as exc:
            if not portal_model_synchronized:
                self.header_model_label.setText(
                    "MODEL  |  Portal Frame Benchmark load failed"
                )
            else:
                self.header_model_label.setText(
                    "MODEL  |  Portal Frame Benchmark failed"
                )
            self._clear_results_after_failure(
                f"Portal frame demo failed: {exc}"
            )

    def fit(self):
        """Fit the complete Tower inside the viewport."""

        if self.viewport is not None:
            self.viewport.fit()

    def reset_view(self):
        """Reset the viewport camera."""

        if self.viewport is not None:
            self.viewport.reset_view()

    def standard_view(self, name):
        """Switch to a standard camera view."""

        if self.viewport is not None:
            self.viewport.standard_view(name)


def main():
    """Launch the Tokyo Tower Solver application."""

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = TokyoTowerMainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
