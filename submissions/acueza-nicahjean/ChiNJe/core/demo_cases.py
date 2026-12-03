"""Real-analysis load cases for the controlled portal-frame benchmark."""

from core.api import analyze_with_loads
from core.demo_models import build_portal_frame_demo
from core.loading import build_self_weight_loads
from core.property_assignment import resolve_member_properties

LIVE_LOAD_PA = 4800.0
DEFAULT_TRIBUTARY_WIDTH_M = 1.0
DEFAULT_W_N = 20000.0
DEFAULT_E_N = 10000.0


def portal_frame_cases(tributary_width_m=DEFAULT_TRIBUTARY_WIDTH_M,
                       wind_force_n=DEFAULT_W_N, seismic_force_n=DEFAULT_E_N,
                       model=None):
    """Run D, L, W and E on the demo frame with the real solver."""
    if tributary_width_m <= 0:
        raise ValueError("tributary_width_m must be positive")
    model = model or build_portal_frame_demo()
    properties = resolve_member_properties(model, member_types=model.metadata["analysis_config"]["member_types"])
    weight = build_self_weight_loads(
        model, gravity=model.metadata["analysis_config"]["gravity"],
        per_member_A=properties.per_member_A,
        per_member_density=properties.per_member_density,
    )
    cases = {
        "D": analyze_with_loads(model, nodal_loads=weight.nodal_loads, case_id="D"),
        "L": analyze_with_loads(model, member_loads={2: {"q_z": -LIVE_LOAD_PA * float(tributary_width_m)}}, case_id="L"),
        # Wind is an educational user-entered input, not NSCP-computed.
        "W": analyze_with_loads(model, nodal_loads={2: {"ux": float(wind_force_n)}}, case_id="W"),
        # Seismic is an educational user-entered input, not NSCP-computed.
        "E": analyze_with_loads(model, nodal_loads={2: {"ux": float(seismic_force_n)}}, case_id="E"),
    }
    return model, cases
