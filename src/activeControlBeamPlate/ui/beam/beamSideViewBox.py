"""The group on Beam > Active Control > Side View: one frequency, before and after control.

As Figures 4.17 to 4.22: a table of levels - mean square velocity, volume
displacement and normalized pseudo-power, before and after control and the
reduction - then the sound pressure over a quarter circle above the beam
(PolarPressureView) and the beam's transverse deflection, side by side when
there is room. Worked out off the interface thread (BeamWorkBox) by
sideViewService, for the beam and frequency chosen above.
"""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from activeControlBeamPlate.models.activeControl import ControlBeam
from activeControlBeamPlate.models.sideView import exampleAt
from activeControlBeamPlate.services.sideViewService import Levels, SideView, computeSideView
from activeControlBeamPlate.ui.beam.beamWorkBox import BeamWorkBox
from activeControlBeamPlate.ui.widgets.lineChartView import LineChartView
from activeControlBeamPlate.ui.widgets.polarPressureView import PolarPressureView
from activeControlBeamPlate.ui.widgets.responsiveGrid import ResponsiveGrid

controlNames = ("Before Control", "After Control")
columnTitles = ("Before Control (dB)", "After Control (dB)", "Difference (dB)")
rowTitles = ("Mean Square Velocity", "Volume Displacement", "Normalized Pseudo-Power")
pressureTitle = "Pressure in the Beam's Longitudinal Plane, at 1.2 m"
deflectionTitle = "Transverse Deflection"
caption = (
    "With 1 V on the primary actuator, before control and with the secondary at the voltage "
    "that cancels the volume displacement (eq. 4.19). Table: the mean square velocity (eq. "
    "2.30, dB re 1 m²/s²), the volume displacement (eq. 3.9, dB re 1 m³ - the thesis's "
    "tables call it volume velocity) and the pseudo-power radiated over the quarter plane "
    "(eq. 4.21), normalized so a pressure the same at every angle gives its own level. "
    "Pressure: in the plane y = 0, 1.2 m from the beam's middle, from θ = 0° along the normal "
    "to 90° along the beam, in dB SPL (re 20 µPa rms); the beam is baffled, in air at 20 °C. "
    "Deflection: w(x) as the primary's voltage peaks. The thesis's pressure levels stand about "
    "36 dB above these; compare reductions and shapes."
)
blockedText = "Nothing is worked out while the terms on Actuation have a problem."


def levelText(value: float) -> str:
    """A level as the thesis's tables print it: -∞ where nothing is left."""
    return "−∞" if value == float("-inf") else f"{value:.1f}"


def differenceText(levels: Levels) -> str:
    return "—" if levels.after == float("-inf") else f"{levels.difference:.1f}"


def deflectionReadout(position: float, before: float, after: float) -> str:
    return f"x = {position:.3f} m\nBefore = {before:.3e} m\nAfter = {after:.3e} m"


def titleFor(beam: ControlBeam, frequency: float) -> str:
    example = exampleAt(beam, frequency)
    figure = f" (Figure {example.figure})" if example else ""
    return f"Before and After Control at {frequency:g} Hz{figure}"


class BeamSideViewBox(BeamWorkBox):
    def __init__(self, beam: ControlBeam, frequency: float,
                 parent: QWidget | None = None) -> None:
        super().__init__(titleFor(beam, frequency), partial(computeSideView, beam, frequency),
                         blockedText, parent)
        layout = QVBoxLayout(self)
        self.table = QTableWidget(len(rowTitles), len(columnTitles))
        self.table.setObjectName("sideViewTable")
        self.table.setHorizontalHeaderLabels(columnTitles)
        self.table.setVerticalHeaderLabels(rowTitles)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(self.table)

        self.pressureView = PolarPressureView(controlNames, pressureTitle)
        self.deflectionChart = LineChartView(
            "Position x (m)", "Deflection (m)", readout=deflectionReadout,
            curveNames=controlNames, logarithmic=False, title=deflectionTitle,
        )
        self.plotGrid = ResponsiveGrid((self.pressureView, self.deflectionChart))
        layout.addWidget(self.plotGrid, 1)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)
        self.clearTable()
        self.fitTable()

    def setChoice(self, beam: ControlBeam, frequency: float) -> None:
        """Work it out for another beam or frequency, from the next request on."""
        self.compute = partial(computeSideView, beam, frequency)
        self.setTitle(titleFor(beam, frequency))

    def fitTable(self) -> None:
        """Tall enough for its three rows and no more: it is a table, not a list."""
        table = self.table
        height = table.horizontalHeader().sizeHint().height() + 2 * table.frameWidth()
        height += sum(table.verticalHeader().sectionSize(row) for row in range(table.rowCount()))
        table.setFixedHeight(height)

    def clearTable(self) -> None:
        for row in range(self.table.rowCount()):
            for column in range(self.table.columnCount()):
                self.setCell(row, column, "")

    def setCell(self, row: int, column: int, text: str) -> None:
        item = QTableWidgetItem(text)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.setItem(row, column, item)

    def clearGraph(self) -> None:
        self.clearTable()
        self.pressureView.clear()
        self.deflectionChart.clear()

    def draw(self, view: SideView) -> None:
        for row, levels in enumerate((view.velocity, view.volume, view.pseudoPower)):
            self.setCell(row, 0, levelText(levels.before))
            self.setCell(row, 1, levelText(levels.after))
            self.setCell(row, 2, differenceText(levels))
        self.pressureView.setEnds(view.ends)
        self.pressureView.setCurves(view.angles, [view.pressureBefore, view.pressureAfter])
        self.deflectionChart.setCurves(view.positions,
                                       [view.deflectionBefore, view.deflectionAfter])
        voltage = view.secondaryVoltage
        self.showStatus(
            f"Worked out in {view.seconds:.2f} s, with {self.termsText()} polynomial terms (set "
            f"on Actuation). The secondary actuator needs {abs(voltage):.3g} V for 1 V on the "
            "primary."
        )

    def onFailed(self, message: str) -> None:
        self.clearGraph()
        super().onFailed(message)
