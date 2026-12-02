"""What the PVDF Sensor Output tab compares: which beam, and how the signal is taken."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class OutputBeam(Enum):
    """The beam both sensors sit on."""

    # Figures 3.7 to 3.9: simply supported, two actuators, the primary one driven.
    table32 = "table32"
    # The beam of Configuration > Parameters, driven as on Actuation.
    configured = "configured"

    @property
    def label(self) -> str:
        return {
            OutputBeam.table32: "Table 3.2, Two Actuators (Figures 3.7 to 3.9)",
            OutputBeam.configured: "As on Configuration > Parameters and Actuation",
        }[self]


class SignalMethod(Enum):
    """How a sensor's voltage is worked out from the beam's bending."""

    # Eq. 3.14: each mode's amplitude times its shape coefficient, as Figure 3.9 was.
    modal = "modal"
    # Eq. 3.10: the film's strain, weighted by its width, integrated along the beam.
    film = "film"

    @property
    def label(self) -> str:
        return {
            SignalMethod.modal: "Modal Sum, Eq. 3.14 (as Figure 3.9)",
            SignalMethod.film: "Film Integral, Eq. 3.10",
        }[self]


@dataclass(frozen=True)
class PvdfOutputChoice:
    beam: OutputBeam = OutputBeam.table32
    method: SignalMethod = SignalMethod.modal


@dataclass(frozen=True)
class Table32:
    """Table 3.2: the simply supported beam of Figure 3.7, its two actuators and its film.

    Lengths in mm. Table 3.2 gives no permittivity for the PVDF; Table 2.2's
    is used, for the same film.
    """

    beamLength: float = 295.0
    width: float = 12.67
    beamThickness: float = 3.26
    beamDensity: float = 2710.0
    beamYoungsModulus: complex = complex(67e9, 34e7)
    actuatorLength: float = 28.1
    actuatorThickness: float = 0.19
    actuatorDensity: float = 7614.0
    actuatorYoungsModulus: complex = complex(63e9, 0.0)
    actuatorEzx: float = 11.0
    primaryPosition: float = 74.2  # x_a1, the driven actuator
    secondaryPosition: float = -10.5  # x_a2, bonded but not driven in Figure 3.9
    filmThickness: float = 0.028
    filmEzx: float = 0.05
    filmPermittivity: float = 106e-12
