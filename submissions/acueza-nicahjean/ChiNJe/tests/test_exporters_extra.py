import dataclasses

import ezdxf
import pytest

from core.api import analyze_with_loads
from core.demo_models import build_portal_frame_demo, portal_frame_demo_loads
from core.exporters_extra import (export_all, export_dxf, export_html,
                                  export_pdf, export_png)
from core.results import MOCK_WARNING


@pytest.fixture(scope="module")
def data():
    model = build_portal_frame_demo()
    res = analyze_with_loads(model, nodal_loads=portal_frame_demo_loads(),
                             case_id="EXPORT_TEST")
    return model, res


def test_dxf_has_one_line_per_member(data, tmp_path):
    model, _ = data
    p = export_dxf(model, tmp_path / "m.dxf")
    doc = ezdxf.readfile(str(p))
    lines = [e for e in doc.modelspace() if e.dxftype() == "LINE"]
    assert len(lines) == len(model.members)


def test_png_is_png(data, tmp_path):
    model, res = data
    p = export_png(model, tmp_path / "v.png", res)
    assert p.read_bytes()[:4] == b"\x89PNG"


def test_html_contains_case_and_banner(data, tmp_path):
    model, res = data
    p = export_html(model, res, tmp_path / "r.html")
    text = p.read_text(encoding="utf-8")
    assert "EXPORT_TEST" in text
    assert "Not a verified analysis" in text


def test_html_flags_mock_results(data, tmp_path):
    model, res = data
    mock = dataclasses.replace(res, warnings=[MOCK_WARNING])
    p = export_html(model, mock, tmp_path / "mock.html")
    assert "MOCK RESULTS" in p.read_text(encoding="utf-8")


def test_pdf_is_pdf(data, tmp_path):
    model, res = data
    p = export_pdf(model, res, tmp_path / "r.pdf")
    assert p.read_bytes()[:4] == b"%PDF"
    assert p.stat().st_size > 1000


def test_export_all_writes_four_files(data, tmp_path):
    model, res = data
    out = export_all(model, res, tmp_path / "exports")
    assert set(out) == {"png", "dxf", "html", "pdf"}
    assert all(p.exists() and p.stat().st_size > 0 for p in out.values())