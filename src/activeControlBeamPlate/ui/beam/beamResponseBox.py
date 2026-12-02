"""The Mean Square Velocity group at the bottom of Beam > Actuation (Figure 2.8).

The beam's transverse mean square velocity, eq. 2.30, over the frequency band,
on a logarithmic scale as the thesis draws it - worked out from everything the
Configuration and Actuation tabs hold, by solving eq. 2.29 with polynomials
(acpaModel), each time any of it changes, off the interface thread
(BeamWorkBox).

The number of polynomial terms, P and Q, sits here because it only matters to
the graphs; it is kept with the rest of the actuation, and Beam > Sensing uses
it too.

Moving the mouse along the curve shows a cursor with the frequency and the
mean square velocity at that point (LineChartView).
"""

from __future__ import annotations

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSpinBox, QVBoxLayout, QWidget

from activeControlBeamPlate.services.beamActuationService import termLimits
from activeControlBeamPlate.services.beamResponseService import BeamResponse, computeResponse
from activeControlBeamPlate.ui.beam.beamWorkBox import BeamWorkBox
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView

caption = (
    "Transverse mean square velocity ⟨ẇ²⟩ of the beam, eq. 2.30, for the voltage above - "
    "as Figure 2.8 of the thesis shows it for the free-free beam of Table 2.2. At 1 V it "
    "reads as the thesis's (m²/s²)/V²."
)
blockedText = (
    "The curve is not worked out while a value on this tab or on Configuration > Parameters "
    "has a problem."
)


def responseReadout(frequency: float, velocity: float) -> str:
    """The cursor's label: where on the curve it is, in the graph's own units."""
    return f"{frequency:g} Hz\n⟨ẇ²⟩ = {velocity:.3e} (m/s)²"


termsTip = (
    "The polynomials (2x/L)^p of eqs. 2.26-2.27: P for the axial displacement, Q for the "
    "transverse. About twice as many as there are modes in the band; the thesis used 6 and 18."
)


class BeamResponseBox(BeamWorkBox):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Mean Square Velocity", computeResponse, blockedText, parent)
        layout = QVBoxLayout(self)

        termsRow = QHBoxLayout()
        self.termInputs: dict[str, QSpinBox] = {}
        for field, label in (("axialTerms", "Axial Terms, P"),
                             ("transverseTerms", "Transverse Terms, Q")):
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

        self.chart = LineChartView("Frequency (Hz)", "⟨ẇ²⟩ ((m/s)²)", readout=responseReadout)
        layout.addWidget(self.chart, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)

    def clearGraph(self) -> None:
        self.chart.clear()

    def draw(self, response: BeamResponse) -> None:
        self.chart.setCurve(response.frequencies, response.meanSquareVelocity)
        text = (
            f"Worked out at {len(response.frequencies):,} frequencies in "
            f"{response.seconds:.2f} s, with {self.termsText()} polynomial terms."
        )
        if response.leftOutZero:
            text += " 0 Hz is left out: at rest there is no velocity."
        if response.naturalFrequencies.size:
            listed = ", ".join(f"{value:.1f}" for value in response.naturalFrequencies[:12])
            more = " ..." if response.naturalFrequencies.size > 12 else ""
            text += f" Natural frequencies in the band (undamped): {listed}{more} Hz."
        self.showStatus(text)
