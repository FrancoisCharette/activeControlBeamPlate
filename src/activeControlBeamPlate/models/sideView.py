"""What Beam > Active Control > Side View shows: a beam, at one frequency."""

from __future__ import annotations

from dataclasses import dataclass

from activeControlBeamPlate.models.activeControl import ControlBeam


@dataclass(frozen=True)
class ThesisExample:
    """One of the thesis's theoretical results at one frequency, Figures 4.17 to 4.22."""

    figure: str
    frequency: float  # Hz

    @property
    def label(self) -> str:
        return f"Figure {self.figure}, {self.frequency:g} Hz"


# Section 4.5: the clamped-free beam of section 3.3.4, at 180, 505 and 988 Hz on modes
# 2 to 4 and at 100, 400 and 625 Hz between them.
exampleBeam = ControlBeam.table34
thesisExamples = (
    ThesisExample("4.17", 100.0),
    ThesisExample("4.18", 180.0),
    ThesisExample("4.19", 400.0),
    ThesisExample("4.20", 505.0),
    ThesisExample("4.21", 625.0),
    ThesisExample("4.22", 988.0),
)


def exampleAt(beam: ControlBeam, frequency: float) -> ThesisExample | None:
    """The thesis figure drawn for this beam at this frequency, if there is one."""
    if beam is not exampleBeam:
        return None
    return next((example for example in thesisExamples
                 if abs(example.frequency - frequency) < 0.05), None)


@dataclass(frozen=True)
class SideViewChoice:
    beam: ControlBeam = exampleBeam
    frequency: float = thesisExamples[0].frequency  # Hz
