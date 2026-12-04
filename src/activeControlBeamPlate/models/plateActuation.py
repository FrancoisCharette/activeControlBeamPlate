"""How the plate is driven, for Plate > Actuation (section 5.4).

One of the two actuators of Plate > Configuration > Parameters - a pair of
piezoceramics driven 180° apart, so the plate only bends - gets a voltage
amplitude, and the response is worked out over a frequency band, in Hz. The
P.A.E.P. model writes the displacement with P polynomials along x and Q along
y (eq. 5.9).

The defaults are Figures 5.2 and 5.3's: the primary actuator, 1 V (the
figures are per volt), 1 to 800 Hz in 1 Hz steps, and 12 × 12 terms - past
which the first twelve natural frequencies move by less than 0.1 Hz.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class DrivenActuator(Enum):
    """Which actuator is driven: (label, the PlateConfiguration field that holds it)."""

    primary = ("Primary", "primaryActuator")
    secondary = ("Secondary", "secondaryActuator")

    @property
    def label(self) -> str:
        return self.value[0]

    @property
    def field(self) -> str:
        return self.value[1]


@dataclass(frozen=True)
class PlateActuation:
    actuator: DrivenActuator = DrivenActuator.primary
    voltageAmplitude: float = 1.0  # V
    frequencyStart: float = 1.0  # Hz
    frequencyEnd: float = 800.0  # Hz
    frequencyStep: float = 1.0  # Hz
    xTerms: int = 12  # P
    yTerms: int = 12  # Q
