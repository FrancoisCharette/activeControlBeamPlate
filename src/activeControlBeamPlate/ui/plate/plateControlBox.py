"""The Volume Displacement Control group on Plate > Active Control > Acoustic Radiation.

Figures 7.1 and 7.2, one above the other at any width, as the thesis prints them:

- the plate's first five modes' radiation efficiencies over the
  non-dimensional frequency k₀L_x, on log scales, each named (m, n) by its
  half-waves along x and y;
- the sound power the plate radiates over the band, before control and after
  the secondary actuator cancels its volume displacement.

Worked out off the interface thread (WorkBox) by plateActiveControlService,
for the plate chosen above.
"""

from __future__ import annotations

import numpy as np
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from activeControlBeamPlate.services.plateActiveControlService import (
    PlateControl,
    computePlateControl,
    modeCount,
)
from activeControlBeamPlate.ui.beam.beamActiveControlBox import powerReadout
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView
from activeControlBeamPlate.ui.widgets.workBox import WorkBox

controlNames = ("Before Control", "After Control")
efficiencyTitle = "Modal Radiation Efficiencies (Figure 7.1)"
powerTitle = "Radiated Power Before and After Control (Figure 7.2)"
caption = (
    "Modal radiation efficiencies: how well each mode of the plate radiates sound - the power "
    "it radiates over what a piston of the plate's size moving as fast would - against k₀Lₓ, "
    "the plate's length in acoustic wavenumbers. Modes with a volume displacement, (1,1) and "
    "(3,1), rise as (k₀Lₓ)², like monopoles; (2,1) and (1,2) as (k₀Lₓ)⁴, like dipoles; (2,2) "
    "as (k₀Lₓ)⁶. Below where they cross, near k₀Lₓ = 2.5, volume displacement control works "
    "well. The modes are the bare plate's: its actuators, off its middle, would mix (3,1) "
    "and (2,2), 2.5 Hz apart. Radiated power: what the plate radiates into the half-space "
    "above it, with 1 V on the primary actuator, before control and with the secondary "
    "actuator at the voltage that cancels the volume displacement (section 7.3). Where the "
    "power rises after control, the secondary lacks the authority to cancel it. The thesis "
    "works the power out from Berry's series of 12 terms (eq. 7.1); here the far field is "
    "integrated over the half-space, which needs no truncation. The plate is baffled, in air "
    "at 20 °C (1.21 kg/m³, 343 m/s)."
)
blockedText = (
    "The curves are not worked out while a value on Configuration > Parameters or Actuation "
    "has a problem."
)
unsolvableText = (
    "The plate's response or its control has no single solution: eq. 5.10 is singular, or "
    "the secondary actuator moves no volume. Give the plate some damping or change the band."
)


class PlateControlBox(WorkBox):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Volume Displacement Control", computePlateControl, blockedText,
                         parent, unsolvableText=unsolvableText)
        layout = QVBoxLayout(self)
        self.efficiencyChart = LineChartView(
            "Non-Dimensional Frequency, k₀Lₓ", "Radiation Efficiency",
            readout=self.efficiencyReadout,
            curveNames=tuple(f"Mode {mode}" for mode in range(1, modeCount + 1)),
            logarithmicX=True, title=efficiencyTitle,
            decades=13,  # Figure 7.1 spans fourteen: (2,2) starts at the bottom of them
        )
        self.powerChart = LineChartView(
            "Frequency (Hz)", "Radiated Power (W)", readout=powerReadout,
            curveNames=controlNames, title=powerTitle,
            decades=12,  # as Figure 7.2: control's gain at low frequency is at the bottom
        )
        self.charts = (self.efficiencyChart, self.powerChart)
        for chart in self.charts:
            chart.setMinimumHeight(420)  # full width, so tall enough to read the decades
            layout.addWidget(chart, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)

    def efficiencyReadout(self, nondimensional: float, *efficiencies: float) -> str:
        """k₀Lₓ and each mode's radiation efficiency there, by the modes' names."""
        names = [series.name() for series in self.efficiencyChart.seriesList]
        lines = [f"k₀Lₓ = {nondimensional:.3g}"]
        lines += [f"{name} = {value:.3e}" for name, value in zip(names, efficiencies,
                                                                strict=True)
                  if np.isfinite(value)]
        return "\n".join(lines)

    def clearGraph(self) -> None:
        for chart in self.charts:
            chart.clear()

    def draw(self, control: PlateControl) -> None:
        efficiencies: list[np.ndarray | None] = list(control.modalEfficiencies)
        efficiencies += [None] * (modeCount - len(efficiencies))  # fewer modes than curves
        for series, name in zip(self.efficiencyChart.seriesList, control.modeNames,
                                strict=False):
            series.setName(f"Mode {name}")
        self.efficiencyChart.setCurves(control.nondimensional, efficiencies)
        self.powerChart.setCurves(control.frequencies, [control.powerBefore, control.powerAfter])
        modes = ", ".join(f"{name} {value:.1f}" for name, value in zip(
            control.modeNames, control.modeFrequencies, strict=True))
        xTerms, yTerms = control.terms
        text = (
            f"Worked out at {control.frequencies.size:,} frequencies in "
            f"{control.seconds:.2f} s, with P = {xTerms}, Q = {yTerms} "
            f"polynomial terms. Modes drawn (bare plate, undamped): {modes} Hz."
        )
        if control.leftOutZero:
            text += " 0 Hz is left out."
        self.showStatus(text)

    def onFailed(self, message: str) -> None:
        self.clearGraph()
        super().onFailed(message)
