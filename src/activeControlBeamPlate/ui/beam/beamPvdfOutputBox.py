"""The Sensor Signals group on Beam > Sensing > Volume Displacement Output (Figure 3.9).

Two PVDF films shaped to measure volume displacement, on one beam: one shaped
for the beam with its actuators, one for the beam alone. Their voltages over
the frequency band, on a log scale as the thesis draws them - worked out off
the interface thread (BeamWorkBox) by pvdfOutputService, for the beam and the
way of working them out chosen above the graph.
"""

from __future__ import annotations

from functools import partial

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from activeControlBeamPlate.models.pvdfOutput import OutputBeam, SignalMethod
from activeControlBeamPlate.services.pvdfOutputService import PvdfOutput, computePvdfOutput
from activeControlBeamPlate.ui.beam.beamWorkBox import BeamWorkBox
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView

curveNames = ("Shaped for the Beam With Actuators", "Shaped for the Beam Without Actuators")
caption = (
    "The voltage of each film, for the voltage driving the beam - 1 V on the primary actuator "
    "for Table 3.2's beam, so it reads as Figure 3.9's sensor volts per primary volt. Both "
    "films are on the same beam, the one with its actuators; it is bent only, so they read "
    "its bending strain alone, as eq. 3.10 writes it. Each film is as wide as the beam where "
    "it is widest."
)
blockedText = "The curves are not worked out while a value they depend on has a problem."


def outputReadout(frequency: float, shapedWith: float, shapedWithout: float) -> str:
    """The cursor's label: the frequency and both films' voltages there."""
    return (
        f"{frequency:g} Hz\nWith actuators = {shapedWith:.3e} V\n"
        f"Without actuators = {shapedWithout:.3e} V"
    )


class BeamPvdfOutputBox(BeamWorkBox):
    def __init__(self, beam: OutputBeam, method: SignalMethod,
                 parent: QWidget | None = None) -> None:
        super().__init__("Sensor Signals", partial(computePvdfOutput, beam), blockedText, parent)
        self.method = method
        self.output: PvdfOutput | None = None
        layout = QVBoxLayout(self)
        self.chart = LineChartView(
            "Frequency (Hz)", "Sensor Voltage Output (V)", readout=outputReadout,
            curveNames=curveNames,
        )
        layout.addWidget(self.chart, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)

    def setBeam(self, beam: OutputBeam) -> None:
        """Work the curves out for another beam, from the next request on."""
        self.compute = partial(computePvdfOutput, beam)

    def setMethod(self, method: SignalMethod) -> None:
        """Redraw the curves already worked out, the other way: both ways are worked out."""
        self.method = method
        if self.output is not None:
            self.drawCurves()

    def clearGraph(self) -> None:
        self.output = None
        self.chart.clear()

    def draw(self, output: PvdfOutput) -> None:
        self.output = output
        self.drawCurves()
        text = (
            f"Worked out at {len(output.frequencies):,} frequencies in {output.seconds:.2f} s, "
            f"with {self.termsText()} polynomial terms (set on Actuation)."
        )
        if output.leftOutZero:
            text += " 0 Hz is left out."
        self.showStatus(text)

    def drawCurves(self) -> None:
        shapedWith, shapedWithout = self.output.curves(self.method)
        self.chart.setCurves(self.output.frequencies, [shapedWith, shapedWithout])

    def onFailed(self, message: str) -> None:
        self.clearGraph()
        super().onFailed(message)
