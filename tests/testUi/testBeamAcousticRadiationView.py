"""Tests for the Beam > Active Control > Acoustic Radiation tab (Figures 4.2 to 4.6)."""

from __future__ import annotations

import numpy as np
import pytest

from activeControlBeamPlate.models.activeControl import ActiveControlChoice, ControlBeam
from activeControlBeamPlate.services import activeControlService
from activeControlBeamPlate.ui.beam.beamAcousticRadiationView import BeamAcousticRadiationView
from activeControlBeamPlate.ui.beam.beamActiveControlBox import (
    controlReadout,
    efficiencyReadout,
    powerReadout,
    volumeReadout,
)
from activeControlBeamPlate.ui.beam.beamView import BeamView


def shownBeam(qtbot) -> BeamView:
    """Beam, on screen, with Active Control open - on Acoustic Radiation, its first tab."""
    beam = BeamView()
    qtbot.addWidget(beam)
    beam.show()
    beam.tabs.setCurrentWidget(beam.activeControlView)
    return beam


def waitForCurves(qtbot, view: BeamAcousticRadiationView, text: str = "Worked out") -> None:
    qtbot.waitUntil(lambda: text in view.controlBox.statusLabel.text(), timeout=20_000)


def testNothingIsWorkedOutUntilTheTabIsShown(qtbot) -> None:
    """The radiated power takes seconds; a window opened on another tab should not wait on it."""
    beam = BeamView()
    qtbot.addWidget(beam)
    beam.show()
    qtbot.wait(400)

    view = beam.activeControlView.acousticRadiationView
    assert view.controlBox.worker is None
    assert view.pending

    beam.tabs.setCurrentWidget(beam.activeControlView)
    waitForCurves(qtbot, view)


def testNothingIsWorkedOutWhileSideViewIsOpen(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)
    beam.show()
    activeControl = beam.activeControlView
    activeControl.tabs.setCurrentWidget(activeControl.sideView)

    beam.tabs.setCurrentWidget(activeControl)
    qtbot.wait(400)

    view = activeControl.acousticRadiationView
    assert view.controlBox.worker is None
    assert view.pending
    activeControl.tabs.setCurrentWidget(view)
    waitForCurves(qtbot, view)


def testItOpensOnFigures42And43(qtbot) -> None:
    beam = shownBeam(qtbot)
    view = beam.activeControlView.acousticRadiationView

    waitForCurves(qtbot, view)

    box = view.controlBox
    assert view.beamBox.currentData() is ControlBeam.table32
    assert [series.name() for series in box.efficiencyChart.seriesList] == [
        "Mode 1", "Mode 2", "Mode 3", "Mode 4", "Mode 5"
    ]
    assert [series.name() for series in box.powerChart.seriesList] == [
        "Before Control", "After Control"
    ]
    assert box.powerChart.pointCount() == 3200
    assert box.efficiencyChart.xAxis.min() == pytest.approx(0.1)
    assert box.efficiencyChart.xAxis.max() == pytest.approx(17.29, rel=1e-3)  # k₀Lₓ at 3200 Hz
    assert box.powerChart.yAxis.max() / box.powerChart.yAxis.min() == pytest.approx(1e12)
    for chart in (box.bandEfficiencyChart, box.velocityChart):
        assert [series.name() for series in chart.seriesList] == [
            "Before Control", "After Control"
        ]
        assert chart.pointCount() == 3200
    assert box.bandEfficiencyChart.xAxis.max() == pytest.approx(3200.0)
    assert "Figure 4.4" in box.bandEfficiencyChart.chart().title()
    assert "Figure 4.5" in box.velocityChart.chart().title()
    assert [series.name() for series in box.volumeChart.seriesList] == [
        "From Primary (1 V)", "From Secondary (1 V)", "After Control"
    ]
    assert "Figure 4.6" in box.volumeChart.chart().title()
    # What control leaves is zero: drawn along the bottom, read as zero.
    after = box.volumeChart.seriesList[2]
    assert {after.at(i).y() for i in range(after.count())} == {box.volumeChart.yAxis.min()}
    assert np.all(box.volumeChart.readValues[2] == 0.0)
    assert "84.5, 337.9, 760.6" in box.statusLabel.text()


def testTheClampedFreeBeamCanBeChosenAndIsKept(qtbot) -> None:
    beam = shownBeam(qtbot)
    view = beam.activeControlView.acousticRadiationView
    waitForCurves(qtbot, view)

    view.beamBox.setCurrentIndex(view.beamBox.findData(ControlBeam.table34))

    waitForCurves(qtbot, view, "28.1")
    assert "Figure 4.8" in view.controlBox.powerChart.chart().title()
    assert "Figure 4.9" in view.controlBox.bandEfficiencyChart.chart().title()
    assert "Figure 4.10" in view.controlBox.velocityChart.chart().title()
    assert "Figure 4.11" in view.controlBox.volumeChart.chart().title()
    assert activeControlService.loadChoice().beam is ControlBeam.table34


def testItOpensOnWhatWasLastChosen(qtbot) -> None:
    activeControlService.saveChoice(ActiveControlChoice(ControlBeam.table34))

    beam = BeamView()
    qtbot.addWidget(beam)

    view = beam.activeControlView.acousticRadiationView
    assert view.beamBox.currentData() is ControlBeam.table34
    assert "Figure 4.7" in view.controlBox.efficiencyChart.chart().title()


def testItFollowsTheBandOnActuation(qtbot) -> None:
    beam = shownBeam(qtbot)
    view = beam.activeControlView.acousticRadiationView
    waitForCurves(qtbot, view)

    beam.actuationView.inputs["frequencyEnd"].setValue(1600.0)

    qtbot.waitUntil(lambda: view.controlBox.powerChart.pointCount() == 1600, timeout=20_000)


def testTheGraphsGoTwoByTwoWhenThereIsRoomAndOneAboveAnotherWhenNot(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)
    box = beam.activeControlView.acousticRadiationView.controlBox
    grid = box.grid

    def places() -> list[tuple[int, int, int]]:
        """Row, column and columns spanned of each graph."""
        return [tuple(grid.getItemPosition(grid.indexOf(chart))[i] for i in (0, 1, 3))
                for chart in box.charts]

    box.arrangeCharts(2)
    # Figures 4.2 4.3 / 4.4 4.5 / 4.6 across both columns.
    assert places() == [(0, 0, 1), (0, 1, 1), (1, 0, 1), (1, 1, 1), (2, 0, 2)]
    box.arrangeCharts(1)
    assert places() == [(0, 0, 1), (1, 0, 1), (2, 0, 1), (3, 0, 1), (4, 0, 1)]

    beam.resize(1600, 1000)
    beam.show()
    beam.tabs.setCurrentWidget(beam.activeControlView)
    qtbot.waitUntil(lambda: box.columns == 2)


def testTheCursorsReadTheirGraphs() -> None:
    assert efficiencyReadout(1.4, 1.05e-2, 4.29e-4) == (
        "k₀Lₓ = 1.4\nMode 1 = 1.050e-02\nMode 2 = 4.290e-04"
    )
    assert powerReadout(1000.0, 8.3e-11, 8.3e-12) == (
        "1000 Hz\nBefore = 8.300e-11 W\nAfter = 8.300e-12 W\nReduction = 10.0 dB"
    )
    assert controlReadout("m²/s²", 500.0, 3.5e-9, 1.3e-9) == (
        "500 Hz\nBefore = 3.500e-09 m²/s²\nAfter = 1.300e-09 m²/s²"
    )
    assert controlReadout("", 100.0, 1.5e-3, 8e-6) == (
        "100 Hz\nBefore = 1.500e-03\nAfter = 8.000e-06"
    )
    assert volumeReadout(300.0, 1.74e-11, 4.09e-11, 0.0) == (
        "300 Hz\nPrimary = 1.740e-11 m³\nSecondary = 4.090e-11 m³\nAfter = 0 m³"
    )
