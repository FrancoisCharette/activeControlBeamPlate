"""The Volume Displacement Control group on Beam > Active Control (Figures 4.2 and 4.3).

Above, each of the beam's first five bending modes' radiation efficiency over
the non-dimensional frequency k₀L_x, on log scales; below, the sound power it
radiates over the band, before control and after the secondary actuator
cancels its volume displacement. Worked out off the interface thread
(BeamWorkBox) by activeControlService, for the beam chosen above.
"""

from __future__ import annotations

from functools import partial

import numpy as np
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from activeControlBeamPlate.models.activeControl import ControlBeam
from activeControlBeamPlate.services.activeControlService import (
    ActiveControl,
    computeActiveControl,
    modeCount,
)
from activeControlBeamPlate.ui.beam.beamWorkBox import BeamWorkBox
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView

modeNames = tuple(f"Mode {mode}" for mode in range(1, modeCount + 1))
powerNames = ("Before Control", "After Control")
caption = (
    "Upper graph: how well each bending mode radiates sound - the power it radiates over what "
    "a piston of the beam's size moving as fast would (eq. 4.14) - against k₀Lₓ, the beam's "
    "length in acoustic wavenumbers. Modes with a volume displacement rise as (k₀Lₓ)², like "
    "monopoles; the others faster, and only the first kind are reached by volume displacement "
    "control. Lower graph: the power the beam radiates into the half-space above it (eq. 4.6), "
    "with 1 V on the primary actuator, before control and with the secondary actuator at the "
    "voltage that cancels the volume displacement (eq. 4.19). The beam is baffled, in air at "
    "20 °C (1.21 kg/m³, 343 m/s)."
)
blockedText = "The curves are not worked out while the band or terms on Actuation have a problem."


def efficiencyReadout(nondimensional: float, *efficiencies: float) -> str:
    """The upper cursor's label: k₀Lₓ and each mode's radiation efficiency there."""
    lines = [f"k₀Lₓ = {nondimensional:.3g}"]
    lines += [f"Mode {mode} = {value:.3e}" for mode, value in enumerate(efficiencies, start=1)]
    return "\n".join(lines)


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
            title="Modal Radiation Efficiencies (Figure 4.2)",
        )
        self.powerChart = LineChartView(
            "Frequency (Hz)", "Radiated Power (W)", readout=powerReadout, curveNames=powerNames,
            title="Radiated Power Before and After Control (Figure 4.3)",
            # Figures 4.3 and 4.8 span eleven and twelve decades: control's gain at low
            # frequency is at the bottom of them.
            decades=12,
        )
        layout.addWidget(self.efficiencyChart, 1)
        layout.addWidget(self.powerChart, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)

    def setBeam(self, beam: ControlBeam) -> None:
        """Work the curves out for another beam, from the next request on."""
        self.compute = partial(computeActiveControl, beam)
        titles = {ControlBeam.table32: ("4.2", "4.3"), ControlBeam.table34: ("4.7", "4.8")}
        upper, lower = titles[beam]
        self.efficiencyChart.chart().setTitle(f"Modal Radiation Efficiencies (Figure {upper})")
        self.powerChart.chart().setTitle(
            f"Radiated Power Before and After Control (Figure {lower})")

    def clearGraph(self) -> None:
        self.efficiencyChart.clear()
        self.powerChart.clear()

    def draw(self, control: ActiveControl) -> None:
        efficiencies = list(control.modalEfficiencies)
        # Fewer modes than curves: the missing ones repeat the last, out of the way.
        while len(efficiencies) < modeCount:
            efficiencies.append(efficiencies[-1])
        self.efficiencyChart.setCurves(control.nondimensional, efficiencies)
        self.powerChart.setCurves(control.frequencies, [control.powerBefore, control.powerAfter])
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
