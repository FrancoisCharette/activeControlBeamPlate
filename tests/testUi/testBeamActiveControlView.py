"""Tests for the Beam > Active Control tab: Acoustic Radiation, then Side View."""

from __future__ import annotations

from activeControlBeamPlate.ui.beam.beamAcousticRadiationView import BeamAcousticRadiationView
from activeControlBeamPlate.ui.beam.beamActiveControlView import BeamActiveControlView
from activeControlBeamPlate.ui.beam.beamSideView import BeamSideView
from activeControlBeamPlate.ui.beam.beamView import BeamView
from activeControlBeamPlate.ui.widgets.fullWidthTabWidget import FullWidthTabWidget


def testItIsTheFourthTabOfTheBeam(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)

    assert isinstance(beam.activeControlView, BeamActiveControlView)
    assert beam.tabs.widget(3) is beam.activeControlView


def testItHasAcousticRadiationThenSideView(qtbot) -> None:
    view = BeamActiveControlView()
    qtbot.addWidget(view)

    assert view.pageTitles() == ["Acoustic Radiation", "Side View"]
    assert view.tabs.widget(0) is view.acousticRadiationView
    assert view.tabs.widget(1) is view.sideView
    assert isinstance(view.acousticRadiationView, BeamAcousticRadiationView)
    assert view.tabs.currentWidget() is view.acousticRadiationView
    assert isinstance(view.tabs, FullWidthTabWidget)


def testSideViewIsTheBeamAtOneFrequency(qtbot) -> None:
    view = BeamActiveControlView()
    qtbot.addWidget(view)

    assert isinstance(view.sideView, BeamSideView)


def testTheActuationReachesAcousticRadiation(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)

    beam.actuationView.inputs["frequencyEnd"].setValue(1600.0)

    radiation = beam.activeControlView.acousticRadiationView
    qtbot.waitUntil(lambda: radiation.inputs is not None
                    and radiation.inputs.actuation.frequencyEnd == 1600.0)


def testTheActuationReachesSideView(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)

    beam.actuationView.inputs["frequencyEnd"].setValue(1600.0)

    side = beam.activeControlView.sideView
    qtbot.waitUntil(lambda: side.inputs is not None
                    and side.inputs.actuation.frequencyEnd == 1600.0)
