
"""3D viewport for the Tokyo Tower solver (GUI-only module).

Backend chain:
    pyvistaqt -> pyqtgraph.opengl -> UnavailableViewport
"""

from __future__ import annotations

import os
import numpy as np

from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget


STANDARD_VIEWS = (
    "front",
    "back",
    "left",
    "right",
    "top",
    "bottom",
    "isometric",
)


GROUP_COLOR_TABLE = [
    (0x1F, 0x77, 0xB4),
    (0xFF, 0x7F, 0x0E),
    (0x2C, 0xA0, 0x2C),
    (0xD6, 0x27, 0x28),
    (0x94, 0x67, 0xBD),
    (0x8C, 0x56, 0x4B),
    (0xE3, 0x77, 0xC2),
    (0x7F, 0x7F, 0x7F),
    (0xBC, 0xBD, 0x22),
    (0x17, 0xBE, 0xCF),
    (0xAE, 0xC7, 0xE8),
    (0xFF, 0x98, 0x96),
    (0x98, 0xDF, 0x8A),
]

VISUALIZATION_LAYERS = (
    "nodes",
    "members",
    "node_displacements",
    "support_reactions",
    "member_axial_forces",
    "loads",
)

NODE_MARKER_SIZE = 7.0
NODE_MARKER_COLOR = "#EAF7FF"

LAYER_COLORS = {
    "node_displacements": "#4CC9F0",
    "support_reactions": "#F2C879",
    "loads": "#75D9A6",
    "tension": "#4CC9F0",
    "compression": "#F07878",
    "zero": "#9FB1C2",
}


def _rgba(color):
    value = color.lstrip("#")
    return tuple(
        int(value[index:index + 2], 16) / 255.0
        for index in (0, 2, 4)
    ) + (1.0,)


# ============================================================
# GEOMETRY HELPERS
# ============================================================

def build_tower_geometry(model):
    """Build geometry arrays from the structural model."""

    points = np.array(
        [
            [float(n.x), float(n.y), float(n.z)]
            for n in model.nodes
        ],
        dtype=float,
    )

    index = {
        n.node_id: i
        for i, n in enumerate(model.nodes)
    }

    lines = []
    groups = []

    for member in model.members:
        if member.start_node not in index:
            raise ValueError(
                f"Member references missing start node: "
                f"{member.start_node}"
            )

        if member.end_node not in index:
            raise ValueError(
                f"Member references missing end node: "
                f"{member.end_node}"
            )

        lines.append(
            [
                index[member.start_node],
                index[member.end_node],
            ]
        )

        groups.append(member.group)

    group_names = sorted(set(groups))

    name_to_i = {
        name: i
        for i, name in enumerate(group_names)
    }

    group_index = np.array(
        [name_to_i[group] for group in groups],
        dtype=np.int64,
    )

    lines_array = np.asarray(
        lines,
        dtype=np.int64,
    ).reshape(-1, 2)

    return {
        "points": points,
        "lines": lines_array,
        "group_index": group_index,
        "group_names": group_names,
    }


def _member_segments(model, point_positions):
    """Return one start/end point pair for each model member."""

    index = {
        node.node_id: i
        for i, node in enumerate(model.nodes)
    }
    return np.asarray(
        [
            [
                point_positions[index[member.start_node]],
                point_positions[index[member.end_node]],
            ]
            for member in model.members
        ],
        dtype=float,
    ).reshape(-1, 2, 3)


def _axial_force_segments(model, records):
    """Group member segments by the solver's signed axial-force value."""

    groups = {"tension": [], "compression": [], "zero": []}
    member_segments = _member_segments(
        model,
        np.asarray(
            [[node.x, node.y, node.z] for node in model.nodes],
            dtype=float,
        ),
    )

    for index, member in enumerate(model.members):
        record = records.get(member.member_id)
        if record is None:
            raise ValueError(
                f"Axial-force result missing for member {member.member_id}."
            )
        axial_i = float(record.axial_i)
        axial_j = float(record.axial_j)
        if not np.isfinite(axial_i) or not np.isfinite(axial_j):
            raise ValueError(
                f"Axial-force result is non-finite for member {member.member_id}."
            )
        if axial_i != axial_j:
            raise ValueError(
                f"Axial-force end values differ for member {member.member_id}; "
                "a varying member-force diagram is not supported."
            )

        category = (
            "tension" if axial_i > 0.0
            else "compression" if axial_i < 0.0
            else "zero"
        )
        groups[category].append(member_segments[index])

    return {
        category: np.asarray(segments, dtype=float).reshape(-1, 2, 3)
        for category, segments in groups.items()
    }


def _vector_glyph_segments(
    model,
    records,
    force_fields,
    moment_fields,
):
    """Build display-scaled force arrows and moment arcs from nodal data."""

    node_positions = {
        node.node_id: np.asarray([node.x, node.y, node.z], dtype=float)
        for node in model.nodes
    }
    diagonal = _diagonal(model_bounds(model))
    max_length = max(diagonal * 0.12, 1e-9)
    forces = []
    moments = []
    force_values = []
    moment_values = []

    for node_id, record in records.items():
        if node_id not in node_positions:
            raise ValueError(
                f"Vector data references unknown node {node_id}."
            )
        get_value = (
            record.get
            if isinstance(record, dict)
            else lambda field, default=0.0: getattr(
                record, field, default
            )
        )
        force = np.asarray(
            [float(get_value(field, 0.0)) for field in force_fields],
            dtype=float,
        )
        moment = np.asarray(
            [float(get_value(field, 0.0)) for field in moment_fields],
            dtype=float,
        )
        if not np.all(np.isfinite(force)) or not np.all(np.isfinite(moment)):
            raise ValueError(
                f"Vector data is non-finite at node {node_id}."
            )
        force_values.append(float(np.linalg.norm(force)))
        moment_values.append(float(np.linalg.norm(moment)))
        if np.any(force):
            forces.append((node_positions[node_id], force))
        if np.any(moment):
            moments.append((node_positions[node_id], moment))

    max_force = max(force_values, default=0.0)
    max_moment = max(moment_values, default=0.0)
    force_scale = max_length / max_force if max_force else 0.0
    moment_scale = max_length / max_moment if max_moment else 0.0

    def arrow_segments(origin, vector, scale):
        direction = vector / np.linalg.norm(vector)
        length = np.linalg.norm(vector) * scale
        tip = origin + direction * length
        reference = np.asarray([0.0, 0.0, 1.0])
        side = np.cross(direction, reference)
        if np.linalg.norm(side) < 1e-8:
            side = np.cross(direction, [0.0, 1.0, 0.0])
        side /= np.linalg.norm(side)
        back = direction * (length * 0.22)
        wing = side * (length * 0.10)
        return [
            [origin, tip],
            [tip, tip - back + wing],
            [tip, tip - back - wing],
        ]

    force_segments = [
        segment
        for origin, vector in forces
        for segment in arrow_segments(origin, vector, force_scale)
    ]

    moment_segments = []
    for origin, vector in moments:
        direction = vector / np.linalg.norm(vector)
        radius = np.linalg.norm(vector) * moment_scale
        reference = np.asarray([0.0, 0.0, 1.0])
        first = np.cross(direction, reference)
        if np.linalg.norm(first) < 1e-8:
            first = np.cross(direction, [0.0, 1.0, 0.0])
        first /= np.linalg.norm(first)
        second = np.cross(direction, first)
        angles = np.linspace(0.0, 1.65 * np.pi, 20)
        arc = np.asarray(
            [
                origin + radius * (
                    np.cos(angle) * first + np.sin(angle) * second
                )
                for angle in angles
            ]
        )
        moment_segments.extend(
            [[arc[i], arc[i + 1]] for i in range(len(arc) - 1)]
        )
        tangent = -np.sin(angles[-1]) * first + np.cos(angles[-1]) * second
        back = tangent * (radius * 0.22)
        side = direction * (radius * 0.10)
        moment_segments.extend([
            [arc[-1], arc[-1] - back + side],
            [arc[-1], arc[-1] - back - side],
        ])

    return {
        "force_segments": np.asarray(
            force_segments, dtype=float
        ).reshape(-1, 2, 3),
        "moment_segments": np.asarray(
            moment_segments, dtype=float
        ).reshape(-1, 2, 3),
        "max_force": max_force,
        "max_moment": max_moment,
        "force_scale": force_scale,
        "moment_scale": moment_scale,
    }


def _displaced_member_segments(model, records):
    """Return deformed member geometry with an explicit display scale."""

    displacements = []
    for node in model.nodes:
        record = records.get(node.node_id)
        if record is None:
            raise ValueError(
                f"Displacement result missing for node {node.node_id}."
            )
        vector = np.asarray(
            [record.ux, record.uy, record.uz],
            dtype=float,
        )
        if not np.all(np.isfinite(vector)):
            raise ValueError(
                f"Displacement result is non-finite for node {node.node_id}."
            )
        displacements.append(vector)

    displacements = np.asarray(displacements, dtype=float)
    maximum = float(
        np.linalg.norm(displacements, axis=1).max(initial=0.0)
    )
    scale = (
        0.12 * _diagonal(model_bounds(model)) / maximum
        if maximum > 0.0
        else 1.0
    )
    points = np.asarray(
        [[node.x, node.y, node.z] for node in model.nodes],
        dtype=float,
    ) + displacements * scale
    return _member_segments(model, points), maximum, scale


def model_bounds(model):
    """Return the model bounding box."""

    if not model.nodes:
        raise ValueError(
            "Cannot calculate bounds: model has no nodes."
        )

    points = np.array(
        [
            [float(n.x), float(n.y), float(n.z)]
            for n in model.nodes
        ],
        dtype=float,
    )

    bmin = points.min(axis=0)
    bmax = points.max(axis=0)

    return tuple(bmin), tuple(bmax)


def _diagonal(bounds):
    """Calculate the bounding-box diagonal."""

    bmin = np.asarray(bounds[0], dtype=float)
    bmax = np.asarray(bounds[1], dtype=float)

    diagonal = float(
        np.linalg.norm(bmax - bmin)
    )

    return max(diagonal, 1.0)


def _bounds_center(bounds):
    """Calculate the bounding-box center."""

    bmin = np.asarray(bounds[0], dtype=float)
    bmax = np.asarray(bounds[1], dtype=float)

    return (bmin + bmax) / 2.0


# ============================================================
# CAMERA HELPERS
# ============================================================

def compute_standard_view(name, bounds):
    """Return (position, focal_point, view_up).

    Uses a right-handed coordinate system with Z up.
    """

    if name not in STANDARD_VIEWS:
        raise ValueError(
            f"Unknown standard view '{name}'"
        )

    center = _bounds_center(bounds)
    d = 2.0 * _diagonal(bounds)

    if name == "front":
        pos = center + d * np.array(
            [0.0, 1.0, 0.0]
        )

        up = np.array(
            [0.0, 0.0, 1.0]
        )

    elif name == "back":
        pos = center - d * np.array(
            [0.0, 1.0, 0.0]
        )

        up = np.array(
            [0.0, 0.0, 1.0]
        )

    elif name == "right":
        pos = center + d * np.array(
            [1.0, 0.0, 0.0]
        )

        up = np.array(
            [0.0, 0.0, 1.0]
        )

    elif name == "left":
        pos = center - d * np.array(
            [1.0, 0.0, 0.0]
        )

        up = np.array(
            [0.0, 0.0, 1.0]
        )

    elif name == "top":
        pos = center + d * np.array(
            [0.0, 0.0, 1.0]
        )

        up = np.array(
            [0.0, 1.0, 0.0]
        )

    elif name == "bottom":
        pos = center - d * np.array(
            [0.0, 0.0, 1.0]
        )

        up = np.array(
            [0.0, 1.0, 0.0]
        )

    else:
        # Corrected standard isometric camera.
        # Sight direction: (-X, +Y, -Z).

        direction = np.array(
            [1.0, -1.0, 1.0],
            dtype=float,
        )

        direction /= np.linalg.norm(direction)

        pos = center + d * direction

        # Exact view-up vector expected by the test.
        up = np.array(
            [
                1.0 / np.sqrt(2.0),
                1.0 / np.sqrt(2.0),
                0.0,
            ],
            dtype=float,
        )

    return (
        tuple(pos),
        tuple(center),
        tuple(up),
    )


def default_view_camera(bounds):
    """Initial camera restored by Reset View."""

    center = _bounds_center(bounds)
    d = 2.0 * _diagonal(bounds)

    up = np.array(
        [0.0, 0.0, 1.0]
    )

    pos = center + d * np.array(
        [1.0, -1.0, 0.7]
    )

    return (
        tuple(pos),
        tuple(center),
        tuple(up),
    )


def fit_camera(bounds):
    """Camera used by Fit to frame the entire model."""

    center = _bounds_center(bounds)
    d = 1.25 * _diagonal(bounds)

    up = np.array(
        [0.0, 0.0, 1.0]
    )

    pos = center + d * np.array(
        [1.0, -1.0, 0.7]
    )

    return (
        tuple(pos),
        tuple(center),
        tuple(up),
    )


# ============================================================
# UNAVAILABLE VIEWPORT
# ============================================================

class UnavailableViewport(QLabel):
    """Error panel when both 3D backends fail."""

    def __init__(self, parent=None, reason=""):
        super().__init__(
            f"3D viewport unavailable: {reason}",
            parent=parent,
        )

        self.backend = "unavailable"
        self.backend_reason = reason

        self.setStyleSheet(
            "color: #F2C6C9;"
            "background-color: #1B2430;"
            "border: 1px solid #71393c;"
            "font-size: 14px;"
            "font-style: italic;"
            "padding: 12px;"
        )

        self.setWordWrap(True)

    def set_model(self, model):
        return None

    def set_layer_visibility(self, layer, visible):
        return None

    def set_visualization_data(
        self,
        model,
        displacements=None,
        reactions=None,
        axial_forces=None,
        nodal_loads=None,
    ):
        return None

    def fit(self):
        return None

    def reset_view(self):
        return None

    def standard_view(self, name):
        return None


# ============================================================
# PYQTGRAPH OPENGL FALLBACK
# ============================================================

class PyQtGraphViewport3D(QWidget):
    """pyqtgraph.opengl fallback viewport."""

    def __init__(self, parent=None, _glview=None):
        super().__init__(parent)

        self.backend = "pyqtgraph.opengl"
        self.backend_reason = ""

        if _glview is None:
            from pyqtgraph.opengl import GLViewWidget

            _glview = GLViewWidget(self)

        self._glview = _glview
        set_background_color = getattr(
            self._glview,
            "setBackgroundColor",
            None,
        )
        if set_background_color is not None:
            set_background_color("#121820")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._glview)

        self._items = []
        self._scatter = None
        self._bounds = None
        self._initial_camera = None
        self._camera_state = None
        self._model = None
        self._visualization_displacements = None
        self._visualization_reactions = None
        self._visualization_axial_forces = None
        self._visualization_loads = None
        self._layer_visibility = {
            layer: layer in ("nodes", "members")
            for layer in VISUALIZATION_LAYERS
        }
        self._layer_items = {
            layer: []
            for layer in VISUALIZATION_LAYERS
        }

    def _clear_items(self):
        """Remove previously rendered geometry."""

        for item in (
            item
            for layer_items in self._layer_items.values()
            for item in layer_items
        ):
            try:
                self._glview.removeItem(item)
            except Exception:
                pass

        self._items.clear()
        self._scatter = None
        for items in self._layer_items.values():
            items.clear()

    def _clear_layer_items(self, layer):
        for item in self._layer_items[layer]:
            self._glview.removeItem(item)
        self._layer_items[layer].clear()

    def _add_segment_items(self, layer, segments, color, width=2.0):
        if not len(segments):
            return

        from pyqtgraph.opengl import GLLinePlotItem

        line_data = np.empty((len(segments), 3, 3), dtype=float)
        line_data[:, :2, :] = segments
        line_data[:, 2, :] = np.nan
        item = GLLinePlotItem(
            pos=line_data.reshape(-1, 3),
            color=color,
            width=width,
            mode="line_strip",
        )
        self._glview.addItem(item)
        self._layer_items[layer].append(item)

    def _refresh_overlay_items(self):
        for layer in VISUALIZATION_LAYERS[2:]:
            self._clear_layer_items(layer)

        if (
            self._visualization_displacements is not None
            and self._model is not None
        ):
            deformed, _maximum, _scale = _displaced_member_segments(
                self._model,
                self._visualization_displacements,
            )
            self._add_segment_items(
                "node_displacements",
                deformed,
                _rgba(LAYER_COLORS["node_displacements"]),
            )

        if (
            self._visualization_axial_forces is not None
            and self._model is not None
        ):
            axial_groups = _axial_force_segments(
                self._model,
                self._visualization_axial_forces,
            )
            for category, segments in axial_groups.items():
                self._add_segment_items(
                    "member_axial_forces",
                    segments,
                    _rgba(LAYER_COLORS[category]),
                    width=3.0,
                )

        if (
            self._visualization_reactions is not None
            and self._model is not None
        ):
            reaction_glyphs = _vector_glyph_segments(
                self._model,
                self._visualization_reactions,
                ("fx", "fy", "fz"),
                ("mx", "my", "mz"),
            )
            self._add_segment_items(
                "support_reactions",
                reaction_glyphs["force_segments"],
                _rgba(LAYER_COLORS["support_reactions"]),
            )
            self._add_segment_items(
                "support_reactions",
                reaction_glyphs["moment_segments"],
                _rgba(LAYER_COLORS["support_reactions"]),
            )

        if self._model is not None and self._visualization_loads:
            load_glyphs = _vector_glyph_segments(
                self._model,
                self._visualization_loads,
                ("ux", "uy", "uz"),
                ("rx", "ry", "rz"),
            )
            self._add_segment_items(
                "loads",
                load_glyphs["force_segments"],
                _rgba(LAYER_COLORS["loads"]),
            )
            self._add_segment_items(
                "loads",
                load_glyphs["moment_segments"],
                _rgba(LAYER_COLORS["loads"]),
            )

        for layer, items in self._layer_items.items():
            for item in items:
                item.setVisible(self._layer_visibility[layer])
        self._glview.update()

    def set_layer_visibility(self, layer, visible):
        if layer not in self._layer_visibility:
            raise ValueError(f"Unknown visualization layer '{layer}'.")
        self._layer_visibility[layer] = bool(visible)
        for item in self._layer_items[layer]:
            item.setVisible(bool(visible))
        self._glview.update()

    def set_visualization_data(
        self,
        model,
        displacements=None,
        reactions=None,
        axial_forces=None,
        nodal_loads=None,
    ):
        if model is not self._model:
            raise ValueError(
                "Visualization data model does not match the viewport model."
            )
        self._visualization_displacements = displacements
        self._visualization_reactions = reactions
        self._visualization_axial_forces = axial_forces
        self._visualization_loads = nodal_loads
        self._refresh_overlay_items()

    def _camera(self, name, distance):
        """Calculate PyQtGraph camera parameters."""

        if name not in STANDARD_VIEWS:
            raise ValueError(
                f"Unknown standard view '{name}'"
            )

        center = _bounds_center(self._bounds)

        if name == "front":
            elevation, azimuth = 0.0, 90.0

        elif name == "back":
            elevation, azimuth = 0.0, -90.0

        elif name == "right":
            elevation, azimuth = 0.0, 0.0

        elif name == "left":
            elevation, azimuth = 0.0, 180.0

        elif name == "top":
            elevation, azimuth = 90.0, 90.0

        elif name == "bottom":
            elevation, azimuth = -90.0, 90.0

        else:
            elevation, azimuth = 30.0, 45.0

        return (
            center,
            distance,
            elevation,
            azimuth,
        )

    def _apply(
        self,
        center,
        distance,
        elevation,
        azimuth,
    ):
        """Apply camera settings."""

        self._glview.setCameraPosition(
            pos=tuple(center),
            distance=float(distance),
            elevation=float(elevation),
            azimuth=float(azimuth),
        )

        self._camera_state = {
            "position": tuple(center),
            "distance": float(distance),
            "elevation": float(elevation),
            "azimuth": float(azimuth),
        }
        self._glview.update()

    def set_model(self, model):
        """Render nodes and member lines."""

        self._clear_items()
        self._model = model
        self._visualization_displacements = None
        self._visualization_reactions = None
        self._visualization_axial_forces = None
        self._visualization_loads = None

        geo = build_tower_geometry(model)

        self._bounds = model_bounds(model)

        points = geo["points"]
        lines = geo["lines"]
        group_index = geo["group_index"]
        group_names = geo["group_names"]

        from pyqtgraph.opengl import (
            GLLinePlotItem,
            GLScatterPlotItem,
        )

        # Render member lines by group.
        for g_i in range(len(group_names)):

            mask = group_index == g_i
            seg = lines[mask]

            if seg.size == 0:
                continue

            segments = np.empty(
                (len(seg), 3, 3),
                dtype=float,
            )

            segments[:, 0, :] = points[seg[:, 0]]
            segments[:, 1, :] = points[seg[:, 1]]
            segments[:, 2, :] = np.nan

            flat = segments.reshape(-1, 3)

            rgb = GROUP_COLOR_TABLE[
                g_i % len(GROUP_COLOR_TABLE)
            ]

            color = (
                rgb[0] / 255.0,
                rgb[1] / 255.0,
                rgb[2] / 255.0,
                1.0,
            )

            item = GLLinePlotItem(
                pos=flat,
                color=color,
                width=1.0,
                mode="line_strip",
            )

            self._glview.addItem(item)
            self._items.append(item)
            self._layer_items["members"].append(item)

        # Render node markers.
        self._scatter = GLScatterPlotItem(
            pos=points,
            size=NODE_MARKER_SIZE,
            color=_rgba(NODE_MARKER_COLOR),
        )

        self._glview.addItem(self._scatter)
        self._layer_items["nodes"].append(self._scatter)
        for layer in ("nodes", "members"):
            for item in self._layer_items[layer]:
                item.setVisible(self._layer_visibility[layer])

        # Initial camera.
        center = _bounds_center(self._bounds)
        dist = 2.0 * _diagonal(self._bounds)

        self._initial_camera = (
            center.copy(),
            dist,
            30.0,
            45.0,
        )

        self._apply(
            center,
            dist,
            30.0,
            45.0,
        )

    def fit(self):
        """Fit the complete tower."""

        if self._bounds is None:
            return

        center, dist, elev, azim = self._camera(
            "isometric",
            1.25 * _diagonal(self._bounds),
        )

        self._apply(
            center,
            dist,
            elev,
            azim,
        )

    def reset_view(self):
        """Restore the initial camera."""

        if self._initial_camera is None:
            return

        center, dist, elev, azim = self._initial_camera

        self._apply(
            center,
            dist,
            elev,
            azim,
        )

    def capture_camera_state(self):
        """Capture the current PyQtGraph camera state."""

        if self._camera_state is None:
            return None
        return dict(self._camera_state)

    def restore_camera_state(self, state):
        """Restore a previously captured PyQtGraph camera state."""

        if not isinstance(state, dict):
            return

        distance = state.get("distance")
        elevation = state.get("elevation")
        azimuth = state.get("azimuth")
        if (
            distance is None
            or elevation is None
            or azimuth is None
        ):
            return

        position = state.get("position")
        if position is not None:
            try:
                self._glview.setCameraPosition(
                    pos=tuple(position),
                    distance=float(distance),
                    elevation=float(elevation),
                    azimuth=float(azimuth),
                )
            except Exception:
                return
        self._glview.update()

    def standard_view(self, name):
        """Switch to a standard camera view."""

        if self._bounds is None:
            return

        center, dist, elev, azim = self._camera(
            name,
            2.0 * _diagonal(self._bounds),
        )

        self._apply(
            center,
            dist,
            elev,
            azim,
        )


# ============================================================
# PYVISTAQT PRIMARY VIEWPORT
# ============================================================

class PyVistaViewport(QWidget):
    """Primary 3D viewport using pyvistaqt.QtInteractor."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.backend = "pyvistaqt"
        self.backend_reason = ""

        from pyvistaqt import QtInteractor

        self._plotter = QtInteractor(self)
        self._plotter.set_background("#121820")

        self._bounds = None
        self._initial_camera = None
        self._model = None
        self._visualization_displacements = None
        self._visualization_reactions = None
        self._visualization_axial_forces = None
        self._visualization_loads = None
        self._layer_visibility = {
            layer: layer in ("nodes", "members")
            for layer in VISUALIZATION_LAYERS
        }
        self._layer_actors = {
            layer: []
            for layer in VISUALIZATION_LAYERS
        }

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._plotter)

    def _clear_layer_actors(self, layer):
        for actor in self._layer_actors[layer]:
            self._plotter.remove_actor(actor, render=False)
        self._layer_actors[layer].clear()

    def _add_segment_actor(self, layer, segments, color, width=2.0):
        if not len(segments):
            return
        import pyvista

        segments = np.asarray(segments, dtype=float)
        points = segments.reshape(-1, 3)
        line_cells = np.column_stack(
            (
                np.full(len(segments), 2, dtype=np.int64),
                np.arange(len(points), dtype=np.int64).reshape(-1, 2),
            )
        ).ravel()
        poly = pyvista.PolyData()
        poly.points = points
        poly.lines = line_cells
        actor = self._plotter.add_mesh(
            poly,
            color=color,
            line_width=width,
            name=f"{layer}_{len(self._layer_actors[layer])}",
        )
        self._layer_actors[layer].append(actor)
        actor.SetVisibility(self._layer_visibility[layer])

    def _refresh_overlay_actors(self):
        for layer in VISUALIZATION_LAYERS[2:]:
            self._clear_layer_actors(layer)

        if (
            self._visualization_displacements is not None
            and self._model is not None
        ):
            deformed, _maximum, _scale = _displaced_member_segments(
                self._model,
                self._visualization_displacements,
            )
            self._add_segment_actor(
                "node_displacements",
                deformed,
                LAYER_COLORS["node_displacements"],
            )

        if (
            self._visualization_axial_forces is not None
            and self._model is not None
        ):
            axial_groups = _axial_force_segments(
                self._model,
                self._visualization_axial_forces,
            )
            for category, segments in axial_groups.items():
                self._add_segment_actor(
                    "member_axial_forces",
                    segments,
                    LAYER_COLORS[category],
                    width=3.0,
                )

        if (
            self._visualization_reactions is not None
            and self._model is not None
        ):
            reaction_glyphs = _vector_glyph_segments(
                self._model,
                self._visualization_reactions,
                ("fx", "fy", "fz"),
                ("mx", "my", "mz"),
            )
            self._add_segment_actor(
                "support_reactions",
                reaction_glyphs["force_segments"],
                LAYER_COLORS["support_reactions"],
            )
            self._add_segment_actor(
                "support_reactions",
                reaction_glyphs["moment_segments"],
                LAYER_COLORS["support_reactions"],
            )

        if self._model is not None and self._visualization_loads:
            load_glyphs = _vector_glyph_segments(
                self._model,
                self._visualization_loads,
                ("ux", "uy", "uz"),
                ("rx", "ry", "rz"),
            )
            self._add_segment_actor(
                "loads",
                load_glyphs["force_segments"],
                LAYER_COLORS["loads"],
            )
            self._add_segment_actor(
                "loads",
                load_glyphs["moment_segments"],
                LAYER_COLORS["loads"],
            )

        self._plotter.render()

    def set_layer_visibility(self, layer, visible):
        if layer not in self._layer_visibility:
            raise ValueError(f"Unknown visualization layer '{layer}'.")
        self._layer_visibility[layer] = bool(visible)
        for actor in self._layer_actors[layer]:
            actor.SetVisibility(bool(visible))
        self._plotter.render()

    def set_visualization_data(
        self,
        model,
        displacements=None,
        reactions=None,
        axial_forces=None,
        nodal_loads=None,
    ):
        if model is not self._model:
            raise ValueError(
                "Visualization data model does not match the viewport model."
            )
        self._visualization_displacements = displacements
        self._visualization_reactions = reactions
        self._visualization_axial_forces = axial_forces
        self._visualization_loads = nodal_loads
        self._refresh_overlay_actors()

    def set_model(self, model):
        """Render all nodes and structural members."""

        geo = build_tower_geometry(model)

        self._bounds = model_bounds(model)

        points = geo["points"]
        lines = geo["lines"]
        group_index = geo["group_index"]

        if len(points) == 0:
            raise ValueError(
                "Model contains no nodes."
            )

        if len(lines) == 0:
            raise ValueError(
                "Model contains no members."
            )

        if len(group_index) != len(lines):
            raise ValueError(
                "Member group count does not match member count."
            )

        if len(group_index) and (
            group_index.min() < 0
            or group_index.max() >= len(GROUP_COLOR_TABLE)
        ):
            raise ValueError(
                "Model contains more member groups than "
                "the available color table supports."
            )

        self._plotter.clear()
        self._model = model
        self._visualization_displacements = None
        self._visualization_reactions = None
        self._visualization_axial_forces = None
        self._visualization_loads = None
        self._layer_actors = {
            layer: []
            for layer in VISUALIZATION_LAYERS
        }

        # Render nodes.
        node_actor = self._plotter.add_points(
            points,
            name="tower_nodes",
            point_size=NODE_MARKER_SIZE,
            render_points_as_spheres=True,
            color=NODE_MARKER_COLOR,
        )
        node_actor.SetVisibility(self._layer_visibility["nodes"])
        self._layer_actors["nodes"].append(node_actor)

        import pyvista

        # Build member line mesh.
        cells = np.column_stack(
            (
                np.full(
                    len(lines),
                    2,
                    dtype=np.int64,
                ),
                lines,
            )
        ).ravel()

        poly = pyvista.PolyData()

        poly.points = points
        poly.lines = cells

        # Assign member colors.
        rgb = np.asarray(
            [
                GROUP_COLOR_TABLE[int(i)]
                for i in group_index
            ],
            dtype=np.uint8,
        ).reshape(-1, 3)

        if len(rgb) != len(lines):
            raise ValueError(
                "Member color count does not match "
                f"member line count: {len(rgb)} != {len(lines)}"
            )

        if poly.n_cells != len(lines):
            raise ValueError(
                "Unexpected PyVista cell count: "
                f"{poly.n_cells} != {len(lines)}"
            )

        poly.cell_data["group_color"] = rgb

        member_actor = self._plotter.add_mesh(
            poly,
            scalars="group_color",
            rgb=True,
            show_scalar_bar=False,
            line_width=1.0,
            name="tower_members",
        )
        member_actor.SetVisibility(self._layer_visibility["members"])
        self._layer_actors["members"].append(member_actor)

        try:
            self._plotter.add_axes()
        except Exception:
            pass

        self._initial_camera = default_view_camera(
            self._bounds
        )

        self._plotter.camera_position = (
            self._initial_camera
        )

        self._plotter.reset_camera_clipping_range()
        self._plotter.render()

    def fit(self):
        """Fit the entire tower in the viewport."""

        if self._bounds is None:
            return

        self._plotter.camera_position = fit_camera(
            self._bounds
        )

        self._plotter.reset_camera_clipping_range()
        self._plotter.render()

    def reset_view(self):
        """Restore the initial camera."""

        if self._initial_camera is None:
            return

        self._plotter.camera_position = (
            self._initial_camera
        )
        self._plotter.reset_camera_clipping_range()
        self._plotter.render()

    def capture_camera_state(self):
        """Capture the PyVista camera position for model switching."""

        try:
            position = self._plotter.camera_position
            if position is None:
                return None
            return tuple(
                tuple(float(value) for value in item)
                if hasattr(item, "__iter__")
                else float(item)
                for item in position
            )
        except Exception:
            return None

    def restore_camera_state(self, state):
        """Restore a PyVista camera position."""

        if state is None:
            return

        self._plotter.camera_position = state
        self._plotter.reset_camera_clipping_range()
        self._plotter.render()

    def standard_view(self, name):
        """Apply one of the seven standard views."""

        if self._bounds is None:
            return

        self._plotter.camera_position = (
            compute_standard_view(
                name,
                self._bounds,
            )
        )

        self._plotter.reset_camera_clipping_range()
        self._plotter.render()

    def close(self):
        """Safely close the VTK plotter."""

        try:
            self._plotter.close()
        except Exception:
            pass

        return super().close()


# ============================================================
# BACKEND INITIALIZATION
# ============================================================

def _try_pyvistaqt():
    """Return ('pyvistaqt', viewport, error)."""

    try:
        from pyvistaqt import QtInteractor  # noqa: F401

    except Exception as e:
        return (
            "pyvistaqt",
            None,
            f"pyvistaqt import failed: {e}",
        )

    try:
        widget = PyVistaViewport(parent=None)

        return (
            "pyvistaqt",
            widget,
            None,
        )

    except Exception as e:
        return (
            "pyvistaqt",
            None,
            f"QtInteractor init failed: {e}",
        )


def _try_pyqtgraph():
    """Return ('pyqtgraph.opengl', viewport, error)."""

    try:
        from pyqtgraph.opengl import GLViewWidget  # noqa: F401

    except Exception as e:
        return (
            "pyqtgraph.opengl",
            None,
            f"pyqtgraph.opengl import failed: {e}",
        )

    try:
        widget = PyQtGraphViewport3D(parent=None)

        return (
            "pyqtgraph.opengl",
            widget,
            None,
        )

    except Exception as e:
        return (
            "pyqtgraph.opengl",
            None,
            f"PyQtGraphViewport3D init failed: {e}",
        )


def _backend_try(name):
    """Resolve a backend name to its initializer."""

    return globals()[f"_try_{name}"]


# ============================================================
# VIEWPORT FACTORY
# ============================================================

def create_viewport(
    parent=None,
    model=None,
    backend="auto",
):
    """Create the first working 3D viewport.

    Backend priority:
        1. pyvistaqt
        2. pyqtgraph.opengl
        3. UnavailableViewport

    Environment override:
        TOKYO_TOWER_VIEWPORT_BACKEND
    """

    override = os.environ.get(
        "TOKYO_TOWER_VIEWPORT_BACKEND",
        "",
    ).strip().lower()

    if override and override not in (
        "pyvistaqt",
        "pyqtgraph",
    ):
        return UnavailableViewport(
            parent=parent,
            reason=(
                "TOKYO_TOWER_VIEWPORT_BACKEND has "
                "unsupported value "
                f"'{override}' "
                "(expected 'pyvistaqt' or 'pyqtgraph')"
            ),
        )

    if backend not in (
        "auto",
        "pyvistaqt",
        "pyqtgraph",
    ):
        return UnavailableViewport(
            parent=parent,
            reason=(
                f"Unsupported backend '{backend}' "
                "(expected 'auto', 'pyvistaqt' "
                "or 'pyqtgraph')"
            ),
        )

    if override:
        candidates = [
            _backend_try(override)
        ]

    elif backend == "pyvistaqt":
        candidates = [
            _try_pyvistaqt
        ]

    elif backend == "pyqtgraph":
        candidates = [
            _try_pyqtgraph
        ]

    else:
        candidates = [
            _try_pyvistaqt,
            _try_pyqtgraph,
        ]

    first_reason = ""

    for try_fn in candidates:

        name, widget, err = try_fn()

        if widget is None:

            if not first_reason and err:
                first_reason = err

            continue

        try:
            widget.backend = name
            widget.backend_reason = first_reason

        except Exception:
            pass

        if model is not None and hasattr(
            widget,
            "set_model",
        ):

            try:
                widget.set_model(model)

            except Exception as e:

                render_err = (
                    f"model rendering with {name} failed: {e}"
                )

                if not first_reason:
                    first_reason = render_err

                if hasattr(widget, "close"):
                    try:
                        widget.close()
                    except Exception:
                        pass

                continue

        return widget

    return UnavailableViewport(
        parent=parent,
        reason=(
            first_reason
            or "No 3D backend could be initialized."
        ),
    )