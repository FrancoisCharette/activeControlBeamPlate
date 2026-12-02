"""The Sensor Output group on Beam > Sensing > Volume Displacement Output (Figs. 3.9, 3.12).

Two PVDF films shaped to measure volume displacement, on one beam: one shaped
for the beam with its actuators, one for the beam alone. The upper graph is
their voltages over the frequency band, as Figure 3.9; the lower one sets the
volume displacement each film reports - its voltage over its sensitivity -
against the beam's own, as Figure 3.12. Both on log scales as the thesis
draws them, worked out off the interface thread (BeamWorkBox) by
pvdfOutputService, for the beam and the way of working them out chosen above.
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
volumeNames = (
    "Volume Displacement, Eq. 3.9",
    "Read by the Film Shaped With Actuators",
    "Read by the Film Shaped Without Actuators",
)
caption = (
    "Upper graph: the voltage of each film, for the voltage driving the beam - 1 V on the "
    "primary actuator for the thesis's beams, so it reads as sensor volts per primary volt. "
    "Lower graph: the beam's volume displacement, and the one each film reports - its voltage "
    "divided by the volts per m³ it was designed to give - so a perfect volume displacement "
    "sensor lies on the solid line. Both films are on the same beam, the one with its "
    "actuators; it is bent only, so they read its bending strain alone, as eq. 3.10 writes it."
)
blockedText = "The curves are not worked out while a value they depend on has a problem."


def outputReadout(frequency: float, shapedWith: float, shapedWithout: float) -> str:
    """The upper cursor's label: the frequency and both films' voltages there."""
    return (
        f"{frequency:g} Hz\nWith actuators = {shapedWith:.3e} V\n"
        f"Without actuators = {shapedWithout:.3e} V"
    )


def volumeReadout(frequency: float, volume: float, readWith: float, readWithout: float) -> str:
    """The lower cursor's label: the beam's volume displacement and what each film reports."""
    return (
        f"{frequency:g} Hz\nVolume displacement = {volume:.3e} m³\n"
        f"Read with actuators = {readWith:.3e} m³\nRead without actuators = {readWithout:.3e} m³"
    )


class BeamPvdfOutputBox(BeamWorkBox):
    def __init__(self, beam: OutputBeam, method: SignalMethod,
                 parent: QWidget | None = None) -> None:
        super().__init__("Sensor Output", partial(computePvdfOutput, beam), blockedText, parent)
        self.method = method
        self.output: PvdfOutput | None = None
        layout = QVBoxLayout(self)
        self.chart = LineChartView(
            "Frequency (Hz)", "Sensor Voltage Output (V)", readout=outputReadout,
            curveNames=curveNames, title="Sensor Voltages (Figure 3.9)",
        )
        self.volumeChart = LineChartView(
            "Frequency (Hz)", "Volume Displacement (m³)", readout=volumeReadout,
            curveNames=volumeNames,
            title="Volume Displacement and What the Films Read (Figure 3.12)",
        )
        layout.addWidget(self.chart, 1)
        layout.addWidget(self.volumeChart, 1)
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
        self.volumeChart.clear()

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
        output = self.output
        shapedWith, shapedWithout = output.curves(self.method)
        self.chart.setCurves(output.frequencies, [shapedWith, shapedWithout])
        readWith, readWithout = output.readVolumes(self.method)
        self.volumeChart.setCurves(
            output.frequencies, [output.volumeDisplacement, readWith, readWithout]
        )

    def onFailed(self, message: str) -> None:
        self.clearGraph()
        super().onFailed(message)
