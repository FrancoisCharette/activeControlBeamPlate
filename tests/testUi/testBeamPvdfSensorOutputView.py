"""Tests for Beam > Sensing > Volume Displacement Output > PVDF Sensor Output (Figure 3.9)."""

from __future__ import annotations

import numpy as np

from activeControlBeamPlate.models.pvdfOutput import OutputBeam, PvdfOutputChoice, SignalMethod
from activeControlBeamPlate.services import pvdfOutputService
from activeControlBeamPlate.ui.beam.beamPvdfOutputBox import outputReadout
from activeControlBeamPlate.ui.beam.beamPvdfSensorOutputView import BeamPvdfSensorOutputView
from activeControlBeamPlate.ui.beam.beamView import BeamView


def newBeam(qtbot) -> BeamView:
    beam = BeamView()
    qtbot.addWidget(beam)
    return beam


def outputView(beam: BeamView) -> BeamPvdfSensorOutputView:
    return beam.sensingView.volumeDisplacementView.sensorOutputView


def waitForCurves(qtbot, view: BeamPvdfSensorOutputView, text: str = "Worked out") -> None:
    qtbot.waitUntil(lambda: text in view.outputBox.statusLabel.text(), timeout=10_000)


def testItIsTheSecondTabOfVolumeDisplacementOutput(qtbot) -> None:
    beam = newBeam(qtbot)
    volume = beam.sensingView.volumeDisplacementView

    assert isinstance(volume.sensorOutputView, BeamPvdfSensorOutputView)
    assert volume.tabs.widget(1) is volume.sensorOutputView


def testItOpensOnFigure39(qtbot) -> None:
    beam = newBeam(qtbot)
    view = outputView(beam)

    waitForCurves(qtbot, view)

    chart = view.outputBox.chart
    assert view.beamBox.currentData() is OutputBeam.table32
    assert view.methodBox.currentData() is SignalMethod.modal
    assert [series.name() for series in chart.seriesList] == [
        "Shaped for the Beam With Actuators", "Shaped for the Beam Without Actuators"
    ]
    assert all(series.count() == 3200 for series in chart.seriesList)


def testTheOtherSignalIsDrawnWithoutWorkingOutAgain(qtbot) -> None:
    beam = newBeam(qtbot)
    view = outputView(beam)
    waitForCurves(qtbot, view)
    modal = view.outputBox.chart.yValues.copy()

    view.methodBox.setCurrentIndex(1)

    assert view.outputBox.worker is None
    assert not np.array_equal(view.outputBox.chart.yValues, modal)
    assert pvdfOutputService.loadChoice().method is SignalMethod.film


def testItFollowsTheBandOnActuation(qtbot) -> None:
    beam = newBeam(qtbot)
    view = outputView(beam)
    waitForCurves(qtbot, view)

    beam.actuationView.inputs["frequencyEnd"].setValue(1000.0)

    qtbot.waitUntil(lambda: view.outputBox.chart.pointCount() == 1000, timeout=10_000)


def testTheConfiguredFreeFreeBeamIsExplainedNotDrawn(qtbot) -> None:
    beam = newBeam(qtbot)
    view = outputView(beam)
    waitForCurves(qtbot, view)

    view.beamBox.setCurrentIndex(1)

    waitForCurves(qtbot, view, "rigid body")
    assert view.outputBox.chart.pointCount() == 0
    assert pvdfOutputService.loadChoice().beam is OutputBeam.configured


def testItOpensOnWhatWasLastChosen(qtbot) -> None:
    pvdfOutputService.saveChoice(PvdfOutputChoice(OutputBeam.table32, SignalMethod.film))

    beam = newBeam(qtbot)

    assert outputView(beam).methodBox.currentData() is SignalMethod.film


def testTheCursorReadsBothFilms() -> None:
    assert outputReadout(1600.0, 6.776e-6, 6.299e-6) == (
        "1600 Hz\nWith actuators = 6.776e-06 V\nWithout actuators = 6.299e-06 V"
    )
