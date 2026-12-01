"""Tests for the Beam > Actuation tab."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtWidgets import QGroupBox

from activeControlBeamPlate.models.beamActuation import BeamActuation, Excitation
from activeControlBeamPlate.services import beamActuationService
from activeControlBeamPlate.ui.beam.beamActuationView import BeamActuationView
from activeControlBeamPlate.ui.beam.beamView import BeamView


def newView(qtbot) -> BeamActuationView:
    view = BeamActuationView()
    qtbot.addWidget(view)
    return view


def testItHasTheExcitationTheVoltageAndTheBand(qtbot) -> None:
    view = newView(qtbot)

    groups = [box.title() for box in view.findChildren(QGroupBox)]
    assert groups == ["Excitation", "Applied Voltage", "Frequency Band", "Mean Square Velocity"]
    assert [button.text() for button in view.excitationButtons.values()] == [
        "Asymmetric", "Symmetric, Pure Bending", "Symmetric, Pure Extension"
    ]
    assert list(view.inputs) == [
        "voltageAmplitude", "voltagePhase", "frequencyStart", "frequencyEnd", "frequencyStep",
        "axialTerms", "transverseTerms",
    ]
    assert view.inputs["voltageAmplitude"].suffix() == " V"
    assert view.inputs["frequencyEnd"].suffix() == " Hz"


def testItOpensOnTheDefaultsTheFirstTime(qtbot) -> None:
    view = newView(qtbot)
    view.show()

    assert view.actuation() == BeamActuation()
    assert view.excitationButtons[Excitation.asymmetric].isChecked()
    assert view.countLabel.text() == "3,200 frequencies, from 1 Hz."
    assert not view.problemLabel.isVisible()


def testItOpensOnWhatWasLastChosen(qtbot) -> None:
    saved = BeamActuation(Excitation.pureBending, 60.0, 90.0, 0.0, 1600.0, 2.0)
    beamActuationService.saveActuation(saved)

    view = newView(qtbot)

    assert view.actuation() == saved
    assert view.excitationButtons[Excitation.pureBending].isChecked()


def testAChangeIsKeptAndAnnounced(qtbot) -> None:
    view = newView(qtbot)
    announced: list[BeamActuation] = []
    view.actuationChanged.connect(announced.append)

    view.inputs["voltageAmplitude"].setValue(60.0)
    view.excitationButtons[Excitation.pureExtension].click()

    expected = replace(BeamActuation(), voltageAmplitude=60.0,
                       excitation=Excitation.pureExtension)
    assert announced[-1] == expected
    assert beamActuationService.loadActuation() == expected


def testTheCountFollowsTheBand(qtbot) -> None:
    view = newView(qtbot)

    view.inputs["frequencyStep"].setValue(2.0)

    assert view.countLabel.text() == "1,600 frequencies, from 1 Hz."


def testASymmetricExcitationOnTable22sSensorIsExplained(qtbot) -> None:
    view = newView(qtbot)
    view.show()

    view.excitationButtons[Excitation.pureBending].click()

    assert view.problemLabel.isVisible()
    assert "where the sensor is" in view.problemLabel.text()


def testTheSensorCheckFollowsTheParametersTab(qtbot) -> None:
    """Shorten the sensor on Configuration > Parameters and the problem goes away."""
    beam = BeamView()
    qtbot.addWidget(beam)
    beam.show()
    actuation = beam.actuationView
    parameters = beam.configurationView.parametersView
    beam.tabs.setCurrentWidget(actuation)
    actuation.excitationButtons[Excitation.pureBending].click()
    assert actuation.problemLabel.isVisible()

    parameters.inputs["sensorLength"].setValue(150.0)
    parameters.inputs["sensorPosition"].setValue(-70.0)

    assert not actuation.problemLabel.isVisible()


def testRestoreBringsBackTheDefaults(qtbot) -> None:
    view = newView(qtbot)
    view.excitationButtons[Excitation.pureBending].click()
    view.inputs["frequencyEnd"].setValue(800.0)
    statuses: list[str] = []
    view.statusMessage.connect(statuses.append)

    view.restoreButton.click()

    assert view.actuation() == BeamActuation()
    assert beamActuationService.loadActuation() == BeamActuation()
    assert statuses == ["Beam actuation set to the default values."]


def testItIsTheActuationTabOfTheBeam(qtbot) -> None:
    beam = BeamView()
    qtbot.addWidget(beam)

    assert isinstance(beam.actuationView, BeamActuationView)
    assert beam.tabs.widget(1) is beam.actuationView


def waitForCurve(qtbot, view: BeamActuationView, text: str = "Worked out") -> None:
    qtbot.waitUntil(lambda: text in view.responseBox.statusLabel.text(), timeout=10_000)


def testTheGraphIsWorkedOutForTheBeamAsConfigured(qtbot) -> None:
    """Figure 2.8: the free-free beam of Table 2.2, P = 6 and Q = 18."""
    view = newView(qtbot)

    waitForCurve(qtbot, view)

    box = view.responseBox
    assert box.chart.pointCount() == 3200
    assert "P = 6, Q = 18" in box.statusLabel.text()
    assert "189.6, 525.2, 1033.0, 1711.1, 2558.9 Hz" in box.statusLabel.text()


def testTheWorkIsDoneOffTheInterfaceThread(qtbot) -> None:
    view = newView(qtbot)

    qtbot.waitUntil(lambda: view.responseBox.worker is not None, timeout=5000)

    assert view.responseBox.worker.isRunning() or view.responseBox.worker.isFinished()
    waitForCurve(qtbot, view)


def testAChangeIsWorkedOutAgain(qtbot) -> None:
    view = newView(qtbot)
    waitForCurve(qtbot, view)

    view.inputs["transverseTerms"].setValue(12)
    view.inputs["frequencyEnd"].setValue(1000.0)

    waitForCurve(qtbot, view, "Q = 12")
    assert view.responseBox.chart.pointCount() == 1000
    assert beamActuationService.loadActuation().transverseTerms == 12


def testAProblemStopsTheGraph(qtbot) -> None:
    """A curve of a beam that cannot exist would be believed."""
    view = newView(qtbot)
    waitForCurve(qtbot, view)

    view.inputs["frequencyStep"].setValue(0.0)

    assert view.responseBox.chart.pointCount() == 0
    assert "not worked out" in view.responseBox.statusLabel.text()


def testTheGraphFollowsTheParametersTab(qtbot) -> None:
    """Clamp both ends on Configuration > Parameters: the first resonance moves up."""
    beam = BeamView()
    qtbot.addWidget(beam)
    actuation = beam.actuationView
    waitForCurve(qtbot, actuation)
    supports = beam.configurationView.parametersView.supportsBox
    for end in ("left", "right"):
        action = next(a for a in supports.conditionButtons[end].menu().actions()
                      if a.text() == "Clamped")
        action.trigger()

    qtbot.waitUntil(lambda: "189.6" not in actuation.responseBox.statusLabel.text()
                    and "Worked out" in actuation.responseBox.statusLabel.text(),
                    timeout=10_000)


def testClosingAViewWhileItWorksDoesNotBreakAnything(qtbot) -> None:
    """The worker outlives the view that started it, and its result goes nowhere."""
    from activeControlBeamPlate.ui.beam import beamResponseBox

    view = BeamActuationView()
    view.responseBox.timer.setInterval(0)
    view.responseBox.request(view.responseBox.inputs, [])
    qtbot.waitUntil(lambda: view.responseBox.worker is not None, timeout=5000)
    worker = view.responseBox.worker

    view.deleteLater()
    qtbot.wait(10)

    worker.wait(10_000)
    qtbot.waitUntil(lambda: worker not in beamResponseBox.runningWorkers, timeout=5000)


def testTheCursorReadsInTheGraphsOwnUnits() -> None:
    from activeControlBeamPlate.ui.beam.beamResponseBox import responseReadout

    assert responseReadout(1711.0, 5.821e-6) == "1711 Hz\n⟨ẇ²⟩ = 5.821e-06 (m/s)²"
