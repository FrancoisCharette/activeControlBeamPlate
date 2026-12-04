"""What Plate > Sensing > Volume Displacement shapes and compares (chapter 6, Figure 6.4).

Two PVDF strips make the plate's volume displacement sensor (Figure 6.3): one
along x, its axis of symmetry at y = y_ct, and one along y at x = x_ct, each
its widest half-width μ times its shape F̂ wide at every point - F̂(x) with R
polynomial terms (eq. 6.11), F̂(y) with S (eq. 6.17). Equation 6.22 then
needs R + S modes. Positions are from the plate's corner, as chapter 6 puts
them, in mm.

The plate is Table 5.3's, clamped on all four edges and driven by its
secondary actuator, as for Figure 6.4 - or the one on Configuration >
Parameters, driven as on Actuation.

The defaults are Figure 6.4's: x_ct = 0.24 m, y_ct = 0.18 m, and μ = 1 cm,
the width of the strips the thesis put on the plate (section 6.4). The thesis
does not say how its seven modes were split between R and S; 4 and 3 are this
app's choice.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class SensorPlate(Enum):
    """Which plate the strips are designed for: (label, tooltip)."""

    table53 = (
        "Table 5.3, Clamped (Figure 6.4)",
        "The clamped plate of Table 5.3, driven by its secondary actuator at 1 V from 100 to "
        "500 Hz, as Figure 6.4 is.",
    )
    configured = (
        "As on Configuration and Actuation",
        "The plate of Configuration > Parameters, driven as Plate > Actuation says.",
    )

    @property
    def label(self) -> str:
        return self.value[0]

    @property
    def help(self) -> str:
        return self.value[1]


@dataclass(frozen=True)
class PlateVolumeSensor:
    plate: SensorPlate = SensorPlate.table53
    xCentre: float = 240.0  # x_ct, mm: where the strip along y runs
    yCentre: float = 180.0  # y_ct, mm: where the strip along x runs
    xShapeTerms: int = 4  # R, the terms of F̂(x)
    yShapeTerms: int = 3  # S, the terms of F̂(y)
    halfWidth: float = 10.0  # μ_x = μ_y, mm

    @property
    def modeCount(self) -> int:
        """I: eq. 6.22 has one equation per mode, and R + S unknowns."""
        return self.xShapeTerms + self.yShapeTerms


@dataclass(frozen=True)
class PvdfFilm:
    """The strips' film: Table 3.4's, the beam's (section 6.4).

    The thesis gives e_zx only; e_zy, across each strip, is taken equal to it.
    """

    thickness: float = 0.028  # L_z^c, mm
    ezx: float = 0.05  # e_zx, N/(V·m), along the strip
    ezy: float = 0.05  # e_zy, N/(V·m), across it
