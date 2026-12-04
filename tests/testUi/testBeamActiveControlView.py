"""Tests for the Beam > Active Control tab (Figures 4.2 and 4.3)."""

from __future__ import annotations

import pytest

from activeControlBeamPlate.models.activeControl import ActiveControlChoice, ControlBeam
from activeControlBeamPlate.services import activeControlService
from activeControlBeamPlate.ui.beam.beamActiveControlBox import efficiencyReadout, powerReadout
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
    assert "84.5, 337.9, 760.6" in box.statusLabel.text()


def testTheClampedFreeBeamCanBeChosenAndIsKept(qtbot) -> None:
    beam = shownBeam(qtbot)
    view = beam.activeControlView
    waitForCurves(qtbot, view)

    view.beamBox.setCurrentIndex(view.beamBox.findData(ControlBeam.table34))

    waitForCurves(qtbot, view, "28.1")
    assert "Figure 4.8" in view.controlBox.powerChart.chart().title()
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


def testTheCursorsReadTheirGraphs() -> None:
    assert efficiencyReadout(1.4, 1.05e-2, 4.29e-4) == (
        "k₀Lₓ = 1.4\nMode 1 = 1.050e-02\nMode 2 = 4.290e-04"
    )
    assert powerReadout(1000.0, 8.3e-11, 8.3e-12) == (
        "1000 Hz\nBefore = 8.300e-11 W\nAfter = 8.300e-12 W\nReduction = 10.0 dB"
    )
