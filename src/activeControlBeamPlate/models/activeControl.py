"""What the Active Control tab shows: which of the thesis's two controlled beams."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ControlBeam(Enum):
    """A beam with a primary actuator to excite it and a secondary one to control it."""

    # Figures 4.2 to 4.6: Table 3.2's simply supported beam.
    table32 = "table32"
    # Figures 4.7 to 4.10: Table 3.4's clamped-free beam.
    table34 = "table34"

    @property
    def label(self) -> str:
        return {
            ControlBeam.table32: "Table 3.2, Simply Supported (Figures 4.2 and 4.3)",
            ControlBeam.table34: "Table 3.4, Clamped-Free (Figures 4.7 and 4.8)",
        }[self]


@dataclass(frozen=True)
class ActiveControlChoice:
    beam: ControlBeam = ControlBeam.table32
