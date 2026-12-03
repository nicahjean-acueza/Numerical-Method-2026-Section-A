"""Controlled demonstration models for the GUI and the live demo.

Everything here is a SMALL CONTROLLED BENCHMARK STRUCTURE with assumed
educational properties. It is NOT the Tokyo Tower and says nothing about the
Tower's validity. Units are SI (m, N, Pa, kg/m3, m2, m4).
"""

from typing import Dict, Optional

from core.api import analyze_with_loads
from core.model import Material, Member, Model, Node, Section, Support
from core.results import AnalysisResults

DEMO_CASE_ID = "B3_DEMO_LATERAL"
DEFAULT_LATERAL_LOAD_N = 20000.0


def build_portal_frame_demo() -> Model:
    """Build the B3 portal frame (same construction as the B3 API test)."""

    E = 200e9
    I = 8.0e-5
    A = 0.05
    J = 1.0e-4

    return Model(
        name="B3 Portal Frame Demo",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),  # A
            Node(2, 0.0, 0.0, 4.0),  # B
            Node(3, 6.0, 0.0, 4.0),  # C
            Node(4, 6.0, 0.0, 0.0),  # D
        ],
        members=[
            Member(1, 1, 2, "B3_FRAME", "B3_SECTION", "B3_MATERIAL"),
            Member(2, 2, 3, "B3_FRAME", "B3_SECTION", "B3_MATERIAL"),
            Member(3, 4, 3, "B3_FRAME", "B3_SECTION", "B3_MATERIAL"),
        ],
        sections=[
            Section(
                section_id="B3_SECTION",
                description="B3 benchmark section",
                area=A,
                moment_of_inertia_y=I,
                moment_of_inertia_z=I,
                torsional_constant=J,
            ),
        ],
        materials=[
            Material(
                material_id="B3_MATERIAL",
                description="B3 benchmark material",
                elastic_modulus=E,
                poissons_ratio=0.30,
                density=7850.0,
            ),
        ],
        supports=[
            Support(1, "FIXED", "B3_LEFT_BASE"),
            Support(4, "FIXED", "B3_RIGHT_BASE"),
        ],
        metadata={
            "classification": "CONTROLLED_FRAME_BENCHMARK",
            "analysis_readiness": "READY_FOR_LINEAR_STATIC",
            "analysis_config": {
                "section_area_source": "ASSIGNED_SECTIONS",
                "gravity": 9.815,
                "member_types": {
                    1: "frame3d",
                    2: "frame3d",
                    3: "frame3d",
                },
                "fixed_dofs": {
                    1: ["ux", "uy", "uz", "rx", "ry", "rz"],
                    4: ["ux", "uy", "uz", "rx", "ry", "rz"],
                },
            },
        },
    )


def portal_frame_demo_loads(
    lateral_force_n: float = DEFAULT_LATERAL_LOAD_N,
) -> Dict[int, Dict[str, float]]:
    """Nodal loads for the demo: a horizontal force (N) at joint B (node 2)."""

    return {2: {"ux": float(lateral_force_n)}}


def run_portal_frame_demo(
    model: Optional[Model] = None,
    lateral_force_n: float = DEFAULT_LATERAL_LOAD_N,
    case_id: str = DEMO_CASE_ID,
) -> AnalysisResults:
    """Run the REAL analysis on the demo model (never mock)."""

    if model is None:
        model = build_portal_frame_demo()

    return analyze_with_loads(
        model,
        nodal_loads=portal_frame_demo_loads(lateral_force_n),
        case_id=case_id,
    )
