"""What Plate > Active Control > Structure Views shows: a plate, at one frequency.

Section 7.5 shows Table 5.3's clamped plate at eight frequencies, worked out
by the P.A.E.P. model (Figures 7.16 to 7.23) and measured (Figures 7.24 to
7.31). The measured frequencies differ from the model's at the three
resonances, as the model's natural frequencies differ from the plate's
(Table 5.4): 139, 320 and 425 Hz measured where the model has 140, 322 and
419 Hz. The app has no measurements; at a measured figure's frequency it
gives the model's result.
"""

from __future__ import annotations

from dataclasses import dataclass

from activeControlBeamPlate.models.plateActiveControl import ControlPlate


@dataclass(frozen=True)
class PlateExample:
    """A frequency of section 7.5 and the thesis figures drawn there."""

    frequency: float  # Hz
    theoretical: str | None  # figure number, worked out by the model
    measured: str | None  # figure number, measured on the plate

    @property
    def figures(self) -> str:
        """"Figure 7.16 and measured 7.24", or "Measured Figure 7.25"."""
        if self.theoretical and self.measured:
            return f"Figure {self.theoretical} and measured {self.measured}"
        if self.theoretical:
            return f"Figure {self.theoretical}"
        return f"Measured Figure {self.measured}"

    @property
    def label(self) -> str:
        return f"{self.figures}, {self.frequency:g} Hz"


exampleConfiguration = ControlPlate.table53
plateExamples = (
    PlateExample(125.0, "7.16", "7.24"),
    PlateExample(139.0, None, "7.25"),
    PlateExample(140.0, "7.17", None),
    PlateExample(165.0, "7.18", "7.26"),
    PlateExample(246.0, "7.19", "7.27"),
    PlateExample(275.0, "7.20", "7.28"),
    PlateExample(320.0, None, "7.29"),
    PlateExample(322.0, "7.21", None),
    PlateExample(375.0, "7.22", "7.30"),
    PlateExample(419.0, "7.23", None),
    PlateExample(425.0, None, "7.31"),
)


def plateExampleAt(plate: ControlPlate, frequency: float) -> PlateExample | None:
    """The section 7.5 frequency this is, for Table 5.3's plate, if it is one."""
    if plate is not exampleConfiguration:
        return None
    return next((example for example in plateExamples
                 if abs(example.frequency - frequency) < 0.05), None)


@dataclass(frozen=True)
class PlateStructureChoice:
    plate: ControlPlate = exampleConfiguration
    frequency: float = plateExamples[0].frequency  # Hz
