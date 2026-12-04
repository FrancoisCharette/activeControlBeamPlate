"""The Integrals of the Surface Strains group on Beam > Sensing > Surface Strains (Fig. 2.12).

The sensor's voltage, eq. 2.35, over the frequency band, and its two parts:
the integral over the sensor of the strain the axial displacement causes, and
that of the strain the transverse displacement causes. The thesis plots the
three together to show which one the sensor answers to - the axial part,
about constant, is what is left near the transverse anti-resonances.

Worked out from everything the Configuration and Actuation tabs hold, the
same way as the mean square velocity (BeamWorkBox), with the polynomial terms
set on Actuation. Moving the mouse along the curves shows a cursor with all
three values at that frequency.
"""

from __future__ import annotations

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from activeControlBeamPlate.services.beamSensingService import BeamSensing, computeSensing
from activeControlBeamPlate.ui.beam.beamWorkBox import BeamWorkBox
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView

curveNames = ("Total", "Axial Component", "Transverse Component")
caption = (
    "The integral over the sensor of its surface strain, scaled by eq. 2.35 to the voltage it "
    "gives the sensor: the total is the sensor's voltage Δφᶜ; the axial and transverse "
    "components are the strains of the axial and the transverse displacement. As Figure 2.12 "
    "of the thesis shows them for the free-free beam of Table 2.2; at 1 V on the actuator "
    "they read as its sensor volts per actuator volt (Figure 2.9)."
)
blockedText = (
    "The curves are not worked out while a value on Actuation or on Configuration > "
    "Parameters has a problem."
)


def sensingReadout(frequency: float, total: float, axial: float, transverse: float) -> str:
    """The cursor's label: the frequency and the three curves' values there."""
    return (
        f"{frequency:g} Hz\nTotal = {total:.3e} V\nAxial = {axial:.3e} V\n"
        f"Transverse = {transverse:.3e} V"
    )


class BeamSensingBox(BeamWorkBox):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Integrals of the Surface Strains", computeSensing, blockedText, parent)
        layout = QVBoxLayout(self)
        self.chart = LineChartView(
            "Frequency (Hz)", "Sensor Voltage Output (V)",
            readout=sensingReadout, curveNames=curveNames,
        )
        layout.addWidget(self.chart, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)

    def clearGraph(self) -> None:
        self.chart.clear()

    def draw(self, sensing: BeamSensing) -> None:
        self.chart.setCurves(
            sensing.frequencies, [sensing.total, sensing.axial, sensing.transverse]
        )
        text = (
            f"Worked out at {len(sensing.frequencies):,} frequencies in {sensing.seconds:.2f} s, "
            f"with {self.termsText()} polynomial terms (set on Actuation)."
        )
        if sensing.leftOutZero:
            text += " 0 Hz is left out: a beam held by nothing has no single shape there."
        self.showStatus(text)
