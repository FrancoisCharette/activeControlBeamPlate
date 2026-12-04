"""The response group at the bottom of Plate > Actuation (Figures 5.2 and 5.3).

Two graphs over the frequency band, on logarithmic scales as the thesis draws
them: the plate's mean square velocity (eq. 5.11, Figure 5.2) and its volume
displacement (eq. 5.13, Figure 5.3), each from P.A.E.P. and - only when all
four edges are simply supported, the one plate it describes - from the static
model of [KIM et al. 1991]: worked out by plateResponseService from
everything the Configuration and Actuation tabs hold, off the interface
thread (WorkBox), each time any of it changes. Side by side when there is
room, one above the other when not (ResponsiveGrid).

The number of polynomial terms, P along x and Q along y, sits here because it
only matters to the graphs; it is kept with the rest of the actuation.
"""

from __future__ import annotations

import math
from functools import partial

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSpinBox, QVBoxLayout, QWidget

from activeControlBeamPlate.services.plateActuationService import termLimits
from activeControlBeamPlate.services.plateResponseService import (
    PlateInputs,
    PlateResponse,
    computePlateResponse,
)
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView
from activeControlBeamPlate.ui.widgets.responsiveGrid import ResponsiveGrid
from activeControlBeamPlate.ui.widgets.workBox import WorkBox

modelNames = ("Static Model [Kim et al. 1991]", "P.A.E.P. Model")
velocityTitle = "Mean Square Velocity (Figure 5.2)"
volumeTitle = "Volume Displacement (Figure 5.3)"
caption = (
    "The plate's mean square velocity ⟨ẇ²⟩ (eq. 5.11) and volume displacement |D| (eq. 5.13), "
    "with the actuator chosen above driven at the voltage above - per volt at 1 V, the "
    "thesis's (m²/s²)/V² and m³/V. Static model: a plate simply supported on all four edges, "
    "the actuators weightless (eqs. 5.15-5.17, using d_zx) - drawn only when every edge on "
    "Configuration > Parameters is Simply Supported. P.A.E.P.: the plate as that tab "
    "describes it, edge springs and both actuators' mass and stiffness included (eq. 5.10 "
    "and appendix B, using e_zx)."
)
blockedText = (
    "The curves are not worked out while a value on this tab or on Configuration > Parameters "
    "has a problem."
)
unsolvableText = (
    "Equation 5.10 has no single solution for this plate. Give it some damping (the imaginary "
    "part of its Young's modulus) or change the band."
)
termsTip = (
    "The polynomials of eq. 5.9 along each side of the plate: P along its length x, Q along "
    "its width y. Twelve each put the natural frequencies to 800 Hz within 0.15 Hz of where "
    "more would."
)


staticLeftOut = (
    "The static model is not drawn: it is of a plate simply supported on all four edges, "
    "and these edges are not."
)


def readout(unit: str, frequency: float, static: float, paep: float) -> str:
    """Both models' values; the static one only where it is drawn (NaN where it is not)."""
    lines = [f"{frequency:g} Hz"]
    if not math.isnan(static):
        lines.append(f"Static = {static:.3e} {unit}")
    lines.append(f"P.A.E.P. = {paep:.3e} {unit}")
    return "\n".join(lines)


velocityReadout = partial(readout, "(m/s)²")
volumeReadout = partial(readout, "m³")


class PlateResponseBox(WorkBox):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Mean Square Velocity and Volume Displacement", computePlateResponse,
                         blockedText, parent, unsolvableText=unsolvableText)
        layout = QVBoxLayout(self)

        termsRow = QHBoxLayout()
        self.termInputs: dict[str, QSpinBox] = {}
        for field, label in (("xTerms", "Terms Along x, P"), ("yTerms", "Terms Along y, Q")):
            spinBox = QSpinBox()
            spinBox.setObjectName(f"{field}Input")
            spinBox.setRange(*termLimits[field])
            spinBox.setToolTip(termsTip)
            spinBox.setKeyboardTracking(False)
            name = QLabel(label)
            name.setBuddy(spinBox)
            termsRow.addWidget(name)
            termsRow.addWidget(spinBox)
            termsRow.addSpacing(16)
            self.termInputs[field] = spinBox
        termsRow.addStretch()
        layout.addLayout(termsRow)

        self.velocityChart = LineChartView(
            "Frequency (Hz)", "⟨ẇ²⟩ ((m/s)²)", readout=velocityReadout, curveNames=modelNames,
            title=velocityTitle,
        )
        self.volumeChart = LineChartView(
            "Frequency (Hz)", "|D| (m³)", readout=volumeReadout, curveNames=modelNames,
            title=volumeTitle,
        )
        for chart in (self.velocityChart, self.volumeChart):
            chart.setMinimumHeight(360)
        self.chartGrid = ResponsiveGrid((self.velocityChart, self.volumeChart))
        layout.addWidget(self.chartGrid, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)

    def termsText(self) -> str:
        inputs = self.inputs
        if not isinstance(inputs, PlateInputs):
            return ""
        return f"P = {inputs.actuation.xTerms}, Q = {inputs.actuation.yTerms}"

    def clearGraph(self) -> None:
        self.velocityChart.clear()
        self.volumeChart.clear()

    def draw(self, response: PlateResponse) -> None:
        self.velocityChart.setCurves(response.frequencies,
                                     [response.staticVelocity, response.paepVelocity])
        self.volumeChart.setCurves(response.frequencies,
                                   [response.staticVolume, response.paepVolume])
        text = (
            f"Worked out at {len(response.frequencies):,} frequencies in "
            f"{response.seconds:.2f} s, with {self.termsText()} polynomial terms."
        )
        if response.leftOutZero:
            text += " 0 Hz is left out: at rest there is no velocity."
        if not response.hasStatic:
            text += " " + staticLeftOut
        if response.naturalFrequencies.size:
            listed = ", ".join(f"{value:.1f}" for value in response.naturalFrequencies[:12])
            more = " ..." if response.naturalFrequencies.size > 12 else ""
            text += f" P.A.E.P. natural frequencies in the band (undamped): {listed}{more} Hz."
        self.showStatus(text)
