"""Tests for the Plate > Active Control > Structure Views tab (Figures 7.16 to 7.31)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPointF

from activeControlBeamPlate.models.plateActiveControl import ControlPlate
from activeControlBeamPlate.models.plateStructureView import PlateStructureChoice
from activeControlBeamPlate.services import plateStructureViewService
from activeControlBeamPlate.ui.plate.plateStructureViewBox import blockedText
from activeControlBeamPlate.ui.plate.plateStructureViewsView import PlateStructureViewsView
from activeControlBeamPlate.ui.plate.plateView import PlateView
from activeControlBeamPlate.ui.widgets.contourMapView import ContourMapView
from activeControlBeamPlate.ui.widgets.polarPressureView import PolarPressureView


def shownView(qtbot) -> tuple[PlateView, PlateStructureViewsView]:
    """Plate, on screen, on Active Control > Structure Views."""
    plate = PlateView()
    qtbot.addWidget(plate)
    plate.resize(1400, 1600)
    plate.show()
    control = plate.activeControlView
    control.tabs.setCurrentWidget(control.structureViewsView)
    plate.tabs.setCurrentWidget(control)
    return plate, control.structureViewsView


def waitForIt(qtbot, view: PlateStructureViewsView, text: str = "Worked out") -> None:
    qtbot.waitUntil(lambda: text in view.structureBox.statusLabel.text(), timeout=10_000)


def testNothingIsWorkedOutUntilTheTabIsShown(qtbot) -> None:
    plate = PlateView()
    qtbot.addWidget(plate)
    plate.show()
    qtbot.wait(400)

    view = plate.activeControlView.structureViewsView
    assert view.structureBox.worker is None
    assert view.pending


def testItOpensOnFigure716(qtbot) -> None:
    plate, view = shownView(qtbot)

    waitForIt(qtbot, view)

    box = view.structureBox
    assert view.plateBox.currentData() is ControlPlate.table53
    assert view.frequencyBox.value() == 125.0
    assert view.exampleBox.currentText() == "Figure 7.16 and measured 7.24, 125 Hz"
    assert box.title() == "Before and After Control at 125 Hz (Figure 7.16 and measured 7.24)"
    assert box.table.item(1, 1).text() == "−∞"
    assert float(box.table.item(2, 2).text()) == pytest.approx(24.4, abs=1.5)
    assert isinstance(box.pressureView, PolarPressureView) and box.pressureView.halfCircle
    assert isinstance(box.beforeMap, ContourMapView)
    assert box.beforeMap.hasField() and box.afterMap.hasField()
    assert [outline[0] for outline in box.beforeMap.outlines] == ["Primary", "Secondary"]


def testAThesisExampleSetsTheFrequency(qtbot) -> None:
    plate, view = shownView(qtbot)
    waitForIt(qtbot, view)

    index = view.exampleBox.findText("Figure 7.23, 419 Hz")
    view.exampleBox.setCurrentIndex(index)
    view.exampleBox.activated.emit(index)

    assert view.frequencyBox.value() == 419.0
    waitForIt(qtbot, view)
    assert "(Figure 7.23)" in view.structureBox.title()
    assert plateStructureViewService.loadChoice().frequency == 419.0


def testAnotherFrequencyIsNoExample(qtbot) -> None:
    plate, view = shownView(qtbot)
    waitForIt(qtbot, view)

    view.frequencyBox.setValue(200.0)

    assert view.exampleBox.currentIndex() == 0
    assert view.structureBox.title() == "Before and After Control at 200 Hz"


def testTheConfiguredPlateUsesActuationsTerms(qtbot) -> None:
    plateStructureViewService.saveChoice(PlateStructureChoice(ControlPlate.configured, 150.0))
    plate, view = shownView(qtbot)
    plate.actuationView.inputs["xTerms"].setValue(8)

    waitForIt(qtbot, view, "P = 8, Q = 12")
    assert view.structureBox.beforeMap.x[-1] == pytest.approx(480.0)
    plate.actuationView.inputs["frequencyStep"].setValue(0.0)
    qtbot.waitUntil(lambda: view.structureBox.statusLabel.text() == blockedText, timeout=5_000)


def testTheCursorsReadTheHalfCircleAndTheMap(qtbot) -> None:
    plate, view = shownView(qtbot)
    waitForIt(qtbot, view)
    box = view.structureBox

    origin, radius = box.pressureView.frame()
    left = QPointF(origin.x() - radius * 0.5, origin.y() - 2)
    assert box.pressureView.moveCursorTo(left)
    assert box.pressureView.angles[box.pressureView.cursorIndex] < -80

    rect = box.beforeMap.mapRect()
    assert box.beforeMap.moveCursorTo(rect.center())
    x = box.beforeMap.x[-1] / 2
    assert "w = " in box.beforeMap.cursorText(x, box.beforeMap.y[-1] / 2)
    assert not box.beforeMap.moveCursorTo(QPointF(rect.right() + 50, rect.top()))
