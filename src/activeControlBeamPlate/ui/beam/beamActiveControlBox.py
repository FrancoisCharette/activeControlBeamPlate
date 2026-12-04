"""The Volume Displacement Control group on Beam > Active Control (Figures 4.2 to 4.5).

Four graphs, two by two in the thesis's order (or Figures 4.7 to 4.10) - or
one above another, in that order, when the tab is too narrow for two columns:

- upper left, each of the beam's first five bending modes' radiation
  efficiency over the non-dimensional frequency k₀L_x, on log scales;
- upper right, the sound power it radiates over the band, before control and
  after the secondary actuator cancels its volume displacement;
- lower left, its radiation efficiency over the band, before and after, on
  log scales;
- lower right, its mean square velocity over the band, before and after.

So the efficiencies are in the left column and what is driven by 1 V in the
right one. Worked out off the interface thread (BeamWorkBox) by
activeControlService, for the beam chosen above.
"""

from __future__ import annotations

from functools import partial

import numpy as np
from PySide6.QtGui import QPalette, QResizeEvent
from PySide6.QtWidgets import QGridLayout, QLabel, QVBoxLayout, QWidget

from activeControlBeamPlate.models.activeControl import ControlBeam
from activeControlBeamPlate.services.activeControlService import (
    ActiveControl,
    computeActiveControl,
    modeCount,
)
from activeControlBeamPlate.ui.beam.beamWorkBox import BeamWorkBox
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView

modeNames = tuple(f"Mode {mode}" for mode in range(1, modeCount + 1))
controlNames = ("Before Control", "After Control")
# The group's width, in pixels, from which the graphs go two by two; narrower, each
# would be too cramped to read, so they go one above another.
twoColumnWidth = 1100
# Figure numbers for each beam: modal efficiencies, power, efficiency, mean square velocity.
figureNumbers = {
    ControlBeam.table32: ("4.2", "4.3", "4.4", "4.5"),
    ControlBeam.table34: ("4.7", "4.8", "4.9", "4.10"),
}
caption = (
    "Modal radiation efficiencies: how well each bending mode radiates sound - the power it "
    "radiates over what a piston of the beam's size moving as fast would (eq. 4.14) - against "
    "k₀Lₓ, the beam's length in acoustic wavenumbers. Modes with a volume displacement rise as "
    "(k₀Lₓ)², like monopoles; the others faster, and only the first kind are reached by volume "
    "displacement control. Radiated power: what the beam radiates into the half-space above "
    "it (eq. 4.6), with 1 V on the primary actuator, before control and with the secondary "
    "actuator at the voltage that cancels the volume displacement (eq. 4.19). Radiation "
    "efficiency and mean square velocity: the beam's own (eqs. 4.14 and 2.30), before and "
    "after. Where the power falls with the efficiency, control has left modes that radiate "
    "poorly; where it falls with the velocity, control has cut the vibration. The beam is "
    "baffled, in air at 20 °C (1.21 kg/m³, 343 m/s)."
)
blockedText = "The curves are not worked out while the band or terms on Actuation have a problem."


def efficiencyReadout(nondimensional: float, *efficiencies: float) -> str:
    """The upper cursor's label: k₀Lₓ and each mode's radiation efficiency there."""
    lines = [f"k₀Lₓ = {nondimensional:.3g}"]
    lines += [f"Mode {mode} = {value:.3e}" for mode, value in enumerate(efficiencies, start=1)]
    return "\n".join(lines)


def controlReadout(unit: str, frequency: float, before: float, after: float) -> str:
    """A before-and-after cursor's label: the frequency and both values."""
    unit = f" {unit}" if unit else ""
    return f"{frequency:g} Hz\nBefore = {before:.3e}{unit}\nAfter = {after:.3e}{unit}"


def powerReadout(frequency: float, before: float, after: float) -> str:
    """The lower cursor's label: the frequency, both powers and the reduction."""
    reduction = 10 * np.log10(before / after) if before > 0 and after > 0 else float("nan")
    return (
        f"{frequency:g} Hz\nBefore = {before:.3e} W\nAfter = {after:.3e} W\n"
        f"Reduction = {reduction:.1f} dB"
    )


class BeamActiveControlBox(BeamWorkBox):
    def __init__(self, beam: ControlBeam, parent: QWidget | None = None) -> None:
        super().__init__("Volume Displacement Control", partial(computeActiveControl, beam),
                         blockedText, parent)
        layout = QVBoxLayout(self)
        self.efficiencyChart = LineChartView(
            "Non-Dimensional Frequency, k₀Lₓ", "Radiation Efficiency", readout=efficiencyReadout,
            curveNames=modeNames, logarithmicX=True,
        )
        self.powerChart = LineChartView(
            "Frequency (Hz)", "Radiated Power (W)", readout=powerReadout, curveNames=controlNames,
            # Figures 4.3 and 4.8 span eleven and twelve decades: control's gain at low
            # frequency is at the bottom of them.
            decades=12,
        )
        self.bandEfficiencyChart = LineChartView(
            "Frequency (Hz)", "Radiation Efficiency", readout=partial(controlReadout, ""),
            curveNames=controlNames, logarithmicX=True, decades=8,  # as Figures 4.4 and 4.9
        )
        self.velocityChart = LineChartView(
            "Frequency (Hz)", "Mean Square Velocity (m²/s²)",
            readout=partial(controlReadout, "m²/s²"), curveNames=controlNames,
            decades=8,  # as Figures 4.5 and 4.10
        )
        self.setBeam(beam)
        self.charts = (self.efficiencyChart, self.powerChart, self.bandEfficiencyChart,
                       self.velocityChart)
        self.grid = QGridLayout()
        self.columns = 0
        self.arrangeCharts(1)
        layout.addLayout(self.grid, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)

    def arrangeCharts(self, columns: int) -> None:
        """The graphs in the thesis's order, in `columns` columns (1 or 2)."""
        if columns == self.columns:
            return
        self.columns = columns
        for index, chart in enumerate(self.charts):
            self.grid.addWidget(chart, index // columns, index % columns)
        rows = -(-len(self.charts) // columns)
        for row in range(len(self.charts)):
            self.grid.setRowStretch(row, 1 if row < rows else 0)
        for column in (0, 1):
            self.grid.setColumnStretch(column, 1 if column < columns else 0)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.arrangeCharts(2 if event.size().width() >= twoColumnWidth else 1)

    def setBeam(self, beam: ControlBeam) -> None:
        """Work the curves out for another beam, from the next request on."""
        self.compute = partial(computeActiveControl, beam)
        modal, power, efficiency, velocity = figureNumbers[beam]
        self.efficiencyChart.chart().setTitle(f"Modal Radiation Efficiencies (Figure {modal})")
        self.powerChart.chart().setTitle(
            f"Radiated Power Before and After Control (Figure {power})")
        self.bandEfficiencyChart.chart().setTitle(
            f"Radiation Efficiency Before and After Control (Figure {efficiency})")
        self.velocityChart.chart().setTitle(
            f"Mean Square Velocity Before and After Control (Figure {velocity})")

    def clearGraph(self) -> None:
        for chart in (self.efficiencyChart, self.powerChart, self.bandEfficiencyChart,
                      self.velocityChart):
            chart.clear()

    def draw(self, control: ActiveControl) -> None:
        efficiencies = list(control.modalEfficiencies)
        # Fewer modes than curves: the missing ones repeat the last, out of the way.
        while len(efficiencies) < modeCount:
            efficiencies.append(efficiencies[-1])
        self.efficiencyChart.setCurves(control.nondimensional, efficiencies)
        self.powerChart.setCurves(control.frequencies, [control.powerBefore, control.powerAfter])
        self.bandEfficiencyChart.setCurves(
            control.frequencies, [control.efficiencyBefore, control.efficiencyAfter])
        self.velocityChart.setCurves(
            control.frequencies, [control.velocityBefore, control.velocityAfter])
        modes = ", ".join(f"{value:.1f}" for value in control.modeFrequencies)
        text = (
            f"Worked out at {len(control.frequencies):,} frequencies in {control.seconds:.2f} s, "
            f"with {self.termsText()} polynomial terms (set on Actuation). Modes drawn: "
            f"{modes} Hz."
        )
        if control.leftOutZero:
            text += " 0 Hz is left out."
        self.showStatus(text)

    def onFailed(self, message: str) -> None:
        self.clearGraph()
        super().onFailed(message)
