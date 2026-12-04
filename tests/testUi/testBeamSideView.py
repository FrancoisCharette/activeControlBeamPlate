"""Tests for the Beam > Active Control > Side View tab (Figures 4.17 to 4.22)."""

from __future__ import annotations

import numpy as np
import pytest
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QLabel

from activeControlBeamPlate.models.activeControl import ControlBeam
from activeControlBeamPlate.models.sideView import SideViewChoice, thesisExamples
from activeControlBeamPlate.services import sideViewService
from activeControlBeamPlate.services.sideViewService import Levels
from activeControlBeamPlate.ui.beam.beamSideView import BeamSideView
from activeControlBeamPlate.ui.beam.beamSideViewBox import differenceText, levelText, titleFor
from activeControlBeamPlate.ui.beam.beamView import BeamView
from activeControlBeamPlate.ui.widgets.lineChartView import linearLabel
from activeControlBeamPlate.ui.widgets.polarPressureView import PolarPressureView, scaleTop
from activeControlBeamPlate.ui.widgets.responsiveGrid import ResponsiveGrid


def shownSideView(qtbot) -> tuple[BeamView, BeamSideView]:
    """Beam, on screen, with Active Control > Side View open; keep the beam, qtbot won't."""
    beam = BeamView()
    qtbot.addWidget(beam)
    beam.resize(1300, 900)
    beam.show()
    activeControl = beam.activeControlView
    activeControl.tabs.setCurrentWidget(activeControl.sideView)
    beam.tabs.setCurrentWidget(activeControl)
    return beam, activeControl.sideView


def waitForPlots(qtbot, view: BeamSideView) -> None:
    qtbot.waitUntil(lambda: "Worked out" in view.sideBox.statusLabel.text(), timeout=20_000)


def testNothingIsWorkedOutUntilTheTabIsShown(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)
    beam.show()
    beam.tabs.setCurrentWidget(beam.activeControlView)  # on Acoustic Radiation
    qtbot.wait(300)

    view = beam.activeControlView.sideView
    assert view.sideBox.worker is None
    assert view.pending

    beam.activeControlView.tabs.setCurrentWidget(view)
    waitForPlots(qtbot, view)


def testItOpensOnFigure417(qtbot) -> None:
    _beam, view = shownSideView(qtbot)

    waitForPlots(qtbot, view)

    assert view.beamBox.currentData() is ControlBeam.table34
    assert view.frequencyBox.value() == 100.0
    assert view.exampleBox.currentText() == "Figure 4.17, 100 Hz"
    box = view.sideBox
    assert box.title() == "Before and After Control at 100 Hz (Figure 4.17)"
    texts = [[box.table.item(row, column).text() for column in range(3)] for row in range(3)]
    assert texts[1][1] == "−∞"  # the volume displacement is cancelled
    assert texts[1][2] == "—"
    assert float(texts[0][2]) > 0  # less velocity after control
    assert float(texts[2][2]) > 20  # and far less sound
    assert [series.name() for series in box.deflectionChart.seriesList] == [
        "Before Control", "After Control"
    ]
    assert box.pressureView.angles.size == sideViewService.angleCount
    assert len(box.pressureView.levels) == 2
    assert box.pressureView.ends == ("clamped", "free")
    assert "secondary actuator needs" in box.statusLabel.text()


def testChoosingAnExampleSetsTheFrequency(qtbot) -> None:
    _beam, view = shownSideView(qtbot)
    waitForPlots(qtbot, view)
    view.beamBox.setCurrentIndex(view.beamBox.findData(ControlBeam.table32))
    assert view.exampleBox.currentText() == "None"

    index = view.exampleBox.findText("Figure 4.21, 625 Hz")
    view.exampleBox.setCurrentIndex(index)
    view.exampleBox.activated.emit(index)

    assert view.beamBox.currentData() is ControlBeam.table34
    assert view.frequencyBox.value() == 625.0
    assert "(Figure 4.21)" in view.sideBox.title()
    waitForPlots(qtbot, view)


def testAnotherFrequencyIsNoExample(qtbot) -> None:
    _beam, view = shownSideView(qtbot)
    waitForPlots(qtbot, view)

    view.frequencyBox.setValue(250.0)

    assert view.exampleBox.currentText() == "None"
    assert view.sideBox.title() == "Before and After Control at 250 Hz"
    waitForPlots(qtbot, view)


def testTheChoiceIsKept(qtbot) -> None:
    sideViewService.saveChoice(SideViewChoice(ControlBeam.table32, 333.0))

    view = BeamSideView()
    qtbot.addWidget(view)

    assert view.beamBox.currentData() is ControlBeam.table32
    assert view.frequencyBox.value() == 333.0


def testTheExamplesAreTheThesisFigures() -> None:
    assert [example.figure for example in thesisExamples] == [
        "4.17", "4.18", "4.19", "4.20", "4.21", "4.22"
    ]
    assert titleFor(ControlBeam.table32, 100.0) == "Before and After Control at 100 Hz"


def testTheTableText() -> None:
    assert levelText(-12.345) == "-12.3"
    assert levelText(float("-inf")) == "−∞"
    assert differenceText(Levels(-10.0, -30.0)) == "20.0"
    assert differenceText(Levels(-10.0, float("-inf"))) == "—"


def testTinyStepsAreLabelledInScientificNotation() -> None:
    assert linearLabel(0, 2e-8) == "0"
    assert linearLabel(2, 2e-8) == "4e-08"
    assert linearLabel(3, 0.5) == "1.5"


def testThePolarScale(qtbot) -> None:
    view = PolarPressureView(("Before Control", "After Control"), "Pressure")
    qtbot.addWidget(view)
    angles = np.linspace(0.0, 90.0, 91)

    view.setCurves(angles, [np.full(91, 43.2), np.full(91, float("-inf"))])

    assert view.top == 50.0
    assert view.ringLabels() == ["-10", "10", "30", "50 dB"]
    assert scaleTop([np.full(3, float("-inf"))]) == 0.0


def testThePolarCursor(qtbot) -> None:
    view = PolarPressureView(("Before Control", "After Control"))
    qtbot.addWidget(view)
    view.resize(600, 500)
    angles = np.linspace(0.0, 90.0, 91)
    view.setCurves(angles, [np.full(91, 43.2), np.full(91, float("-inf"))])
    origin, radius = view.frame()

    theta = np.radians(40.0)
    inside = QPointF(origin.x() + 0.5 * radius * np.sin(theta),
                     origin.y() - 0.5 * radius * np.cos(theta))
    assert view.moveCursorTo(inside)
    assert view.cursorText(view.cursorIndex) == "θ = 40°\nBefore = 43.2 dB\nAfter = none"

    assert not view.moveCursorTo(QPointF(origin.x() - radius / 2, origin.y() - 10))
    assert view.cursorIndex is None


def testThePolarPlotIsCentredWhenTall(qtbot) -> None:
    view = PolarPressureView(("Before Control",))
    qtbot.addWidget(view)
    view.resize(400, 1200)

    origin, radius = view.frame()

    assert radius < 200
    assert origin.y() - radius > 200  # not left at the top with the room below


@pytest.mark.parametrize(("count", "expected"), [
    (2, [(0, 0, 1), (0, 1, 1)]),
    (3, [(0, 0, 1), (0, 1, 1), (1, 0, 2)]),
])
def testTheGridPutsALastWidgetAloneAcrossBoth(qtbot, count, expected) -> None:
    grid = ResponsiveGrid([QLabel(str(i)) for i in range(count)])
    qtbot.addWidget(grid)

    grid.arrange(2)
    assert grid.places() == expected
    grid.arrange(1)
    assert grid.places() == [(row, 0, 1) for row in range(count)]
