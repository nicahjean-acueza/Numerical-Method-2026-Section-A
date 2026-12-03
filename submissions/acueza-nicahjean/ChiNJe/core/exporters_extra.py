"""DXF, PNG, HTML and PDF exporters. No Qt imports.

Internal units: N, m. Reports show kN and mm.
Educational output from a student solver.
"""
from __future__ import annotations

import html
import re
import tempfile
from pathlib import Path

from core.results import MOCK_WARNING

DEFAULT_BANNER = ("Educational output from a student solver. "
                  "Not a verified analysis or safety assessment.")
TOP_MEMBERS = 20


def _coords(model):
    return {n.node_id: (n.x, n.y, n.z) for n in model.nodes}


def _notes(model, results=None):
    notes = [str(model.metadata.get("banner", DEFAULT_BANNER))]
    if results is not None:
        if results.is_mock:
            notes.append(MOCK_WARNING)
        if results.stale:
            notes.append("STALE: results do not match the current model.")
        notes.extend(str(w) for w in results.warnings if "MOCK" not in w)
    return notes


def _layer_name(group):
    return re.sub(r"[^A-Za-z0-9_$-]", "_", str(group))[:200] or "0"


def _prepare(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


# ---------------------------------------------------------------- DXF
def export_dxf(model, path):
    """3D LINE per member, one layer per member group."""
    import ezdxf

    path = _prepare(path)
    xyz = _coords(model)
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for name in {_layer_name(m.group) for m in model.members} | {"NOTES"}:
        if name not in doc.layers:
            doc.layers.add(name)
    for m in model.members:
        msp.add_line(xyz[m.start_node], xyz[m.end_node],
                     dxfattribs={"layer": _layer_name(m.group)})
    xs = [p[0] for p in xyz.values()]
    ys = [p[1] for p in xyz.values()]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
    msp.add_text(
        _notes(model)[0], height=span * 0.01,
        dxfattribs={"layer": "NOTES",
                    "insert": (min(xs), min(ys) - span * 0.05, 0.0)})
    doc.saveas(str(path))
    return path


# ---------------------------------------------------------------- PNG
def export_png(model, path, results=None, deformed_scale=None, dpi=150):
    """3D view of the model; deformed shape in red if results are given."""
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from mpl_toolkits.mplot3d.art3d import Line3DCollection

    path = _prepare(path)
    xyz = _coords(model)
    segs = np.array([(xyz[m.start_node], xyz[m.end_node])
                     for m in model.members], dtype=float)

    fig = Figure(figsize=(8, 10), dpi=dpi)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Line3DCollection(segs, colors="0.55", linewidths=0.4))

    pts = np.array(list(xyz.values()), dtype=float)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    span = hi - lo
    span = np.maximum(span, 0.05 * max(float(span.max()), 1.0))
    mid = (lo + hi) / 2.0

    title = model.name
    if results is not None and results.nodes:
        disp = {nid: (r.ux, r.uy, r.uz) for nid, r in results.nodes.items()}
        biggest = max((max(abs(c) for c in d) for d in disp.values()),
                      default=0.0)
        if deformed_scale is None:
            deformed_scale = (0.05 * float(span.max()) / biggest
                              if biggest > 0 else 1.0)

        def moved(nid):
            d = disp.get(nid, (0.0, 0.0, 0.0))
            return tuple(c + deformed_scale * u
                         for c, u in zip(xyz[nid], d))

        dsegs = np.array([(moved(m.start_node), moved(m.end_node))
                          for m in model.members], dtype=float)
        ax.add_collection3d(Line3DCollection(
            dsegs, colors="tab:red", linewidths=0.6))
        title += (f"\nCase {results.case_id}; deformed shape (red) "
                  f"x{deformed_scale:.3g}")

    ax.set_xlim(mid[0] - span[0] / 2, mid[0] + span[0] / 2)
    ax.set_ylim(mid[1] - span[1] / 2, mid[1] + span[1] / 2)
    ax.set_zlim(mid[2] - span[2] / 2, mid[2] + span[2] / 2)
    ax.set_box_aspect(tuple(float(s) for s in span))
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_zlabel("Z (m)")
    ax.view_init(elev=20, azim=-60)
    ax.set_title(title, fontsize=10)
    fig.text(0.5, 0.01, _notes(model, results)[0], ha="center", fontsize=7)
    fig.savefig(str(path), dpi=dpi)
    return path


# ------------------------------------------------------------- tables
def _tables(results):
    reactions = [[str(nid), f"{r.fx/1e3:.4g}", f"{r.fy/1e3:.4g}",
                  f"{r.fz/1e3:.4g}", f"{r.mx/1e3:.4g}", f"{r.my/1e3:.4g}",
                  f"{r.mz/1e3:.4g}"]
                 for nid, r in sorted(results.reactions.items())]
    ranked = sorted(results.members.items(),
                    key=lambda kv: -abs(kv[1].axial_i))[:TOP_MEMBERS]
    members = [[str(mid), f"{m.axial_i/1e3:.4g}", f"{m.axial_j/1e3:.4g}"]
               for mid, m in ranked]
    return reactions, members


REACTION_HEAD = ["Node", "Fx (kN)", "Fy (kN)", "Fz (kN)",
                 "Mx (kN.m)", "My (kN.m)", "Mz (kN.m)"]
MEMBER_HEAD = ["Member", "Axial i (kN)", "Axial j (kN)"]


def _summary_lines(model, results):
    lines = [f"Model: {model.name}",
             f"Nodes: {len(model.nodes)}   Members: {len(model.members)}",
             f"Case: {results.case_id}   Run: {results.run_id}",
             f"Max displacement: {results.max_displacement * 1000:.4g} mm "
             f"at node {results.max_node_id}",
             f"Equilibrium error: {results.equilibrium_error:.3e}"]
    return lines


# --------------------------------------------------------------- HTML
def _html_table(head, rows):
    out = ["<table><thead><tr>"]
    out += [f"<th>{html.escape(h)}</th>" for h in head]
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>" + "".join(
            f"<td>{html.escape(c)}</td>" for c in row) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def export_html(model, results, path, title=None):
    path = _prepare(path)
    t = html.escape(title or f"{model.name} - {results.case_id}")
    reactions, members = _tables(results)
    notes = "".join(f'<p class="note">{html.escape(n)}</p>'
                    for n in _notes(model, results))
    summary = "".join(f"<li>{html.escape(s)}</li>"
                      for s in _summary_lines(model, results))
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:2rem;max-width:60rem}}
.note{{background:#fff4d6;border:1px solid #e0b84c;padding:.5rem;color:#000}}
table{{border-collapse:collapse;margin:.5rem 0 1.5rem}}
th,td{{border:1px solid #888;padding:.25rem .6rem;text-align:right}}
th{{background:#e8e8e8;color:#000}}
</style></head><body>
<h1>{t}</h1>
{notes}
<h2>Summary</h2><ul>{summary}</ul>
<h2>Support reactions</h2>{_html_table(REACTION_HEAD, reactions)}
<h2>Member axial forces (largest {TOP_MEMBERS}, tension positive)</h2>
{_html_table(MEMBER_HEAD, members)}
<p>Units: forces kN, moments kN.m, displacements mm.
Results are stored internally in N and m.</p>
</body></html>
"""
    path.write_text(page, encoding="utf-8")
    return path


# ---------------------------------------------------------------- PDF
def export_pdf(model, results, path, title=None):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate,
                                    Spacer, Table, TableStyle)

    path = _prepare(path)
    styles = getSampleStyleSheet()
    reactions, members = _tables(results)

    def table(head, rows):
        t = Table([head] + rows, repeatRows=1)
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ]))
        return t

    with tempfile.TemporaryDirectory() as tmp:
        png = export_png(model, Path(tmp) / "view.png", results, dpi=110)
        story = [Paragraph(html.escape(
            title or f"{model.name} - {results.case_id}"), styles["Title"])]
        for n in _notes(model, results):
            story.append(Paragraph(html.escape(n), styles["Italic"]))
        story.append(Spacer(1, 0.3 * cm))
        for s in _summary_lines(model, results):
            story.append(Paragraph(html.escape(s), styles["Normal"]))
        story += [Spacer(1, 0.3 * cm),
                  Image(str(png), width=12 * cm, height=15 * cm),
                  Paragraph("Support reactions", styles["Heading2"]),
                  table(REACTION_HEAD, reactions),
                  Paragraph(f"Member axial forces (largest {TOP_MEMBERS}, "
                            "tension positive)", styles["Heading2"]),
                  table(MEMBER_HEAD, members),
                  Spacer(1, 0.3 * cm),
                  Paragraph("Units: forces kN, moments kN.m, displacements "
                            "mm. Stored internally in N and m.",
                            styles["Normal"])]
        SimpleDocTemplate(str(path), pagesize=A4,
                          title=title or model.name).build(story)
    return path


# ----------------------------------------------------------- all four
def export_all(model, results, out_dir, stem=None):
    """Write PNG, DXF, HTML and PDF. Returns {kind: Path}."""
    out = Path(out_dir)
    stem = re.sub(r"[^A-Za-z0-9_.-]", "_", stem or f"{results.case_id}")
    return {
        "png": export_png(model, out / f"{stem}.png", results),
        "dxf": export_dxf(model, out / f"{stem}.dxf"),
        "html": export_html(model, results, out / f"{stem}.html"),
        "pdf": export_pdf(model, results, out / f"{stem}.pdf"),
    }