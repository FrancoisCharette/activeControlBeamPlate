"""Tests for how the plate is driven (Plate > Actuation): the checks and what is kept."""

from __future__ import annotations

from activeControlBeamPlate.models.plateActuation import DrivenActuator, PlateActuation
from activeControlBeamPlate.services import plateActuationService, settingsService


def testTheDefaultsAreFigures52And53s() -> None:
    actuation = PlateActuation()

    assert actuation.actuator is DrivenActuator.primary
    assert actuation.voltageAmplitude == 1.0
    assert (actuation.frequencyStart, actuation.frequencyEnd, actuation.frequencyStep) == (
        1.0, 800.0, 1.0)
    assert (actuation.xTerms, actuation.yTerms) == (12, 12)
    assert plateActuationService.problemsWith(actuation) == []


def testEachProblemIsSaid() -> None:
    actuation = PlateActuation(voltageAmplitude=0.0, frequencyStep=0.0, frequencyEnd=0.5,
                               xTerms=1, yTerms=30)

    assert plateActuationService.problemsWith(actuation) == [
        "The voltage amplitude must be greater than zero.",
        "The frequency step must be greater than zero.",
        "The end of the frequency band must be above its start.",
        "The number of terms along x must be from 2 to 24.",
        "The number of terms along y must be from 2 to 24.",
    ]


def testTooManyFrequenciesIsAProblem() -> None:
    actuation = PlateActuation(frequencyEnd=800.0, frequencyStep=0.001)

    assert "use a larger step" in plateActuationService.problemsWith(actuation)[0]


def testItIsKept() -> None:
    actuation = PlateActuation(actuator=DrivenActuator.secondary, voltageAmplitude=2.5,
                               frequencyStart=10.0, frequencyEnd=400.0, frequencyStep=0.5,
                               xTerms=10, yTerms=14)

    plateActuationService.saveActuation(actuation)

    assert plateActuationService.loadActuation() == actuation


def testNothingOrSomethingUnreadableSavedMeansTheDefaults() -> None:
    assert plateActuationService.loadActuation() == PlateActuation()

    settingsService.writeValues({"plateActuation/actuator": "tertiary",
                                 "plateActuation/xTerms": "many"})

    assert plateActuationService.loadActuation() == PlateActuation()
