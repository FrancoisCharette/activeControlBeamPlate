"""Which plate Plate > Active Control > Acoustic Radiation controls (chapter 7).

The primary actuator excites the plate with 1 V and the secondary one is
given the voltage that cancels its volume displacement (section 7.3). The
plate is Table 5.3's, clamped on all four edges, over Figure 7.2's band - or
the one on Configuration > Parameters, over the band and terms on Actuation.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ControlPlate(Enum):
    """A plate with a primary actuator to excite it and a secondary one to control it."""

    table53 = (
        "Table 5.3, Clamped (Figures 7.1 and 7.2)",
        "The clamped plate of Table 5.3, the primary actuator at 1 V, from 10 to 500 Hz, as "
        "Figures 7.1 and 7.2 are.",
    )
    configured = (
        "As on Configuration and Actuation",
        "The plate of Configuration > Parameters, the primary actuator at 1 V, over the band "
        "and with the terms on Plate > Actuation.",
    )

    @property
    def label(self) -> str:
        return self.value[0]

    @property
    def help(self) -> str:
        return self.value[1]


@dataclass(frozen=True)
class PlateControlChoice:
    plate: ControlPlate = ControlPlate.table53
