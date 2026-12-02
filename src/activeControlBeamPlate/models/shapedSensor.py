"""What the Shaped PVDF Sensor tab shows: which beam, and which odd mode."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class SensorBeam(Enum):
    """The beam the volume displacement sensor is shaped for."""

    # Figures 3.3 to 3.6: the beam alone, held simply supported at both ends.
    homogeneous = "homogeneous"
    # The beam of Configuration > Parameters: its supports, actuator and sensor.
    configured = "configured"

    @property
    def label(self) -> str:
        return {
            SensorBeam.homogeneous: "Homogeneous, Simply Supported (Figures 3.3 to 3.6)",
            SensorBeam.configured: "As on Configuration > Parameters",
        }[self]


@dataclass(frozen=True)
class ShapedSensorChoice:
    beam: SensorBeam = SensorBeam.homogeneous
    mode: int = 1  # the odd mode shown, counted from 1
