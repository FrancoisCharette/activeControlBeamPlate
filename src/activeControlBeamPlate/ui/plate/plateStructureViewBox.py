"""The group on Plate > Active Control > Structure Views: one frequency, before and after control.

As Figures 7.16 to 7.31: a table of levels - mean square velocity, volume
displacement and normalized pseudo-power, before and after control and the
reduction - then the sound pressure over a half circle in the plane x = 0
(PolarPressureView), and under it the plate's transverse displacement before
and after control as contour maps (ContourMapView), side by side when there
is room. Worked out off the interface thread (WorkBox) by
plateStructureViewService, for the plate and frequency chosen above.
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

from activeControlBeamPlate.models.plateActiveControl import ControlPlate
from activeControlBeamPlate.models.plateStructureView import plateExampleAt
from activeControlBeamPlate.services.plateStructureViewService import (
    PlateStructureView,
    computeStructureView,
)
from activeControlBeamPlate.ui.beam.beamSideViewBox import differenceText, levelText
from activeControlBeamPlate.ui.widgets.contourMapView import ContourMapView
from activeControlBeamPlate.ui.widgets.polarPressureView import PolarPressureView
from activeControlBeamPlate.ui.widgets.responsiveGrid import ResponsiveGrid
from activeControlBeamPlate.ui.widgets.workBox import WorkBox

controlNames = ("Before Control", "After Control")
columnTitles = ("Before Control (dB)", "After Control (dB)", "Difference (dB)")
rowTitles = ("Mean Square Velocity", "Volume Displacement", "Normalized Pseudo-Power")
pressureTitle = "Pressure in the Plane x = 0, at 1.2 m"
mapTitles = ("Transverse Displacement Before Control", "Transverse Displacement After Control")
caption = (
    "With 1 V on the primary actuator, before control and with the secondary at the voltage "
    "that cancels the volume displacement (section 7.3). Table: the mean square velocity (eq. "
    "5.12, dB re 1 m²/s²), the volume displacement (eq. 5.14, dB re 1 m³ - the thesis's "
    "tables call it volume velocity) and the pseudo-power radiated over the half plane x = 0 "
    "(eqs. 7.6 and 7.7), normalized so a pressure the same at every angle gives its own "
    "level. Pressure: in the plane x = 0 through the plate's middle, across its width L_y, "
    "1.2 m away, from θ = -90° to 90°, in dB SPL (re 20 µPa rms); the plate is baffled, in air "
    "at 20 °C. The thesis gives neither its distance nor its normalization, and its levels "
    "stand higher; compare reductions and shapes. Displacement: w(x, y) as the primary's "
    "voltage peaks, the plate seen from the front, x along its length from the left, y up its "
    "width; each map has its own scale, the band about zero - nodal lines, clamped edges - in "
    "the page's colour, and the actuators dashed: P the primary, S the secondary."
)
blockedText = (
    "Nothing is worked out while a value on Configuration > Parameters or Actuation has a "
    "problem."
)
unsolvableText = (
    "The plate's response or its control has no single solution at this frequency: eq. 5.10 "
    "is singular, or the secondary actuator moves no volume. Choose another frequency."
)


def titleFor(plate: ControlPlate, frequency: float) -> str:
    example = plateExampleAt(plate, frequency)
    figure = f" ({example.figures})" if example else ""
    return f"Before and After Control at {frequency:g} Hz{figure}"


class PlateStructureViewBox(WorkBox):
    def __init__(self, plate: ControlPlate, frequency: float,
                 parent: QWidget | None = None) -> None:
        super().__init__(titleFor(plate, frequency), partial(computeStructureView, frequency),
                         blockedText, parent, unsolvableText=unsolvableText)
        layout = QVBoxLayout(self)
        self.table = self.buildTable()
        layout.addWidget(self.table)
        self.pressureView = PolarPressureView(controlNames, pressureTitle, halfCircle=True,
                                              spanLabel="L_y")
        self.pressureView.setEnds(("clamped", "clamped"))
        self.pressureView.setMinimumHeight(380)
        layout.addWidget(self.pressureView, 1)  # takes what height is spare
        self.beforeMap = ContourMapView(mapTitles[0])
        self.afterMap = ContourMapView(mapTitles[1])
        for contourMap in (self.beforeMap, self.afterMap):
            contourMap.setMinimumHeight(380)
        self.mapGrid = ResponsiveGrid((self.beforeMap, self.afterMap))
        layout.addWidget(self.mapGrid)
        captionLabel = QLabel(caption)
        captionLabel.setWordWrap(True)
        captionLabel.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(captionLabel)
        layout.addWidget(self.statusLabel)
        self.clearTable()
        self.fitTable()

    def buildTable(self) -> QTableWidget:
        table = QTableWidget(len(rowTitles), len(columnTitles))
        table.setObjectName("structureViewTable")
        table.setHorizontalHeaderLabels(columnTitles)
        table.setVerticalHeaderLabels(rowTitles)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        return table

    def setChoice(self, plate: ControlPlate, frequency: float) -> None:
        """Work it out for another plate or frequency, from the next request on."""
        self.compute = partial(computeStructureView, frequency)
        self.setTitle(titleFor(plate, frequency))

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
        self.beforeMap.clear()
        self.afterMap.clear()

    def draw(self, view: PlateStructureView) -> None:
        for row, levels in enumerate((view.velocity, view.volume, view.pseudoPower)):
            self.setCell(row, 0, levelText(levels.before))
            self.setCell(row, 1, levelText(levels.after))
            self.setCell(row, 2, differenceText(levels))
        self.pressureView.setCurves(view.angles, [view.pressureBefore, view.pressureAfter])
        outlines = [(outline.name, outline.left, outline.bottom, outline.right, outline.top)
                    for outline in view.actuators]
        self.beforeMap.setField(view.xPositions, view.yPositions, view.displacementBefore,
                                outlines)
        self.afterMap.setField(view.xPositions, view.yPositions, view.displacementAfter,
                               outlines)
        voltage = view.secondaryVoltage
        xTerms, yTerms = view.terms
        self.showStatus(
            f"Worked out in {view.seconds:.2f} s, with P = {xTerms}, Q = {yTerms} polynomial "
            f"terms. The secondary actuator needs {abs(voltage):.3g} V for 1 V on the primary."
        )

    def onFailed(self, message: str) -> None:
        self.clearGraph()
        super().onFailed(message)
