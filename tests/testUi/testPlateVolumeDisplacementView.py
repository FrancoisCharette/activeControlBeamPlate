"""Tests for Plate > Sensing > Volume Displacement: Figure 6.4."""

from __future__ import annotations

from PySide6.QtWidgets import QGroupBox

from activeControlBeamPlate.models.plateVolumeSensor import PlateVolumeSensor, SensorPlate
from activeControlBeamPlate.services import plateVolumeSensorService
from activeControlBeamPlate.ui.plate.plateView import PlateView
from activeControlBeamPlate.ui.plate.plateVolumeDisplacementView import (
    PlateVolumeDisplacementView,
)
from activeControlBeamPlate.ui.plate.plateVolumeSensorBox import (
    signalNames,
    signalReadout,
    xShapeReadout,
    yShapeReadout,
)


def newPlate(qtbot) -> tuple[PlateView, PlateVolumeDisplacementView]:
    """The plate too: a view whose parent is gone is deleted with it."""
    plate = PlateView()
    qtbot.addWidget(plate)
    return plate, plate.sensingView.volumeDisplacementView


def waitForCurves(qtbot, view: PlateVolumeDisplacementView, text: str = "Worked out") -> None:
    qtbot.waitUntil(lambda: text in view.sensorBox.statusLabel.text(), timeout=20_000)


def testItHasThePlateTheStripsAndTheGraphs(qtbot) -> None:
    plate, view = newPlate(qtbot)

    assert [view.plateBox.itemData(index) for index in range(view.plateBox.count())] == list(
        SensorPlate)
    assert [box.title() for box in view.findChildren(QGroupBox)] == [
        "PVDF Strips", "PVDF Strips and Their Signal"]
    assert list(view.inputs) == ["yCentre", "xCentre", "halfWidth", "xShapeTerms",
                                 "yShapeTerms"]
    assert "R + S = 7 modes" in view.modesLabel.text()


def testItOpensOnFigure64(qtbot) -> None:
    plate, view = newPlate(qtbot)

    waitForCurves(qtbot, view)

    assert view.currentSensor() == PlateVolumeSensor()
    box = view.sensorBox
    assert box.xShapeChart.chart().title() == "Shape of the Strip Along x (Figure 6.4a)"
    assert box.yShapeChart.chart().title() == "Shape of the Strip Along y (Figure 6.4b)"
    assert box.signalChart.chart().title() == (
        "Sensor Signal and Volume Displacement (Figure 6.4c)")
    for chart in (box.xShapeChart, box.yShapeChart):
        assert chart.pointCount() == 201
        assert not chart.chart().legend().isVisible()  # one strip's two edges
        upper, lower = chart.seriesList
        assert upper.pen().color() == lower.pen().color()
        assert upper.pen().style() == lower.pen().style()
    assert box.signalChart.shownNames() == list(signalNames)
    assert box.signalChart.pointCount() == 801
    assert "first 7 modes" in box.statusLabel.text()
    assert "140.5" in box.statusLabel.text()


def testAChangeIsKeptAndWorkedOut(qtbot) -> None:
    plate, view = newPlate(qtbot)
    waitForCurves(qtbot, view)

    view.inputs["xShapeTerms"].setValue(3)

    assert plateVolumeSensorService.loadSensor() == PlateVolumeSensor(xShapeTerms=3)
    assert "R + S = 6 modes" in view.modesLabel.text()
    waitForCurves(qtbot, view, "first 6 modes")


def testAStripOffThePlateIsSaidAndStopsTheCurves(qtbot) -> None:
    plate, view = newPlate(qtbot)
    plate.show()
    plate.tabs.setCurrentWidget(plate.sensingView)
    plate.sensingView.tabs.setCurrentWidget(view)

    view.inputs["yCentre"].setValue(5.0)

    assert view.problemLabel.isVisible()
    assert "strip along x" in view.problemLabel.text()
    assert "not shaped" in view.sensorBox.statusLabel.text()
    assert view.sensorBox.signalChart.pointCount() == 0


def testRestoreBringsBackFigure64(qtbot) -> None:
    plate, view = newPlate(qtbot)
    view.inputs["halfWidth"].setValue(4.0)
    view.plateBox.setCurrentIndex(1)
    statuses: list[str] = []
    view.statusMessage.connect(statuses.append)

    view.restoreButton.click()

    assert view.currentSensor() == PlateVolumeSensor()
    assert plateVolumeSensorService.loadSensor() == PlateVolumeSensor()
    assert statuses == ["PVDF strips set to Figure 6.4's values."]


def testTheConfiguredPlateFollowsActuation(qtbot) -> None:
    plate, view = newPlate(qtbot)
    view.plateBox.setCurrentIndex(list(SensorPlate).index(SensorPlate.configured))
    actuation = plate.actuationView
    actuation.inputs["frequencyStart"].setValue(100.0)
    actuation.inputs["frequencyEnd"].setValue(300.0)

    qtbot.waitUntil(lambda: view.sensorBox.signalChart.pointCount() == 201, timeout=20_000)

    assert view.sensor.plate is SensorPlate.configured
    assert view.sensorBox.xShapeChart.xValues[-1] == 480.0  # Table 5.1's plate

    actuation.inputs["frequencyEnd"].setValue(0.5)  # a problem on Actuation stops it

    assert "not shaped" in view.sensorBox.statusLabel.text()


def testTheCursorsSayTheShapeAndBothCurves() -> None:
    assert xShapeReadout(120.0, 0.25, -0.25) == "x = 120.0 mm\nF̂ = 0.250 (+)"
    assert yShapeReadout(80.0, -0.5, 0.5) == "y = 80.0 mm\nF̂ = -0.500 (−)"
    assert signalReadout(140.5, 2.03e-7, 2.029e-7) == (
        "140.5 Hz\nSignal = 2.030e-07 m³\nVolume = 2.029e-07 m³")
