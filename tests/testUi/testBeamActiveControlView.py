"""Tests for the Beam > Active Control tab (Figures 4.2 to 4.5)."""

from __future__ import annotations

import pytest

from activeControlBeamPlate.models.activeControl import ActiveControlChoice, ControlBeam
from activeControlBeamPlate.services import activeControlService
from activeControlBeamPlate.ui.beam.beamActiveControlBox import (
    controlReadout,
    efficiencyReadout,
    powerReadout,
)
from activeControlBeamPlate.ui.beam.beamActiveControlView import BeamActiveControlView
from activeControlBeamPlate.ui.beam.beamView import BeamView


def shownBeam(qtbot) -> BeamView:
    """Beam, on screen, with Active Control open."""
    beam = BeamView()
    qtbot.addWidget(beam)
    beam.show()
    beam.tabs.setCurrentWidget(beam.activeControlView)
    return beam


def waitForCurves(qtbot, view: BeamActiveControlView, text: str = "Worked out") -> None:
    qtbot.waitUntil(lambda: text in view.controlBox.statusLabel.text(), timeout=20_000)


def testItIsTheFourthTabOfTheBeam(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)

    assert isinstance(beam.activeControlView, BeamActiveControlView)
    assert beam.tabs.widget(3) is beam.activeControlView


def testNothingIsWorkedOutUntilTheTabIsShown(qtbot) -> None:
    """The radiated power takes seconds; a window opened on another tab should not wait on it."""
    beam = BeamView()
    qtbot.addWidget(beam)
    beam.show()
    qtbot.wait(400)

    view = beam.activeControlView
    assert view.controlBox.worker is None
    assert view.pending

    beam.tabs.setCurrentWidget(view)
    waitForCurves(qtbot, view)


def testItOpensOnFigures42And43(qtbot) -> None:
    beam = shownBeam(qtbot)
    view = beam.activeControlView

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
    assert "84.5, 337.9, 760.6" in box.statusLabel.text()


def testTheClampedFreeBeamCanBeChosenAndIsKept(qtbot) -> None:
    beam = shownBeam(qtbot)
    view = beam.activeControlView
    waitForCurves(qtbot, view)

    view.beamBox.setCurrentIndex(view.beamBox.findData(ControlBeam.table34))

    waitForCurves(qtbot, view, "28.1")
    assert "Figure 4.8" in view.controlBox.powerChart.chart().title()
    assert "Figure 4.9" in view.controlBox.bandEfficiencyChart.chart().title()
    assert "Figure 4.10" in view.controlBox.velocityChart.chart().title()
    assert activeControlService.loadChoice().beam is ControlBeam.table34


def testItOpensOnWhatWasLastChosen(qtbot) -> None:
    activeControlService.saveChoice(ActiveControlChoice(ControlBeam.table34))

    beam = BeamView()
    qtbot.addWidget(beam)

    assert beam.activeControlView.beamBox.currentData() is ControlBeam.table34
    assert "Figure 4.7" in beam.activeControlView.controlBox.efficiencyChart.chart().title()


def testItFollowsTheBandOnActuation(qtbot) -> None:
    beam = shownBeam(qtbot)
    view = beam.activeControlView
    waitForCurves(qtbot, view)

    beam.actuationView.inputs["frequencyEnd"].setValue(1600.0)

    qtbot.waitUntil(lambda: view.controlBox.powerChart.pointCount() == 1600, timeout=20_000)


def testTheGraphsGoTwoByTwoWhenThereIsRoomAndOneAboveAnotherWhenNot(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)
    box = beam.activeControlView.controlBox
    grid = box.grid

    def places() -> list[tuple[int, int]]:
        return [grid.getItemPosition(grid.indexOf(chart))[:2] for chart in box.charts]

    box.arrangeCharts(2)
    assert places() == [(0, 0), (0, 1), (1, 0), (1, 1)]  # Figures 4.2 4.3 / 4.4 4.5
    box.arrangeCharts(1)
    assert places() == [(0, 0), (1, 0), (2, 0), (3, 0)]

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
