"""Tests for the Plate > Actuation tab and its graphs (Figures 5.2 and 5.3)."""

from __future__ import annotations

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QGroupBox

from activeControlBeamPlate.models.plateActuation import DrivenActuator, PlateActuation
from activeControlBeamPlate.services import plateActuationService
from activeControlBeamPlate.ui.plate.plateActuationView import PlateActuationView
from activeControlBeamPlate.ui.plate.plateResponseBox import (
    modelNames,
    staticLeftOut,
    velocityReadout,
    volumeReadout,
)
from activeControlBeamPlate.ui.plate.plateView import PlateView


def newView(qtbot) -> PlateActuationView:
    view = PlateActuationView()
    qtbot.addWidget(view)
    return view


def waitForCurves(qtbot, view: PlateActuationView) -> None:
    qtbot.waitUntil(lambda: "Worked out" in view.responseBox.statusLabel.text(), timeout=20_000)


def testItHasTheActuatorTheVoltageTheBandAndTheGraphs(qtbot) -> None:
    view = newView(qtbot)

    groups = [box.title() for box in view.findChildren(QGroupBox)]
    assert groups == ["Driven Actuator", "Applied Voltage", "Frequency Band",
                      "Mean Square Velocity and Volume Displacement"]
    assert [button.text() for button in view.actuatorButtons.values()] == [
        "Primary", "Secondary"
    ]
    assert list(view.inputs) == [
        "voltageAmplitude", "frequencyStart", "frequencyEnd", "frequencyStep", "xTerms", "yTerms",
    ]


def testItOpensOnFigures52And53(qtbot) -> None:
    view = newView(qtbot)
    view.show()

    waitForCurves(qtbot, view)

    assert view.actuation() == PlateActuation()
    assert view.actuatorButtons[DrivenActuator.primary].isChecked()
    assert view.countLabel.text() == "800 frequencies, from 1 Hz."
    box = view.responseBox
    for chart in (box.velocityChart, box.volumeChart):
        assert [series.name() for series in chart.seriesList] == list(modelNames)
        assert chart.pointCount() == 800
    assert box.velocityChart.chart().title() == "Mean Square Velocity (Figure 5.2)"
    assert box.volumeChart.chart().title() == "Volume Displacement (Figure 5.3)"
    assert "P = 12, Q = 12" in box.statusLabel.text()
    assert "76.7" in box.statusLabel.text()


def testAChangeIsKept(qtbot) -> None:
    view = newView(qtbot)

    view.actuatorButtons[DrivenActuator.secondary].setChecked(True)
    view.inputs["frequencyEnd"].setValue(400.0)
    view.inputs["xTerms"].setValue(10)

    saved = plateActuationService.loadActuation()
    assert saved == PlateActuation(actuator=DrivenActuator.secondary, frequencyEnd=400.0,
                                   xTerms=10)
    assert isinstance(saved.xTerms, int)


def testAProblemIsSaidAndStopsTheCurves(qtbot) -> None:
    view = newView(qtbot)
    view.show()

    view.inputs["frequencyEnd"].setValue(0.5)

    assert view.problemLabel.isVisible()
    assert "end of the frequency band" in view.problemLabel.text()
    assert "not worked out" in view.responseBox.statusLabel.text()
    assert view.responseBox.velocityChart.pointCount() == 0


def testRestoreBringsBackTheDefaults(qtbot) -> None:
    view = newView(qtbot)
    view.inputs["voltageAmplitude"].setValue(5.0)
    statuses: list[str] = []
    view.statusMessage.connect(statuses.append)

    view.restoreButton.click()

    assert view.actuation() == PlateActuation()
    assert plateActuationService.loadActuation() == PlateActuation()
    assert statuses == ["Plate actuation set to the default values."]


def testItFollowsTheParametersTab(qtbot) -> None:
    plate = PlateView()
    qtbot.addWidget(plate)
    parameters = plate.configurationView.parametersView
    actuation = plate.actuationView

    parameters.inputs["primaryActuator/positionY"].setValue(300.0)

    assert actuation.configuration.primaryActuator.positionY == 300.0
    assert "not worked out" in actuation.responseBox.statusLabel.text()


def testTheStaticCurveIsDrawnOnlyWhileAllFourEdgesAreSimplySupported(qtbot) -> None:
    plate = PlateView()
    qtbot.addWidget(plate)
    plate.show()
    plate.tabs.setCurrentWidget(plate.actuationView)
    box = plate.actuationView.responseBox
    conditions = plate.configurationView.parametersView.edgesBox.conditionButtons
    waitForCurves(qtbot, plate.actuationView)
    for chart in (box.velocityChart, box.volumeChart):
        assert chart.shownNames() == list(modelNames)
        assert chart.chart().legend().isVisible()

    menuAction(conditions["edgeXNegative"], "Clamped").trigger()
    qtbot.waitUntil(lambda: staticLeftOut in box.statusLabel.text(), timeout=20_000)

    for chart in (box.velocityChart, box.volumeChart):
        assert chart.shownNames() == ["P.A.E.P. Model"]
        assert not chart.chart().legend().isVisible()
        assert chart.seriesList[0].count() == 0
        assert chart.seriesList[1].count() == 800
    chart = box.volumeChart
    middle = chart.mapFromScene(chart.chart().mapToScene(chart.chart().plotArea().center()))
    assert chart.moveCursorTo(QPointF(middle))
    assert "Static" not in chart.cursor.text()
    assert "P.A.E.P." in chart.cursor.text()

    menuAction(conditions["all"], "Simply Supported").trigger()
    qtbot.waitUntil(lambda: staticLeftOut not in box.statusLabel.text()
                    and "Worked out" in box.statusLabel.text(), timeout=20_000)
    assert box.velocityChart.shownNames() == list(modelNames)


def menuAction(button, text: str):
    return next(action for action in button.menu().actions() if action.text() == text)


def testTheCursorsSayBothModels() -> None:
    assert velocityReadout(77.0, 9.6e-7, 6.9e-7) == (
        "77 Hz\nStatic = 9.600e-07 (m/s)²\nP.A.E.P. = 6.900e-07 (m/s)²")
    assert volumeReadout(10.0, 3.1e-9, 3.09e-9) == (
        "10 Hz\nStatic = 3.100e-09 m³\nP.A.E.P. = 3.090e-09 m³")
    # The static model left out: its value comes as NaN, and only P.A.E.P.'s is said.
    assert volumeReadout(10.0, float("nan"), 3.09e-9) == "10 Hz\nP.A.E.P. = 3.090e-09 m³"
