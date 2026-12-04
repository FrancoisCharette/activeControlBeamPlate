"""Tests for the side view at one frequency, before and after control (Figures 4.17 to 4.22)."""

from __future__ import annotations

import numpy as np
import pytest

from activeControlBeamPlate.models.activeControl import ControlBeam
from activeControlBeamPlate.models.beamActuation import BeamActuation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.models.sideView import SideViewChoice, exampleAt, thesisExamples
from activeControlBeamPlate.services import sideViewService
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.services.radiationService import Air, Radiator
from activeControlBeamPlate.services.sideViewService import computeSideView
from activeControlBeamPlate.services.thesisBeams import table34Beam

# The tables of Figures 4.17 to 4.22: mean square velocity and normalized pseudo-power,
# before and after control, in dB; and the volume displacement before control.
thesisTables = {
    100.0: ((-97.4, -102.8), (20.7, -11.8), -202.3),
    180.0: ((-58.0, -97.3), (67.5, 1.2), -166.0),
    400.0: ((-84.3, -86.2), (44.6, 25.8), -202.4),
    505.0: ((-51.7, -78.7), (79.3, 38.4), -172.3),
    625.0: ((-82.6, -66.2), (50.5, 55.4), -204.9),
    988.0: ((-55.3, -88.8), (78.0, 44.9), -185.0),
}


def inputs(**actuation: float) -> BeamInputs:
    return BeamInputs(BeamGeometry(), BeamMaterials(), BeamSupports(), BeamActuation(**actuation))


@pytest.fixture(scope="module")
def views():
    return {frequency: computeSideView(ControlBeam.table34, frequency, inputs())
            for frequency in thesisTables}


@pytest.mark.parametrize("frequency", [100.0, 400.0, 625.0, 988.0])
def testOffTheThesisResonancesTheReductionsAreTheTables(views, frequency) -> None:
    """Within 2 dB of each table's differences - including 625 Hz, where control loses."""
    (velocityBefore, velocityAfter), (powerBefore, powerAfter), _ = thesisTables[frequency]
    view = views[frequency]

    assert view.velocity.difference == pytest.approx(velocityBefore - velocityAfter, abs=2.0)
    assert view.pseudoPower.difference == pytest.approx(powerBefore - powerAfter, abs=2.0)


@pytest.mark.parametrize("frequency", [180.0, 505.0])
def testOnTheThesisResonancesTheReductionsAreWithin6dB(views, frequency) -> None:
    """180 and 505 Hz are the thesis's own resonances; the app's are a few Hz higher."""
    (velocityBefore, velocityAfter), (powerBefore, powerAfter), _ = thesisTables[frequency]
    view = views[frequency]

    assert view.velocity.difference == pytest.approx(velocityBefore - velocityAfter, abs=6.0)
    assert view.pseudoPower.difference == pytest.approx(powerBefore - powerAfter, abs=6.0)
    assert view.pseudoPower.difference > 30.0


@pytest.mark.parametrize("frequency", list(thesisTables))
def testTheLevelsBeforeControlAreTheTables(views, frequency) -> None:
    """Mean square velocity within 3.5 dB, volume displacement within 3.5 dB."""
    (velocityBefore, _), _, volumeBefore = thesisTables[frequency]
    view = views[frequency]

    assert view.velocity.before == pytest.approx(velocityBefore, abs=3.5)
    assert view.volume.before == pytest.approx(volumeBefore, abs=3.5)
    assert view.volume.after == float("-inf")


def testThePressureLevelsStandAConstantStepBelowTheThesis(views) -> None:
    """The thesis's pseudo-power before control, less the gap in volume displacement: ~36 dB."""
    offsets = [thesisTables[f][1][0] - views[f].pseudoPower.before
               - (thesisTables[f][2] - views[f].volume.before) for f in thesisTables]

    assert offsets == pytest.approx([36.0] * len(offsets), abs=1.0)


def testBeforeControlTheBeamRadiatesAsAMonopoleAndAfterAsADipole(views) -> None:
    """Section 4.5: the same level at every angle before; a minimum along the normal after."""
    view = views[100.0]

    assert np.ptp(view.pressureBefore) < 0.5
    assert view.pressureAfter[0] < view.pressureAfter[-1] - 100
    assert np.all(np.diff(view.pressureAfter) > 0)


def testTheDeflectionIsThatOfFigure417(views) -> None:
    """Clamped at the left; before control a dip near x = 0.065 m and the free end up;
    after, a little bump at the middle (Figure 4.17: 6e-9 m)."""
    view = views[100.0]
    x = view.positions

    assert view.deflectionBefore[0] == pytest.approx(0.0, abs=1e-11)
    assert 0.04 < x[np.argmin(view.deflectionBefore)] < 0.08
    assert view.deflectionBefore[-1] > 0
    middle = np.argmin(np.abs(x))
    assert view.deflectionAfter[middle] == pytest.approx(6e-9, rel=0.3)
    assert view.deflectionBefore[-1] == pytest.approx(8.3e-8, rel=0.5)


def testAtLowFrequencyThePressureIsTheMonopoles() -> None:
    """k₀L ≪ 1: |p| = ρ₀ ω² |D| / (2π R) at every angle, D the volume displacement."""
    beam = table34Beam()
    model = beam.alone(6, 18)
    uniform = np.zeros(18)
    uniform[0] = 1e-9  # w(x) = 1 nm everywhere
    air = Air()
    frequency, distance = 5.0, 1.2
    volume = 1e-9 * model.length * model.width

    pressure = Radiator(model, frequency, air).planePressure(
        frequency, uniform, np.radians([0.0, 45.0, 90.0]), distance)

    expected = air.density * (2 * np.pi * frequency) ** 2 * volume / (2 * np.pi * distance)
    assert pressure == pytest.approx(np.full(3, expected), rel=1e-4)


def testAPressureTheSameAtEveryAngleGivesItsOwnLevel() -> None:
    angles = np.radians(np.linspace(0, 90, 91))
    pressure = np.full(91, 20e-6 * np.sqrt(2) * 10)  # 20 dB SPL

    assert sideViewService.pseudoPowerLevel(angles, pressure) == pytest.approx(20.0, abs=1e-3)


def testOnlyTheTermsAreChecked() -> None:
    assert sideViewService.problemsWith(inputs(frequencyStep=0.0)) == []
    assert any("terms" in p for p in sideViewService.problemsWith(inputs(transverseTerms=1)))


def testTheExamplesAreTheThesissSixFrequencies() -> None:
    assert [example.frequency for example in thesisExamples] == list(thesisTables)
    assert exampleAt(ControlBeam.table34, 505.0).figure == "4.20"
    assert exampleAt(ControlBeam.table34, 506.0) is None
    assert exampleAt(ControlBeam.table32, 505.0) is None


def testItStartsOnFigure417AndKeepsTheChoice() -> None:
    assert sideViewService.loadChoice() == SideViewChoice(ControlBeam.table34, 100.0)

    sideViewService.saveChoice(SideViewChoice(ControlBeam.table32, 1234.5))

    assert sideViewService.loadChoice() == SideViewChoice(ControlBeam.table32, 1234.5)
