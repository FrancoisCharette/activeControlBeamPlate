"""Tests for Beam > Sensing > Volume Displacement Output > Shaped PVDF Sensor (Figs. 3.3-3.6)."""

from __future__ import annotations

import numpy as np
import pytest

from activeControlBeamPlate.models.shapedSensor import SensorBeam, ShapedSensorChoice
from activeControlBeamPlate.services import shapedSensorService
from activeControlBeamPlate.ui.beam.beamShapedPvdfSensorView import BeamShapedPvdfSensorView
from activeControlBeamPlate.ui.beam.beamView import BeamView


def newBeam(qtbot) -> BeamView:
    beam = BeamView()
    qtbot.addWidget(beam)
    return beam


def shapedView(beam: BeamView) -> BeamShapedPvdfSensorView:
    return beam.sensingView.volumeDisplacementView.shapedSensorView


def testItIsTheFirstTabOfVolumeDisplacementOutput(qtbot) -> None:
    beam = newBeam(qtbot)
    volume = beam.sensingView.volumeDisplacementView

    assert isinstance(volume.shapedSensorView, BeamShapedPvdfSensorView)
    assert volume.tabs.widget(0) is volume.shapedSensorView


def testItOpensOnFigure33(qtbot) -> None:
    """The homogeneous, simply supported beam, mode 1: strain, filter, filtered strain."""
    beam = newBeam(qtbot)
    view = shapedView(beam)

    assert view.beamBox.currentData() is SensorBeam.homogeneous
    assert view.modeBox.currentData() == 1
    assert view.strainChart.yValues.min() == pytest.approx(-6.4, rel=0.03)
    assert view.shapeChart.yValues.max() == pytest.approx(12.65 / 2000)
    assert view.filteredChart.yValues.min() == pytest.approx(-0.040, rel=0.05)


def testThePopupOffersTheOddModesWithTheirFrequencies(qtbot) -> None:
    beam = newBeam(qtbot)
    view = shapedView(beam)

    texts = [view.modeBox.itemText(index) for index in range(view.modeBox.count())]

    assert [view.modeBox.itemData(index) for index in range(view.modeBox.count())] == [
        1, 3, 5, 7, 9
    ]
    assert texts[0].startswith("Mode 1 (") and texts[0].endswith(" Hz)")


def testChoosingAModeDrawsItAndIsKept(qtbot) -> None:
    """Figure 3.6: the seventh mode's strain swings to about ±315."""
    beam = newBeam(qtbot)
    view = shapedView(beam)
    shape = view.shapeChart.yValues.copy()

    view.modeBox.setCurrentIndex(3)

    assert np.abs(view.strainChart.yValues).max() == pytest.approx(315, rel=0.03)
    assert view.filteredChart.yValues.max() == pytest.approx(2.0, rel=0.05)
    assert np.array_equal(view.shapeChart.yValues, shape)  # the filter is every mode's
    assert "<sub>7</sub>" in view.strainChart.yAxis.titleText()
    assert shapedSensorService.loadChoice().mode == 7


def testTheConfiguredFreeFreeBeamIsExplainedNotDrawn(qtbot) -> None:
    """Table 2.2's beam is free at both ends: no strain sensor measures its volume displacement."""
    beam = newBeam(qtbot)
    view = shapedView(beam)

    view.beamBox.setCurrentIndex(list(SensorBeam).index(SensorBeam.configured))

    assert view.strainChart.pointCount() == 0
    assert view.modeBox.count() == 0
    assert "rigid body" in view.statusLabel.text()
    assert shapedSensorService.loadChoice().beam is SensorBeam.configured


def testItFollowsTheParametersTab(qtbot) -> None:
    beam = newBeam(qtbot)
    view = shapedView(beam)

    beam.configurationView.parametersView.inputs["width"].setValue(20.0)

    assert view.shapeChart.yValues.max() == pytest.approx(0.010)


def testItOpensOnWhatWasLastChosen(qtbot) -> None:
    shapedSensorService.saveChoice(ShapedSensorChoice(SensorBeam.homogeneous, 5))

    beam = newBeam(qtbot)
    view = shapedView(beam)

    assert view.modeBox.currentData() == 5
