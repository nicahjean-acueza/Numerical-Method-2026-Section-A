"""B-D1 tests: Tokyo Tower 3D viewport and GUI integration.

These tests verify tower geometry, camera views, viewport backends,
GUI integration, and mock analysis-result presentation.

Analysis results remain explicitly marked as MOCK RESULTS.
They must not be interpreted as real structural analysis.

Contract that Stage 3/4 must satisfy:
  gui.viewport:
    STANDARD_VIEWS (7 names)
    build_tower_geometry(model) -> dict with keys
        points(505,3), lines(1941,2), group_index(1941,), group_names(13)
    compute_standard_view(name, bounds) -> (position, focal_point, view_up)
    default_view_camera(bounds), fit_camera(bounds)
    _try_pyvistaqt() and _try_pyqtgraph() -> (backend, widget_or_None, err_or_None)
    create_viewport(parent=None, model=None, backend="auto")
    PyVistaViewport, PyQtGraphViewport3D, UnavailableViewport
  gui.main_window.TokyoTowerMainWindow(viewport_factory=None):
    attributes nodes_table, members_table, status_label, counts_label,
    result_banner, viewport, model, results
    methods load_model, fit, reset_view, standard_view(name), analyze
    an Analyze QPushButton wired to analyze().
"""

import importlib
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest
from PyQt6.QtWidgets import QPushButton, QWidget

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Model bounds from validation.json: X/Y in [-40, 40] m, Z in [0, 333] m.
BOUNDS = ((-40.0, -40.0, 0.0), (40.0, 40.0, 333.0))
STANDARD_VIEWS = (
    "front", "back", "left", "right", "top", "bottom", "isometric",
)
EXPECTED_GROUP_COUNT = 13


def load_vp():
    """Deferred import: keeps collection alive while gui/viewport.py is absent."""
    return importlib.import_module("gui.viewport")


def build_real_model():
    from core.importer import build_model
    return build_model()


class _FakeWidget:
    """GL-free stand-in for a backend GL widget; identity is what matters."""

    backend = None
    backend_reason = None


class StubViewport(QWidget):
    """Injectable viewport implementing the viewport contract (no GL)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.backend = "stub"
        self.backend_reason = ""
        self.calls = []
        self.node_count_value = 0
        self.member_count_value = 0

    def set_model(self, model):
        self.calls.append("set_model")
        self.node_count_value = len(model.nodes)
        self.member_count_value = len(model.members)

    def fit(self):
        self.calls.append("fit")

    def reset_view(self):
        self.calls.append("reset_view")

    def standard_view(self, name):
        self.calls.append(("standard_view", name))


def make_fake_results(model, mock=True):
    """An AnalysisResults for the real imported model, mock or clean."""
    from core.mock_results import make_mock_results
    from core.results import AnalysisResults

    if mock:
        return make_mock_results(
            [n.node_id for n in model.nodes],
            [m.member_id for m in model.members],
            [s.node_id for s in model.supports],
            z_by_node={n.node_id: n.z for n in model.nodes},
            case_id="LC1",
        )
    return AnalysisResults(
        run_id="REAL-RUN",
        case_id="LC1",
        solver_used="own_lu",
        max_displacement=0.0123,
        max_node_id=1,
        equilibrium_error=1.2e-10,
        warnings=["clean run"],
        stale=False,
    )


class TestGeometry:
    """Real imported geometry: 505 points, 1,941 member lines, 13 colors."""

    def test_geometry_505_points_1941_lines(self):
        vp = load_vp()
        model = build_real_model()
        geo = vp.build_tower_geometry(model)

        points = np.asarray(geo["points"], dtype=float)
        lines = np.asarray(geo["lines"], dtype=int)
        group_index = np.asarray(geo["group_index"], dtype=int)

        assert points.shape == (505, 3), f"points shape {points.shape}"
        assert lines.shape == (1941, 2), f"lines shape {lines.shape}"
        assert group_index.shape == (1941,), f"group_index shape {group_index.shape}"
        assert np.all(np.isfinite(points)), "non-finite point coordinates"

        index = {n.node_id: i for i, n in enumerate(model.nodes)}
        assert len(index) == 505
        for i, n in enumerate(model.nodes):
            assert np.allclose(points[i], (n.x, n.y, n.z)), f"point {i} vs node {n.node_id}"
        for k, m in enumerate(model.members):
            assert lines[k][0] == index[m.start_node], f"member {m.member_id} start"
            assert lines[k][1] == index[m.end_node], f"member {m.member_id} end"

    def test_geometry_node_points_are_unique_markers(self):
        """The 505 node points are unique locations: the viewport node markers."""
        vp = load_vp()
        model = build_real_model()
        geo = vp.build_tower_geometry(model)
        points = np.asarray(geo["points"], dtype=float)
        rounded = {tuple(np.round(p, 6)) for p in points}
        assert len(rounded) == 505, f"expected 505 unique node markers, got {len(rounded)}"

    def test_geometry_13_groups_colored(self):
        vp = load_vp()
        model = build_real_model()
        geo = vp.build_tower_geometry(model)

        names = list(geo["group_names"])
        assert len(names) == EXPECTED_GROUP_COUNT, f"group_names {names}"
        assert names == sorted(names), "group_names must be sorted"
        assert set(names) == {m.group for m in model.members}

        group_index = np.asarray(geo["group_index"], dtype=int)
        name_to_i = {name: i for i, name in enumerate(names)}
        for k, m in enumerate(model.members):
            assert group_index[k] == name_to_i[m.group], f"member {m.member_id}"
        assert set(int(x) for x in group_index) == set(range(EXPECTED_GROUP_COUNT))


class TestVisualizationGeometry:
    def test_node_markers_use_large_high_contrast_style(self):
        vp = load_vp()

        assert vp.NODE_MARKER_SIZE >= 7.0
        assert vp.NODE_MARKER_COLOR == "#EAF7FF"

    def test_axial_force_segments_distinguish_sign_and_exact_zero(self):
        vp = load_vp()
        from core.demo_models import build_portal_frame_demo

        model = build_portal_frame_demo()
        results = {
            1: SimpleNamespace(axial_i=1000.0, axial_j=1000.0),
            2: SimpleNamespace(axial_i=-500.0, axial_j=-500.0),
            3: SimpleNamespace(axial_i=0.0, axial_j=0.0),
        }

        groups = vp._axial_force_segments(model, results)

        assert len(groups["tension"]) == 1
        assert len(groups["compression"]) == 1
        assert len(groups["zero"]) == 1

    def test_axial_force_does_not_infer_along_member_variation(self):
        vp = load_vp()
        from core.demo_models import build_portal_frame_demo

        model = build_portal_frame_demo()
        results = {
            1: SimpleNamespace(axial_i=1000.0, axial_j=900.0),
            2: SimpleNamespace(axial_i=0.0, axial_j=0.0),
            3: SimpleNamespace(axial_i=0.0, axial_j=0.0),
        }

        with pytest.raises(ValueError, match="varying member-force"):
            vp._axial_force_segments(model, results)

    def test_nodal_load_glyphs_use_input_components_and_display_scaling(self):
        vp = load_vp()
        from core.demo_models import build_portal_frame_demo

        model = build_portal_frame_demo()
        glyphs = vp._vector_glyph_segments(
            model,
            {2: {"ux": 20000.0}},
            ("ux", "uy", "uz"),
            ("rx", "ry", "rz"),
        )

        assert glyphs["max_force"] == 20000.0
        assert glyphs["max_moment"] == 0.0
        assert glyphs["force_segments"].shape == (3, 2, 3)
        assert glyphs["moment_segments"].shape == (0, 2, 3)
        assert np.all(np.isfinite(glyphs["force_segments"]))

    def test_displacement_geometry_reports_visual_scale(self):
        vp = load_vp()
        from core.demo_models import build_portal_frame_demo

        model = build_portal_frame_demo()
        results = {
            node.node_id: SimpleNamespace(
                ux=0.01 if node.node_id == 2 else 0.0,
                uy=0.0,
                uz=0.0,
            )
            for node in model.nodes
        }

        segments, maximum, scale = vp._displaced_member_segments(
            model,
            results,
        )

        assert maximum == 0.01
        assert scale > 0.0
        assert segments.shape == (len(model.members), 2, 3)
        assert np.all(np.isfinite(segments))


class TestStandardViews:
    """The seven standard camera views and the Reset/Fit distinction."""

    @staticmethod
    def _center():
        return np.mean(np.asarray(BOUNDS, dtype=float), axis=0)

    def test_standard_views_all_distinct(self):
        vp = load_vp()
        assert tuple(vp.STANDARD_VIEWS) == STANDARD_VIEWS
        specs = {
            name: vp.compute_standard_view(name, BOUNDS)
            for name in STANDARD_VIEWS
        }
        positions = {
            name: tuple(np.round(spec[0], 6)) for name, spec in specs.items()
        }
        assert len(positions) == 7
        assert len(set(positions.values())) == 7, "all camera positions must differ"

    def test_standard_view_orientations(self):
        vp = load_vp()
        center = self._center()
        for name in STANDARD_VIEWS:
            pos, foc, up = (np.asarray(x, dtype=float)
                            for x in vp.compute_standard_view(name, BOUNDS))
            assert np.allclose(foc, center), f"{name}: focal must be model centre"
            sight = foc - pos
            assert np.linalg.norm(sight) > 0.0, f"{name}: degenerate camera"
            assert np.isclose(np.dot(sight, up), 0.0, atol=1e-6), \
                f"{name}: view_up not perpendicular to sight"

            if name == "isometric":
                assert np.all(np.abs(sight) > 1.0), f"{name}: not off-axis"
                # Consistent standard isometric: sight ~ (-1, +1, -1), so the
                # up vector must be perpendicular to it: up ~ (1, 1, 0).
                assert np.sign(sight[0]) < 0 and np.sign(sight[1]) > 0 \
                    and np.sign(sight[2]) < 0, f"{name}: wrong corner"
                assert np.allclose(
                    up, [1.0 / np.sqrt(2.0), 1.0 / np.sqrt(2.0), 0.0]
                ), f"{name}: wrong up vector"
                continue

            axis = int(np.argmax(np.abs(sight)))
            sign = np.sign(sight[axis])
            if name == "front":
                assert axis == 1 and sign < 0 and np.allclose(up, [0.0, 0.0, 1.0])
            elif name == "back":
                assert axis == 1 and sign > 0 and np.allclose(up, [0.0, 0.0, 1.0])
            elif name == "right":
                assert axis == 0 and sign < 0 and np.allclose(up, [0.0, 0.0, 1.0])
            elif name == "left":
                assert axis == 0 and sign > 0 and np.allclose(up, [0.0, 0.0, 1.0])
            elif name == "top":
                assert axis == 2 and sign < 0 and np.allclose(up, [0.0, 1.0, 0.0])
            elif name == "bottom":
                assert axis == 2 and sign > 0 and np.allclose(up, [0.0, 1.0, 0.0])
            else:
                raise AssertionError(f"unexpected view {name}")

    def test_reset_restores_initial_view_distinct_from_fit(self):
        vp = load_vp()
        center = self._center()
        initial = vp.default_view_camera(BOUNDS)
        fitted = vp.fit_camera(BOUNDS)

        assert np.allclose(initial[1], center), "initial: focal must be centre"
        assert np.allclose(fitted[1], center), "fit: focal must be centre"
        assert np.allclose(initial[2], [0.0, 0.0, 1.0]), "initial up"
        delta = np.linalg.norm(np.asarray(initial[0], dtype=float)
                               - np.asarray(fitted[0], dtype=float))
        assert delta > 1.0, "Reset camera must differ from Fit camera"

class TestBackendChain:
    """Factory fallback on import AND widget-initialization failure."""

    def test_auto_uses_pyvistaqt(self, monkeypatch):
        vp = load_vp()
        w = _FakeWidget()
        monkeypatch.setattr(vp, "_try_pyvistaqt",
                            lambda: ("pyvistaqt", w, None))
        monkeypatch.setattr(vp, "_try_pyqtgraph",
                            lambda: ("pyqtgraph.opengl", _FakeWidget(), None))
        created = vp.create_viewport(backend="auto")
        assert created is w
        assert created.backend == "pyvistaqt"
        assert created.backend_reason == ""

    def test_fallback_on_import_error(self, monkeypatch):
        vp = load_vp()
        w2 = _FakeWidget()
        monkeypatch.setattr(vp, "_try_pyvistaqt",
                            lambda: ("pyvistaqt", None,
                                     "ImportError: no module named pyvistaqt"))
        monkeypatch.setattr(vp, "_try_pyqtgraph",
                            lambda: ("pyqtgraph.opengl", w2, None))
        created = vp.create_viewport(backend="auto")
        assert created is w2
        assert created.backend == "pyqtgraph.opengl"
        assert "pyvistaqt" in created.backend_reason

    def test_fallback_on_qtinteractor_init_failure(self, monkeypatch):
        vp = load_vp()
        w2 = _FakeWidget()
        reason = "QtInteractor init failed: no GL context"
        monkeypatch.setattr(vp, "_try_pyvistaqt",
                            lambda: ("pyvistaqt", None, reason))
        monkeypatch.setattr(vp, "_try_pyqtgraph",
                            lambda: ("pyqtgraph.opengl", w2, None))
        created = vp.create_viewport(backend="auto")
        assert created is w2
        assert created.backend == "pyqtgraph.opengl"
        assert "QtInteractor init failed" in created.backend_reason

    def test_unavailable_when_both_3d_fail_preserves_original_reason(self, monkeypatch, qtbot):
        vp = load_vp()
        monkeypatch.setattr(vp, "_try_pyvistaqt",
                            lambda: ("pyvistaqt", None, "PYV-ORIGINAL-BOOM"))
        monkeypatch.setattr(vp, "_try_pyqtgraph",
                            lambda: ("pyqtgraph.opengl", None, "PYG-SECONDARY-BOOM"))
        created = vp.create_viewport(backend="auto")
        assert isinstance(created, vp.UnavailableViewport)
        assert created.backend == "unavailable"
        assert created.backend_reason == "PYV-ORIGINAL-BOOM"

    def test_env_override_forces_pyqtgraph(self, monkeypatch):
        vp = load_vp()
        w = _FakeWidget()
        monkeypatch.setattr(
            vp, "_try_pyvistaqt",
            lambda: (_ for _ in ()).throw(AssertionError("pyvistaqt must not be called")),
        )
        monkeypatch.setattr(vp, "_try_pyqtgraph",
                            lambda: ("pyqtgraph.opengl", w, None))
        monkeypatch.setenv("TOKYO_TOWER_VIEWPORT_BACKEND", "pyqtgraph")
        created = vp.create_viewport(backend="auto")
        assert created is w
        assert created.backend == "pyqtgraph.opengl"

    def test_unavailable_viewport_truthful_and_non_crashing(self, qtbot):
        vp = load_vp()
        w = vp.UnavailableViewport(parent=None, reason="WEIRD-DRIVER-BOOM")
        qtbot.addWidget(w)
        assert w.backend == "unavailable"
        assert w.backend_reason == "WEIRD-DRIVER-BOOM"
        w.fit()
        w.reset_view()
        w.standard_view("top")
        assert "WEIRD-DRIVER-BOOM" in w.text()


class TestMainWindow:
    """Main window: preserved tables, viewport wiring, Analyze state machine."""

    @staticmethod
    def _mw():
        return importlib.import_module("gui.main_window")

    @staticmethod
    def _open(mw, qtbot):
        win = mw.TokyoTowerMainWindow(
            viewport_factory=lambda parent: StubViewport(parent)
        )
        qtbot.addWidget(win)
        return win

    def test_window_opens_with_stub_viewport(self, qtbot):
        win = self._open(self._mw(), qtbot)
        for attr in ("nodes_table", "members_table", "status_label",
                     "counts_label", "load_model", "viewport",
                     "model", "results", "result_banner"):
            assert hasattr(win, attr), f"missing window attribute {attr}"
        assert win.viewport.node_count_value == 505
        assert win.viewport.member_count_value == 1941

    def test_no_banner_before_analyze(self, qtbot):
        win = self._open(self._mw(), qtbot)
        assert win.result_banner.isHidden()

    def test_analyze_button_exists(self, qtbot):
        win = self._open(self._mw(), qtbot)
        buttons = [b for b in win.findChildren(QPushButton)
                   if b.text().strip().lower() == "analyze"]
        assert len(buttons) == 1, f"exactly one Analyze button expected, got {len(buttons)}"

    def test_toolbar_buttons_map_to_viewport_methods(self, qtbot):
        win = self._open(self._mw(), qtbot)
        win.fit()
        win.reset_view()
        win.standard_view("top")
        win.standard_view("isometric")
        calls = win.viewport.calls
        assert calls == ["fit", "reset_view",
                         ("standard_view", "top"),
                         ("standard_view", "isometric")]

    def test_analyze_mock_success_shows_red_banner(self, qtbot, monkeypatch):
        mw = self._mw()
        win = self._open(mw, qtbot)
        fake = make_fake_results(win.model, mock=True)
        monkeypatch.setattr(mw, "analyze", lambda mdl, **kw: fake)
        win.analyze()
        assert win.results is fake
        assert "LC1" in win.status_label.text()
        assert "MOCK" in win.status_label.text().upper()
        assert not win.result_banner.isHidden()
        assert "MOCK" in win.result_banner.text().upper()
        assert "NOT A REAL" in win.result_banner.text().upper()

    def test_analyze_real_results_hide_banner(self, qtbot, monkeypatch):
        mw = self._mw()
        win = self._open(mw, qtbot)
        fake = make_fake_results(win.model, mock=False)
        monkeypatch.setattr(mw, "analyze", lambda mdl, **kw: fake)
        win.analyze()
        assert win.results is fake
        assert "own_lu" in win.status_label.text()
        assert win.result_banner.isHidden()

    def test_analyze_failure_before_first_success(self, qtbot, monkeypatch):
        mw = self._mw()
        win = self._open(mw, qtbot)
        assert win.results is None

        def boom(model, **kw):
            raise RuntimeError("kaboom-first")

        monkeypatch.setattr(mw, "analyze", boom)
        win.analyze()
        assert win.results is None
        assert "failed" in win.status_label.text().lower()
        assert "kaboom-first" in win.status_label.text()
        assert not win.result_banner.isHidden()
        assert "failed" in win.result_banner.text().lower()

    def test_analyze_failure_after_success_clears_old_results(self, qtbot, monkeypatch):
        mw = self._mw()
        win = self._open(mw, qtbot)
        ok = make_fake_results(win.model, mock=True)
        monkeypatch.setattr(mw, "analyze", lambda mdl, **kw: ok)
        win.analyze()
        assert win.results is ok

        def boom(model, **kw):
            raise ValueError("kaboom-after")

        monkeypatch.setattr(mw, "analyze", boom)
        win.analyze()
        assert win.results is None, "old results must be cleared on failure"
        assert "failed" in win.status_label.text().lower()
        assert "kaboom-after" in win.status_label.text()
        assert not win.result_banner.isHidden()

    def test_analyze_missing_model_does_not_call_api(self, qtbot, monkeypatch):
        mw = self._mw()
        win = self._open(mw, qtbot)
        calls = {"n": 0}

        def spy(model, **kw):
            calls["n"] += 1
            return make_fake_results(model, mock=True)

        monkeypatch.setattr(mw, "analyze", spy)
        win.model = None
        win.analyze()
        assert calls["n"] == 0, "core.api.analyze must not be called without a model"
        assert "failed" in win.status_label.text().lower()
        assert "no model" in win.status_label.text().lower()


class TestReliabilityFixes:
    """Stage 3.1: resizing layout, backend validation, render-error handling."""

    def test_pyqtgraph_viewport_has_resizing_layout(self, qtbot):
        vp = load_vp()

        class FakeGLViewWidget(QWidget):
            def setCameraPosition(self, **kw):
                pass

            def update(self):
                pass

        widget = vp.PyQtGraphViewport3D(parent=None, _glview=FakeGLViewWidget())
        qtbot.addWidget(widget)
        layout = widget.layout()
        assert layout is not None, "PyQtGraphViewport3D must own a layout"
        assert layout.count() == 1, "layout must contain exactly the GL viewport"
        assert layout.itemAt(0).widget() is widget._glview

    def test_invalid_env_backend_returns_unavailable(self, qtbot, monkeypatch):
        vp = load_vp()
        monkeypatch.setenv("TOKYO_TOWER_VIEWPORT_BACKEND", "not-a-backend")
        created = vp.create_viewport(backend="auto")
        assert isinstance(created, vp.UnavailableViewport)
        assert created.backend == "unavailable"
        assert "TOKYO_TOWER_VIEWPORT_BACKEND" in created.backend_reason
        assert "not-a-backend" in created.backend_reason

    def test_invalid_backend_argument_returns_unavailable(self, qtbot):
        vp = load_vp()
        created = vp.create_viewport(backend="bogus")
        assert isinstance(created, vp.UnavailableViewport)
        assert "bogus" in created.backend_reason

    def test_model_render_failure_falls_back_with_original_reason(self, monkeypatch):
        vp = load_vp()
        model = build_real_model()

        class BadWidget:
            backend = None
            backend_reason = None

            def set_model(self, model):
                raise RuntimeError("render-boom-primary")

        class GoodWidget:
            backend = None
            backend_reason = None

            def set_model(self, model):
                self.received_model = model

        bad = BadWidget()
        good = GoodWidget()
        monkeypatch.setattr(vp, "_try_pyvistaqt",
                            lambda: ("pyvistaqt", bad, None))
        monkeypatch.setattr(vp, "_try_pyqtgraph",
                            lambda: ("pyqtgraph.opengl", good, None))
        created = vp.create_viewport(model=model, backend="auto")
        assert created is good
        assert created.backend == "pyqtgraph.opengl"
        assert created.received_model is model
        assert "render-boom-primary" in created.backend_reason

    def test_model_render_failure_all_backends_unavailable(self, qtbot, monkeypatch):
        vp = load_vp()
        model = build_real_model()

        class BadWidget:
            backend = None
            backend_reason = None

            def set_model(self, model):
                raise RuntimeError("render-fails-everywhere")

        monkeypatch.setattr(vp, "_try_pyvistaqt",
                            lambda: ("pyvistaqt", BadWidget(), None))
        monkeypatch.setattr(vp, "_try_pyqtgraph",
                            lambda: ("pyqtgraph.opengl", BadWidget(), None))
        created = vp.create_viewport(model=model, backend="auto")
        assert isinstance(created, vp.UnavailableViewport)
        assert "render-fails-everywhere" in created.backend_reason
