"""Tests for Beam > Sensing > Volume Displacement Output > PVDF Sensor Output (Figure 3.9)."""

from __future__ import annotations

import numpy as np
import pytest

from activeControlBeamPlate.models.pvdfOutput import OutputBeam, PvdfOutputChoice, SignalMethod
from activeControlBeamPlate.services import pvdfOutputService
from activeControlBeamPlate.ui.beam.beamPvdfOutputBox import outputReadout, volumeReadout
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


def testBelowIsFigure312sGraphTheVolumeDisplacementAndWhatTheFilmsRead(qtbot) -> None:
    beam = newBeam(qtbot)
    view = outputView(beam)
    waitForCurves(qtbot, view)

    chart = view.outputBox.volumeChart
    assert [series.name() for series in chart.seriesList] == [
        "Volume Displacement, Eq. 3.9", "Read by the Film Shaped With Actuators",
        "Read by the Film Shaped Without Actuators",
    ]
    # By eq. 3.14 the film shaped for the actuators reads the volume displacement exactly.
    assert chart.yValues[1] == pytest.approx(chart.yValues[0], rel=1e-6)


def testTable34sClampedFreeBeamCanBeChosen(qtbot) -> None:
    beam = newBeam(qtbot)
    view = outputView(beam)
    waitForCurves(qtbot, view)

    view.beamBox.setCurrentIndex(view.beamBox.findData(OutputBeam.table34))

    qtbot.waitUntil(lambda: view.outputBox.output is not None
                    and view.outputBox.volumeChart.pointCount() == 3200, timeout=10_000)
    assert pvdfOutputService.loadChoice().beam is OutputBeam.table34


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

    view.beamBox.setCurrentIndex(view.beamBox.findData(OutputBeam.configured))

    waitForCurves(qtbot, view, "rigid body")
    assert view.outputBox.chart.pointCount() == 0
    assert view.outputBox.volumeChart.pointCount() == 0
    assert pvdfOutputService.loadChoice().beam is OutputBeam.configured


def testItOpensOnWhatWasLastChosen(qtbot) -> None:
    pvdfOutputService.saveChoice(PvdfOutputChoice(OutputBeam.table32, SignalMethod.film))

    beam = newBeam(qtbot)

    assert outputView(beam).methodBox.currentData() is SignalMethod.film


def testTheLowerCursorReadsCubicMetres() -> None:
    assert volumeReadout(330.0, 8.5e-11, 8.5e-11, 8.4e-11) == (
        "330 Hz\nVolume displacement = 8.500e-11 m³\nRead with actuators = 8.500e-11 m³\n"
        "Read without actuators = 8.400e-11 m³"
    )


def testTheCursorReadsBothFilms() -> None:
    assert outputReadout(1600.0, 6.776e-6, 6.299e-6) == (
        "1600 Hz\nWith actuators = 6.776e-06 V\nWithout actuators = 6.299e-06 V"
    )
