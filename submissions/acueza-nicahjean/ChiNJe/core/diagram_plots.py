"""Shear, moment and axial diagram plots on the frame. No Qt imports.

Values come from core.diagrams (N, N.m internally; shown in kN, kN.m).
"moment" and "shear" pick, member by member, the in-plane component.
Magnitudes are correct; signs follow each member's local axes.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from core.diagrams import diagrams_from_result

AXIS = {"x": 0, "y": 1, "z": 2}
UNITS = {"axial": "kN", "shear_y": "kN", "shear_z": "kN",
         "torsion": "kN.m", "moment_y": "kN.m", "moment_z": "kN.m",
         "moment": "kN.m", "shear": "kN"}
COMPONENTS = {"moment": ("moment_y", "moment_z"),
              "shear": ("shear_y", "shear_z")}
BANNER = ("Educational output from a student solver. "
          "Not a verified analysis or safety assessment.")


def export_frame_diagram_png(model, result, path, action="moment",
                             member_loads=None, plane=("x", "z"),
                             scale_fraction=0.12, n_stations=11, dpi=150):
    """Draw one action diagram over every frame member and save a PNG."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    if action not in UNITS:
        raise ValueError(f"Unknown action {action!r}. Use one of {list(UNITS)}")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    diagrams = diagrams_from_result(model, result, member_loads, n_stations)
    if not diagrams:
        raise ValueError("No frame members with end actions to plot.")

    if action in COMPONENTS:
        first, second = COMPONENTS[action]
        for d in diagrams.values():
            peak1 = max(abs(v) for v in d[first])
            peak2 = max(abs(v) for v in d[second])
            d[action] = d[first] if peak1 >= peak2 else d[second]

    i0, i1 = AXIS[plane[0]], AXIS[plane[1]]
    xyz = {n.node_id: (n.x, n.y, n.z) for n in model.nodes}

    def p2(nid):
        p = xyz[nid]
        return np.array([p[i0], p[i1]], dtype=float)

    vmax = max((max(abs(v) for v in d[action]) for d in diagrams.values()),
               default=0.0)
    vmax = vmax if vmax > 0 else 1.0
    pts = np.array([p2(n) for n in xyz])
    size = max(float(np.ptp(pts[:, 0])), float(np.ptp(pts[:, 1])), 1.0)
    scale = scale_fraction * size / vmax

    fig = Figure(figsize=(9, 7), dpi=dpi)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)

    for m in model.members:
        d = diagrams.get(m.member_id)
        if d is None:
            continue
        a, b = p2(m.start_node), p2(m.end_node)
        length = float(np.linalg.norm(b - a))
        if length == 0.0:
            continue
        t = (b - a) / length
        nrm = np.array([-t[1], t[0]])
        s = np.linspace(0.0, 1.0, len(d["x"]))[:, None]
        base = a + (b - a) * s
        vals = np.array(d[action], dtype=float)
        off = base + nrm * (vals * scale)[:, None]

        ax.plot(base[:, 0], base[:, 1], color="black", linewidth=1.5)
        poly = np.vstack([base, off[::-1]])
        ax.fill(poly[:, 0], poly[:, 1], color="tab:blue", alpha=0.25,
                linewidth=0)
        ax.plot(off[:, 0], off[:, 1], color="tab:blue", linewidth=1.2)
        for k in (0, len(vals) - 1):
            ax.annotate(f"{vals[k] / 1e3:.3g}", off[k], fontsize=8,
                        ha="center", va="bottom", color="tab:blue")

    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlabel(f"{plane[0].upper()} (m)")
    ax.set_ylabel(f"{plane[1].upper()} (m)")
    ax.grid(True, alpha=0.3)
    ax.set_title(f"{model.name}\n{action} diagram ({UNITS[action]}), "
                 f"case {getattr(result, 'case_id', '')}", fontsize=10)
    fig.text(0.5, 0.01, str(model.metadata.get("banner", BANNER)),
             ha="center", fontsize=7)
    fig.savefig(str(path), dpi=dpi)
    return path