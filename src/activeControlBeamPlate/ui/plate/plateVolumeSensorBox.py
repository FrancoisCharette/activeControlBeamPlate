"""The graphs of Plate > Sensing > Volume Displacement: Figure 6.4 (a), (b) and (c).

The shape of each PVDF strip, drawn as its outline ±F̂ along the plate, as
Figure 6.4 draws it, the two side by side when there is room
(ResponsiveGrid); under them, on a logarithmic scale, the strips' signal and
the plate's volume displacement over the band. All three are worked out by
plateVolumeSensorService from the strips above and the plate chosen, off
the interface thread (WorkBox), each time any of it changes.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from activeControlBeamPlate.services.plateVolumeSensorService import (
    SensorResponse,
    computeSensor,
)
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView
from activeControlBeamPlate.ui.widgets.responsiveGrid import ResponsiveGrid
from activeControlBeamPlate.ui.widgets.workBox import WorkBox

signalNames = ("Sensor Signal (eqs. 6.13 + 6.18)", "Volume Displacement")
xShapeTitle = "Shape of the Strip Along x (Figure 6.4a)"
yShapeTitle = "Shape of the Strip Along y (Figure 6.4b)"
signalTitle = "Sensor Signal and Volume Displacement (Figure 6.4c)"
caption = (
    "(a), (b): each strip's shape F̂, between −1 and 1, drawn as its outline ±F̂ along the "
    "plate from its corner; where F̂ is negative the film is laid the other way up. "
    "(c): the two strips' charge worked out across their real width (eqs. 6.13 and 6.18), as "
    "the volume it stands for (eq. 6.21), beside the plate's volume displacement (eq. 6.7), "
    "per volt. Where the two curves part, the strips are not a volume displacement sensor - "
    "Figure 6.4's case in the thesis. The thesis shapes the strips from measured modes and "
    "compares with the measured volume displacement; here both are the P.A.E.P. model's, and "
    "the film's e_zy is taken equal to its e_zx (Table 3.4 gives e_zx only)."
)
blockedText = (
    "The strips are not shaped while a value on this tab - or, for the configured plate, on "
    "Configuration > Parameters or Actuation - has a problem."
)
unsolvableText = (
    "Equation 6.22 has no single solution for strips here: no shapes make their charge the "
    "volume of each mode. Move x_ct or y_ct, or change R and S."
)


def shapeReadout(axis: str, position: float, upper: float, _lower: float) -> str:
    polarity = "+" if upper >= 0 else "−"
    return f"{axis} = {position:.1f} mm\nF̂ = {upper:.3f} ({polarity})"


def xShapeReadout(position: float, upper: float, lower: float) -> str:
    return shapeReadout("x", position, upper, lower)


def yShapeReadout(position: float, upper: float, lower: float) -> str:
    return shapeReadout("y", position, upper, lower)


def signalReadout(frequency: float, signal: float, volume: float) -> str:
    return f"{frequency:g} Hz\nSignal = {signal:.3e} m³\nVolume = {volume:.3e} m³"


def shapeChart(axis: str, title: str, readout: Callable[..., str]) -> LineChartView:
    chart = LineChartView(
        f"{axis} (mm)", f"F̂({axis})", readout=readout,
        curveNames=(f"F̂({axis})", f"−F̂({axis})"), logarithmic=False, title=title,
        outline=True,
    )
    chart.setMinimumHeight(240)
    return chart


class PlateVolumeSensorBox(WorkBox):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("PVDF Strips and Their Signal", computeSensor, blockedText, parent,
                         unsolvableText=unsolvableText)
        layout = QVBoxLayout(self)
        self.xShapeChart = shapeChart("x", xShapeTitle, xShapeReadout)
        self.yShapeChart = shapeChart("y", yShapeTitle, yShapeReadout)
        self.shapeGrid = ResponsiveGrid((self.xShapeChart, self.yShapeChart))
        layout.addWidget(self.shapeGrid)
        self.signalChart = LineChartView(
            "Frequency (Hz)", "|D| (m³)", readout=signalReadout, curveNames=signalNames,
            title=signalTitle,
        )
        self.signalChart.setMinimumHeight(360)
        layout.addWidget(self.signalChart, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)

    def charts(self) -> tuple[LineChartView, ...]:
        return self.xShapeChart, self.yShapeChart, self.signalChart

    def clearGraph(self) -> None:
        for chart in self.charts():
            chart.clear()

    def draw(self, response: SensorResponse) -> None:
        self.xShapeChart.setCurves(response.xPositions, [response.xShape, -response.xShape])
        self.yShapeChart.setCurves(response.yPositions, [response.yShape, -response.yShape])
        self.signalChart.setCurves(response.frequencies, [response.signal, response.volume])
        modes = ", ".join(f"{value:.1f}" for value in response.modeFrequencies)
        self.showStatus(
            f"Worked out at {response.frequencies.size:,} frequencies in "
            f"{response.seconds:.2f} s. The strips are shaped for the first "
            f"{response.modeFrequencies.size} modes (P.A.E.P., undamped): {modes} Hz."
        )
