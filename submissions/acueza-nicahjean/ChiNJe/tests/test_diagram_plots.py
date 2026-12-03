import pytest

from core.api import analyze_with_loads
from core.demo_models import build_portal_frame_demo, portal_frame_demo_loads
from core.diagram_plots import export_frame_diagram_png


@pytest.fixture(scope="module")
def data():
    model = build_portal_frame_demo()
    res = analyze_with_loads(model, nodal_loads=portal_frame_demo_loads(),
                             case_id="PLOT_TEST")
    return model, res


@pytest.mark.parametrize("action", ["moment_y", "shear_z", "axial"])
def test_diagram_png_written(data, tmp_path, action):
    model, res = data
    p = export_frame_diagram_png(model, res, tmp_path / f"{action}.png",
                                 action=action)
    assert p.read_bytes()[:4] == b"\x89PNG"


def test_unknown_action_rejected(data, tmp_path):
    model, res = data
    with pytest.raises(ValueError):
        export_frame_diagram_png(model, res, tmp_path / "x.png",
                                 action="bogus")