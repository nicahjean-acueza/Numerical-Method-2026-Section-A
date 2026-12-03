"""Rev 3 load cases and LRFD/ASD combinations on the portal frame.

Educational demonstration on a controlled benchmark structure.
Z is up. The beam is split at midspan (node 5) so a centre point load
can be applied as a nodal load.
"""
import copy

from core.api import analyze_with_loads
from core.demo_models import build_portal_frame_demo
from core.load_combinations import (
    Combination, combine_results, strength_combinations,
)
from core.loading import build_self_weight_loads
from core.model import Member, Node
from core.property_assignment import resolve_member_properties

BEAM = (2, 4)          # beam members after the split
BEAM_HALF_LEN = 3.0    # m each
TOP_NODES = (2, 5, 3)  # beam-level nodes

ROOF_DEAD_N_PER_M = 5000.0
ROOF_LIVE_N_PER_M = 3000.0
POINT_LOAD_N = 5000.0
WIND_TOTAL_N = 10000.0
SEISMIC_TOTAL_N = 15000.0

ASD_STATUS = ("UNCONFIRMED: ASD factors follow the usual basic ASD list. "
              "Check against NSCP 2015 section 203.4 before reporting.")


def build_rev3_model():
    model = copy.deepcopy(build_portal_frame_demo())
    model.name = "Rev 3 portal frame (beam split at midspan)"
    model.nodes.append(Node(5, 3.0, 0.0, 4.0))
    for m in model.members:
        if m.member_id == 2:
            m.end_node = 5
    model.members.append(Member(4, 5, 3, "B3_FRAME", "B3_SECTION",
                                "B3_MATERIAL"))
    model.metadata["analysis_config"]["member_types"][4] = "frame3d"
    return model


def _applied_totals(kw):
    ax = ay = az = 0.0
    for load in (kw.get("nodal_loads") or {}).values():
        ax += load.get("ux", 0.0)
        ay += load.get("uy", 0.0)
        az += load.get("uz", 0.0)
    for load in (kw.get("member_loads") or {}).values():
        ay += load.get("q_y", 0.0) * BEAM_HALF_LEN
        az += load.get("q_z", 0.0) * BEAM_HALF_LEN
    return ax, ay, az


def run_rev3_cases(model=None):
    """Return (model, cases, applied). cases = {case_id: AnalysisResults}."""
    model = model or build_rev3_model()
    cfg = model.metadata["analysis_config"]
    props = resolve_member_properties(model, member_types=cfg["member_types"])
    weight = build_self_weight_loads(
        model, gravity=cfg["gravity"],
        per_member_A=props.per_member_A,
        per_member_density=props.per_member_density,
    )

    def udl(q):
        return {mid: {"q_z": -q} for mid in BEAM}

    def spread(total, dof):
        return {n: {dof: total / len(TOP_NODES)} for n in TOP_NODES}

    specs = {
        "SW": dict(nodal_loads=weight.nodal_loads),
        "RD": dict(member_loads=udl(ROOF_DEAD_N_PER_M)),
        "RL": dict(member_loads=udl(ROOF_LIVE_N_PER_M)),
        "PL": dict(nodal_loads={5: {"uz": -POINT_LOAD_N}}),
        "W_X": dict(nodal_loads=spread(WIND_TOTAL_N, "ux")),
        "W_Y": dict(nodal_loads=spread(WIND_TOTAL_N, "uy")),
        "E_X": dict(nodal_loads=spread(SEISMIC_TOTAL_N, "ux")),
        "E_Y": dict(nodal_loads=spread(SEISMIC_TOTAL_N, "uy")),
    }
    cases, applied = {}, {}
    for cid, kw in specs.items():
        cases[cid] = analyze_with_loads(model, case_id=cid, **kw)
        applied[cid] = _applied_totals(kw)
    return model, cases, applied


def equilibrium_errors(cases, applied):
    """Relative error of (sum of reactions + applied load) per case."""
    out = {}
    for cid, res in cases.items():
        rx = sum(r.fx for r in res.reactions.values())
        ry = sum(r.fy for r in res.reactions.values())
        rz = sum(r.fz for r in res.reactions.values())
        ax, ay, az = applied[cid]
        scale = max(1.0, abs(ax), abs(ay), abs(az))
        out[cid] = max(abs(rx + ax), abs(ry + ay), abs(rz + az)) / scale
    return out


def _expand(factors, direction):
    out = {}

    def add(case, f):
        out[case] = out.get(case, 0.0) + f

    for key, f in factors.items():
        if key == "D":
            add("SW", f)
            add("RD", f)
        elif key == "L":
            add("RL", f)
            add("PL", f)
        elif key in ("W", "E"):
            add(f"{key}_{direction}", f)
    return out


def lrfd_combinations():
    out = []
    for c in strength_combinations():
        dynamic = "W" in c.factors or "E" in c.factors
        for d in (("X", "Y") if dynamic else ("X",)):
            cid = "LRFD-" + c.combination_id + (f"-{d}" if dynamic else "")
            desc = c.description + (f" [{d}]" if dynamic else "")
            out.append(Combination(cid, desc, _expand(c.factors, d)))
    return out


_ASD = [
    ("ASD-1", "D", {"D": 1.0}),
    ("ASD-2", "D + L", {"D": 1.0, "L": 1.0}),
    ("ASD-3", "D + 0.6W", {"D": 1.0, "W": 0.6}),
    ("ASD-4", "D + 0.75L + 0.75(0.6W)", {"D": 1.0, "L": 0.75, "W": 0.45}),
    ("ASD-5", "D + E/1.4", {"D": 1.0, "E": 1 / 1.4}),
    ("ASD-6", "D + 0.75L + 0.75(E/1.4)",
     {"D": 1.0, "L": 0.75, "E": 0.75 / 1.4}),
    ("ASD-7", "0.6D + 0.6W", {"D": 0.6, "W": 0.6}),
    ("ASD-8", "0.6D + E/1.4", {"D": 0.6, "E": 1 / 1.4}),
]


def asd_combinations():
    out = []
    for base, desc, factors in _ASD:
        dynamic = "W" in factors or "E" in factors
        for d in (("X", "Y") if dynamic else ("X",)):
            for sign, tag in ((1.0, "+"), (-1.0, "-")) if dynamic else ((1.0, ""),):
                f = dict(factors)
                for k in ("W", "E"):
                    if k in f:
                        f[k] *= sign
                cid = base + (f"{tag}{d}" if dynamic else "")
                label = desc + (f" ({tag}{d})" if dynamic else "")
                out.append(Combination(cid, label, _expand(f, d)))
    return out


def all_combinations():
    return lrfd_combinations() + asd_combinations()


def combine_all(cases):
    combos = all_combinations()
    combined = {c.combination_id: combine_results(cases, c.factors)
                for c in combos}
    return combos, combined