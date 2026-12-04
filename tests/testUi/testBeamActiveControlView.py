"""Tests for the Beam > Active Control tab: Acoustic Radiation, then Side View."""

from __future__ import annotations

from activeControlBeamPlate.ui.beam.beamAcousticRadiationView import BeamAcousticRadiationView
from activeControlBeamPlate.ui.beam.beamActiveControlView import BeamActiveControlView
from activeControlBeamPlate.ui.beam.beamView import BeamView
from activeControlBeamPlate.ui.widgets.fullWidthTabWidget import FullWidthTabWidget
from activeControlBeamPlate.ui.widgets.tabbedView import TabbedView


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


def testSideViewSaysItIsEmpty(qtbot) -> None:
    view = BeamActiveControlView()
    qtbot.addWidget(view)
    view.show()

    view.tabs.setCurrentWidget(view.sideView)

    assert isinstance(view.sideView, TabbedView)
    assert view.sideView.pageTitles() == []
    assert view.sideView.emptyLabel.isVisible()
    assert "side view" in view.sideView.emptyLabel.text().lower()


def testTheActuationReachesAcousticRadiation(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)

    beam.actuationView.inputs["frequencyEnd"].setValue(1600.0)

    radiation = beam.activeControlView.acousticRadiationView
    qtbot.waitUntil(lambda: radiation.inputs is not None
                    and radiation.inputs.actuation.frequencyEnd == 1600.0)
