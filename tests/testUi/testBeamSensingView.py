"""Tests for the Beam > Sensing tab: Voltage Output, with the integrals of the surface
strains (Figure 2.12), and Volume Displacement Output."""

from __future__ import annotations

from PySide6.QtWidgets import QGroupBox

from activeControlBeamPlate.models.beamActuation import Excitation
from activeControlBeamPlate.ui.beam.beamPvdfSensorOutputView import BeamPvdfSensorOutputView
from activeControlBeamPlate.ui.beam.beamSensingBox import sensingReadout
from activeControlBeamPlate.ui.beam.beamSensingView import BeamSensingView
from activeControlBeamPlate.ui.beam.beamShapedPvdfSensorView import BeamShapedPvdfSensorView
from activeControlBeamPlate.ui.beam.beamView import BeamView
from activeControlBeamPlate.ui.beam.beamVoltageOutputView import BeamVoltageOutputView
from activeControlBeamPlate.ui.beam.beamVolumeDisplacementView import (
    BeamVolumeDisplacementView,
)
from activeControlBeamPlate.ui.widgets.fullWidthTabWidget import FullWidthTabWidget


def newBeam(qtbot) -> BeamView:
    beam = BeamView()
    qtbot.addWidget(beam)
    return beam


def waitForCurves(qtbot, sensing: BeamVoltageOutputView, text: str = "Worked out") -> None:
    qtbot.waitUntil(lambda: text in sensing.sensingBox.statusLabel.text(), timeout=10_000)


def testItIsTheSensingTabOfTheBeam(qtbot) -> None:
    beam = newBeam(qtbot)

    assert isinstance(beam.sensingView, BeamSensingView)
    assert beam.tabs.widget(2) is beam.sensingView


def testItHasVoltageOutputThenVolumeDisplacementOutput(qtbot) -> None:
    beam = newBeam(qtbot)
    sensing = beam.sensingView

    assert sensing.pageTitles() == ["Voltage Output", "Volume Displacement Output"]
    assert isinstance(sensing.voltageOutputView, BeamVoltageOutputView)
    assert isinstance(sensing.volumeDisplacementView, BeamVolumeDisplacementView)
    assert sensing.tabs.currentWidget() is sensing.voltageOutputView


def testItsTabControlIsHighlighted(qtbot) -> None:
    beam = newBeam(qtbot)

    assert isinstance(beam.sensingView.tabs, FullWidthTabWidget)


def testVoltageOutputHoldsTheStrainGraph(qtbot) -> None:
    beam = newBeam(qtbot)
    sensing = beam.sensingView

    assert [box.title() for box in sensing.voltageOutputView.findChildren(QGroupBox)] == [
        "Integrals of the Surface Strains"
    ]


def testVolumeDisplacementOutputHasTheShapedSensorThenItsOutput(qtbot) -> None:
    beam = newBeam(qtbot)
    volume = beam.sensingView.volumeDisplacementView

    assert volume.pageTitles() == ["Shaped PVDF Sensor", "PVDF Sensor Output"]
    assert isinstance(volume.shapedSensorView, BeamShapedPvdfSensorView)
    assert isinstance(volume.sensorOutputView, BeamPvdfSensorOutputView)
    assert isinstance(volume.tabs, FullWidthTabWidget)


def testThePvdfTabsSayTheyAreStillEmpty(qtbot) -> None:
    beam = newBeam(qtbot)
    beam.show()
    beam.tabs.setCurrentWidget(beam.sensingView)
    sensing = beam.sensingView
    sensing.tabs.setCurrentWidget(sensing.volumeDisplacementView)
    volume = sensing.volumeDisplacementView

    for page, words in ((volume.shapedSensorView, "shaped pvdf sensor"),
                        (volume.sensorOutputView, "pvdf sensor output")):
        volume.tabs.setCurrentWidget(page)
        assert page.emptyLabel.isVisible()
        assert words in page.emptyLabel.text().lower()


def testTheOpenSubTabIsPartOfTheWindowsState(qtbot) -> None:
    """Saved with the other levels, so the window reopens on it."""
    beam = newBeam(qtbot)
    volume = beam.sensingView.volumeDisplacementView
    beam.sensingView.tabs.setCurrentWidget(volume)
    volume.tabs.setCurrentWidget(volume.sensorOutputView)
    saved = beam.openTabs()

    reopened = newBeam(qtbot)
    reopened.restoreOpenTabs(saved)

    sensing = reopened.sensingView
    assert sensing.tabs.currentWidget() is sensing.volumeDisplacementView
    reopenedVolume = sensing.volumeDisplacementView
    assert reopenedVolume.tabs.currentWidget() is reopenedVolume.sensorOutputView


def testItDrawsTheTotalAndItsTwoComponents(qtbot) -> None:
    """Figure 2.12: the free-free beam of Table 2.2, over 1 to 3200 Hz."""
    beam = newBeam(qtbot)
    sensing = beam.sensingView.voltageOutputView

    waitForCurves(qtbot, sensing)

    chart = sensing.sensingBox.chart
    assert [series.name() for series in chart.seriesList] == [
        "Total", "Axial Component", "Transverse Component"
    ]
    assert all(series.count() == 3200 for series in chart.seriesList)
    assert "P = 6, Q = 18" in sensing.sensingBox.statusLabel.text()


def testItFollowsTheActuationTab(qtbot) -> None:
    beam = newBeam(qtbot)
    sensing = beam.sensingView.voltageOutputView
    waitForCurves(qtbot, sensing)

    beam.actuationView.inputs["frequencyEnd"].setValue(1000.0)
    beam.actuationView.inputs["transverseTerms"].setValue(12)

    waitForCurves(qtbot, sensing, "Q = 12")
    assert sensing.sensingBox.chart.pointCount() == 1000


def testItFollowsTheParametersTab(qtbot) -> None:
    """Move the actuator to x_a = 3 cm, as Figure 2.13 does: the curves are worked out again."""
    beam = newBeam(qtbot)
    sensing = beam.sensingView.voltageOutputView
    waitForCurves(qtbot, sensing)
    before = sensing.sensingBox.chart.yValues.copy()

    beam.configurationView.parametersView.inputs["actuatorPosition"].setValue(30.0)

    qtbot.waitUntil(lambda: sensing.sensingBox.chart.yValues.shape == before.shape
                    and (sensing.sensingBox.chart.yValues != before).any(), timeout=10_000)


def testAProblemOnActuationStopsTheCurves(qtbot) -> None:
    beam = newBeam(qtbot)
    sensing = beam.sensingView.voltageOutputView
    waitForCurves(qtbot, sensing)

    beam.actuationView.excitationButtons[Excitation.pureBending].click()  # meets the sensor

    assert sensing.sensingBox.chart.pointCount() == 0
    assert "not worked out" in sensing.sensingBox.statusLabel.text()
    assert "Actuation" in sensing.sensingBox.statusLabel.text()


def testTheCursorReadsAllThreeInVolts() -> None:
    assert sensingReadout(1141.0, 9.26e-6, 1.827e-4, 1.839e-4) == (
        "1141 Hz\nTotal = 9.260e-06 V\nAxial = 1.827e-04 V\nTransverse = 1.839e-04 V"
    )
