
"""
Unit conversion utilities for the structural solver.

Supported systems:
- SI: internal solver units
- STANDARD_METRIC: workbook metric units
- IMPERIAL: workbook imperial units

The solver always uses SI internally:
- Length: m
- Area: m²
- Second moment of area: m⁴
- Force: N
- Moment: N·m
- Stress and elastic modulus: Pa
- Distributed load: N/m
- Mass density: kg/m³

Imperial conversion factors are read from:
data/catalog_raw/Units_Imperial_Metric.xlsx
"""

from __future__ import annotations

import math
from enum import Enum
from pathlib import Path

from openpyxl import load_workbook


# ------------------------------------------------------------
# UNIT SYSTEMS
# ------------------------------------------------------------

class UnitSystem(str, Enum):
    SI = "SI"
    STANDARD_METRIC = "STANDARD_METRIC"
    IMPERIAL = "IMPERIAL"


# ------------------------------------------------------------
# WORKBOOK LOCATION
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_WORKBOOK = (
    PROJECT_ROOT
    / "data"
    / "catalog_raw"
    / "Units_Imperial_Metric.xlsx"
)


# ------------------------------------------------------------
# CONVERSION DEFINITIONS
#
# Format:
# quantity: (workbook row, imperial unit, metric unit,
#            metric-to-SI multiplier)
#
# Workbook row numbers refer to the Conversion Factors sheet.
# ------------------------------------------------------------

CONVERSION_DEFINITIONS = {
    "node_length": (13, "ft", "m", 1.0),
    "section_length": (12, "in", "mm", 0.001),
    "area": (14, "in²", "mm²", 1e-6),
    "second_moment_of_area": (15, "in⁴", "mm⁴", 1e-12),
    "section_modulus": (16, "in³", "mm³", 1e-9),

    "force": (17, "kip", "kN", 1000.0),
    "force_lbf": (18, "lbf", "N", 1.0),

    "moment": (19, "kip·ft", "kN·m", 1000.0),
    "moment_kip_in": (20, "kip·in", "kN·m", 1000.0),

    "stress": (21, "ksi", "MPa", 1e6),
    "stress_psi": (22, "psi", "kPa", 1000.0),
    "modulus_gpa": (23, "ksi", "GPa", 1e9),

    "distributed_load": (24, "kip/ft", "kN/m", 1000.0),
    "area_load": (25, "psf", "kPa", 1000.0),

    "unit_weight": (26, "k/ft³", "kN/m³", 1000.0),
    "unit_weight_pcf": (27, "pcf", "kN/m³", 1000.0),

    "mass_density_from_unit_weight": (
        28, "k/ft³", "kg/m³", 1.0
    ),
}


# ------------------------------------------------------------
# UNIT CONVERTER
# ------------------------------------------------------------

class UnitConverter:
    """Convert supported quantities to and from internal SI."""

    def __init__(self, workbook_path=None):
        self.workbook_path = Path(
            workbook_path or DEFAULT_WORKBOOK
        )

        if not self.workbook_path.is_file():
            raise FileNotFoundError(
                "Unit conversion workbook was not found: "
                f"{self.workbook_path}"
            )

        self.factors = self._load_factors()

    def _load_factors(self):
        """Read and validate Imperial-to-Metric factors."""

        workbook = load_workbook(
            self.workbook_path,
            data_only=True,
            read_only=True,
        )

        try:
            if "Conversion Factors" not in workbook.sheetnames:
                raise ValueError(
                    "Workbook is missing the Conversion Factors sheet."
                )

            sheet = workbook["Conversion Factors"]
            factors = {}

            for quantity, definition in (
                CONVERSION_DEFINITIONS.items()
            ):
                row, imperial_unit, metric_unit, metric_to_si = (
                    definition
                )

                workbook_quantity = sheet.cell(row, 1).value

                if not workbook_quantity:
                    raise ValueError(
                        f"Missing quantity label in workbook row {row}."
                    )
                workbook_imperial = sheet.cell(row, 2).value
                workbook_metric = sheet.cell(row, 3).value
                factor = sheet.cell(row, 4).value

                if workbook_imperial != imperial_unit:
                    raise ValueError(
                        f"Unexpected Imperial unit for {quantity}: "
                        f"{workbook_imperial!r}"
                    )

                if workbook_metric != metric_unit:
                    raise ValueError(
                        f"Unexpected Metric unit for {quantity}: "
                        f"{workbook_metric!r}"
                    )

                if not isinstance(factor, (int, float)):
                    raise ValueError(
                        f"Missing numeric workbook factor for "
                        f"{quantity}, row {row}."
                    )

                if not math.isfinite(factor) or factor <= 0:
                    raise ValueError(
                        f"Invalid workbook factor for {quantity}."
                    )

                if (
                    not isinstance(metric_to_si, (int, float))
                    or not math.isfinite(metric_to_si)
                    or metric_to_si <= 0
                ):
                    raise ValueError(
                        f"Invalid Metric-to-SI factor for {quantity}."
                    )

                factors[quantity] = {
                    "workbook_quantity": workbook_quantity,
                    "imperial_unit": imperial_unit,
                    "metric_unit": metric_unit,
                    "imperial_to_metric": float(factor),
                    "metric_to_si": float(metric_to_si),
                }

            return factors

        finally:
            workbook.close()

    @staticmethod
    def _validate_value(value):
        """Reject invalid numeric values."""

        if isinstance(value, bool) or not isinstance(
            value, (int, float)
        ):
            raise TypeError("Value must be a number.")

        if not math.isfinite(value):
            raise ValueError("Value must be finite.")

        return float(value)

    @staticmethod
    def _validate_system(system):
        """Convert a valid system identifier to UnitSystem."""

        try:
            return UnitSystem(system)
        except ValueError as exc:
            raise ValueError(
                f"Unsupported unit system: {system!r}"
            ) from exc

    def convert_to_si(
        self,
        value,
        quantity,
        source_system,
    ):
        """Convert a value from a selected system into SI."""

        value = self._validate_value(value)
        system = self._validate_system(source_system)

        if quantity not in self.factors:
            raise ValueError(
                f"Unsupported conversion quantity: {quantity!r}"
            )

        if system == UnitSystem.SI:
            return value

        definition = self.factors[quantity]

        if system == UnitSystem.STANDARD_METRIC:
            return value * definition["metric_to_si"]

        if system == UnitSystem.IMPERIAL:
            metric_value = (
                value * definition["imperial_to_metric"]
            )
            return metric_value * definition["metric_to_si"]

        raise ValueError(f"Unsupported unit system: {system}")

    def convert_from_si(
        self,
        value,
        quantity,
        target_system,
    ):
        """Convert an internal SI value into a selected system."""

        value = self._validate_value(value)
        system = self._validate_system(target_system)

        if quantity not in self.factors:
            raise ValueError(
                f"Unsupported conversion quantity: {quantity!r}"
            )

        if system == UnitSystem.SI:
            return value

        definition = self.factors[quantity]

        if system == UnitSystem.STANDARD_METRIC:
            return value / definition["metric_to_si"]

        if system == UnitSystem.IMPERIAL:
            metric_value = (
                value / definition["metric_to_si"]
            )
            return (
                metric_value
                / definition["imperial_to_metric"]
            )

        raise ValueError(f"Unsupported unit system: {system}")
