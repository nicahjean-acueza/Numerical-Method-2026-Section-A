"""Validated analysis options and provisional member-group ratios."""

import math

from core.errors import AnalysisError

DEFAULT_A0 = 0.02  # m2, PLACEHOLDER

GROUP_RATIOS = {
    "MAIN_LEG": 1.00,
    "SHAFT_LEG": 1.00,
    "LEG_RING": 0.35,
    "SHAFT_RING": 0.35,
    "FACE_HORIZONTAL": 0.35,
    "PLATFORM": 0.35,
    "LEG_LATTICE": 0.25,
    "MAIN_FACE_BRACE": 0.25,
    "SHAFT_LATTICE": 0.25,
    "FACE_FRAME_CONNECTION": 0.25,
    "ANTENNA_MAST": 0.40,
    "ANTENNA_TRANSITION": 0.40,
    "SHAFT_TRANSITION": 0.40,
}


def resolve_options(options=None):
    """Return all validated options, including defaults and overrides."""

    if options is not None and not isinstance(options, dict):
        raise AnalysisError(
            f"Options must be a dictionary, got {type(options).__name__}."
        )

    resolved = {"A0": DEFAULT_A0}
    resolved.update({
        f"RATIO_{group}": ratio
        for group, ratio in GROUP_RATIOS.items()
    })

    for key, value in (options or {}).items():

        if key not in resolved:
            raise AnalysisError(
                f"Unknown option {key!r}. Valid options: {sorted(resolved)}"
            )

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise AnalysisError(
                f"Option {key!r} must be a number, got {value!r}."
            )

        if not math.isfinite(value) or value <= 0:
            raise AnalysisError(
                f"Option {key!r} must be finite and positive, got {value!r}."
            )

        resolved[key] = float(value)

    return resolved