"""Which of the thesis's two controlled beams Beam > Active Control > Acoustic Radiation shows."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ControlBeam(Enum):
    """A beam with a primary actuator to excite it and a secondary one to control it."""

    # Figures 4.2 to 4.6: Table 3.2's simply supported beam.
    table32 = "table32"
    # Figures 4.7 to 4.11: Table 3.4's clamped-free beam.
    table34 = "table34"

    @property
    def label(self) -> str:
        return {
            ControlBeam.table32: "Table 3.2, Simply Supported (Figures 4.2 to 4.6)",
            ControlBeam.table34: "Table 3.4, Clamped-Free (Figures 4.7 to 4.11)",
        }[self]


@dataclass(frozen=True)
class ActiveControlChoice:
    beam: ControlBeam = ControlBeam.table32
