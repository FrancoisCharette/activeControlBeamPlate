"""Tests for the Plate > Active Control > Acoustic Radiation tab (Figures 7.1 and 7.2)."""

from __future__ import annotations

import pytest

from activeControlBeamPlate.models.plateActiveControl import ControlPlate, PlateControlChoice
from activeControlBeamPlate.services import plateActiveControlService
from activeControlBeamPlate.ui.plate.plateAcousticRadiationView import (
    PlateAcousticRadiationView,
)
from activeControlBeamPlate.ui.plate.plateControlBox import blockedText
from activeControlBeamPlate.ui.plate.plateView import PlateView


def shownPlate(qtbot) -> PlateView:
    """Plate, on screen, with Active Control open - on Acoustic Radiation, its first tab."""
    plate = PlateView()
    qtbot.addWidget(plate)
    plate.show()
    plate.tabs.setCurrentWidget(plate.activeControlView)
    return plate


def waitForCurves(qtbot, view: PlateAcousticRadiationView, text: str = "Worked out") -> None:
    qtbot.waitUntil(lambda: text in view.controlBox.statusLabel.text(), timeout=30_000)


def testNothingIsWorkedOutUntilTheTabIsShown(qtbot) -> None:
    """The radiated power takes seconds; a window opened on another tab should not wait on it."""
    plate = PlateView()
    qtbot.addWidget(plate)
    plate.show()
    qtbot.wait(400)

    view = plate.activeControlView.acousticRadiationView
    assert view.controlBox.worker is None
    assert view.pending

    plate.tabs.setCurrentWidget(plate.activeControlView)
    waitForCurves(qtbot, view)


def testItOpensOnFigures71And72(qtbot) -> None:
    plate = shownPlate(qtbot)
    view = plate.activeControlView.acousticRadiationView

    waitForCurves(qtbot, view)

    box = view.controlBox
    assert view.plateBox.currentData() is ControlPlate.table53
    assert [series.name() for series in box.efficiencyChart.seriesList] == [
        "Mode (1,1)", "Mode (2,1)", "Mode (1,2)", "Mode (3,1)", "Mode (2,2)"
    ]
    assert box.efficiencyChart.chart().title() == "Modal Radiation Efficiencies (Figure 7.1)"
    assert box.powerChart.chart().title() == (
        "Radiated Power Before and After Control (Figure 7.2)")
    assert box.powerChart.shownNames() == ["Before Control", "After Control"]
    assert box.powerChart.pointCount() == 981
    assert box.efficiencyChart.xAxis.min() == pytest.approx(0.1)
    assert "P = 12, Q = 12" in box.statusLabel.text()
    assert "(3,1) 418.4" in box.statusLabel.text()


def testTheEfficiencyReadoutNamesTheModes(qtbot) -> None:
    plate = shownPlate(qtbot)
    view = plate.activeControlView.acousticRadiationView
    waitForCurves(qtbot, view)

    text = view.controlBox.efficiencyReadout(0.5, 1e-3, 2e-5, 3e-5, 4e-4, 5e-9)

    assert text.splitlines() == ["k₀Lₓ = 0.5", "Mode (1,1) = 1.000e-03", "Mode (2,1) = 2.000e-05",
                                 "Mode (1,2) = 3.000e-05", "Mode (3,1) = 4.000e-04",
                                 "Mode (2,2) = 5.000e-09"]


def testTheConfiguredPlateFollowsActuation(qtbot) -> None:
    plate = shownPlate(qtbot)
    view = plate.activeControlView.acousticRadiationView
    waitForCurves(qtbot, view)
    plate.actuationView.inputs["frequencyEnd"].setValue(200.0)
    plate.actuationView.inputs["xTerms"].setValue(8)
    plate.actuationView.inputs["yTerms"].setValue(8)

    view.plateBox.setCurrentIndex(view.plateBox.findData(ControlPlate.configured))

    waitForCurves(qtbot, view, "P = 8, Q = 8")
    assert view.controlBox.powerChart.xAxis.max() == pytest.approx(200.0)
    assert plateActiveControlService.loadChoice().plate is ControlPlate.configured


def testAProblemOnActuationBlocksOnlyTheConfiguredPlate(qtbot) -> None:
    plateActiveControlService.saveChoice(PlateControlChoice(ControlPlate.configured))
    plate = shownPlate(qtbot)
    view = plate.activeControlView.acousticRadiationView

    plate.actuationView.inputs["frequencyStep"].setValue(0.0)

    qtbot.waitUntil(lambda: view.controlBox.statusLabel.text() == blockedText, timeout=5_000)
    view.plateBox.setCurrentIndex(view.plateBox.findData(ControlPlate.table53))
    waitForCurves(qtbot, view)


def testTheGraphsStandOneAboveTheOtherEvenWhenWide(qtbot) -> None:
    plate = shownPlate(qtbot)
    plate.resize(1800, 1200)
    box = plate.activeControlView.acousticRadiationView.controlBox
    qtbot.wait(50)

    efficiency, power = box.efficiencyChart.geometry(), box.powerChart.geometry()
    assert power.top() >= efficiency.bottom()
    assert power.left() == efficiency.left()
    assert power.width() == efficiency.width()
