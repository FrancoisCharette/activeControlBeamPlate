"""Tests for two volume displacement sensors on Table 3.2's beam (Figure 3.9)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from activeControlBeamPlate.models.beamActuation import BeamActuation, Excitation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.models.pvdfOutput import OutputBeam, PvdfOutputChoice, SignalMethod
from activeControlBeamPlate.services import pvdfOutputService
from activeControlBeamPlate.services.beamEndConditions import EndCondition, withCondition
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.services.pvdfOutputService import computePvdfOutput, table32Models
from activeControlBeamPlate.services.shapedSensorService import ShapedSensorError


def inputs(**actuation: object) -> BeamInputs:
    return BeamInputs(BeamGeometry(), BeamMaterials(), BeamSupports(), BeamActuation(**actuation))


@pytest.fixture(scope="module")
def figure39():
    return computePvdfOutput(OutputBeam.table32, inputs())


def volumeDisplacement(frequencies: np.ndarray) -> np.ndarray:
    beam, _, _ = table32Models(6, 18)
    bending = beam.coefficients(frequencies)[:, beam.axialTerms:]
    return np.abs(beam.width * bending @ beam.transverseIntegral())


def dips(values: np.ndarray, frequencies: np.ndarray) -> list[float]:
    low = np.median(values) / 3
    return [float(frequencies[i]) for i in range(1, values.size - 1)
            if values[i] < values[i - 1] and values[i] < values[i + 1] and values[i] < low]


def testTable32sBeamResonatesWhereFigure39Peaks() -> None:
    """About 85, 345, 760, 2110 and 3050 Hz; the fourth mode barely shows in the figure."""
    beam, _, _ = table32Models(6, 18)

    frequencies = beam.transverseModes()[0][:6]

    assert frequencies == pytest.approx([84.5, 337.9, 760.6, 1350.5, 2111.9, 3039.9], rel=2e-3)


def testTheFilmShapedForTheActuatorsReadsTheVolumeDisplacementByEq314(figure39) -> None:
    """What section 3.2 builds it to do: exactly, when the modes' strains are orthogonal."""
    ratio = figure39.modalWith / volumeDisplacement(figure39.frequencies)

    assert ratio.max() / ratio.min() == pytest.approx(1.0, abs=1e-6)


def testTheDipsAreThoseOfFigure39(figure39) -> None:
    """Shaped with actuators: near 400 and 2660 Hz. Shaped without: near 400, then above 2850."""
    frequencies = figure39.frequencies
    shapedWith = dips(figure39.modalWith, frequencies)
    shapedWithout = dips(figure39.modalWithout, frequencies)

    assert shapedWith[0] == pytest.approx(400, abs=25)
    assert shapedWith[-1] == pytest.approx(2660, abs=40)
    assert shapedWithout[0] == pytest.approx(400, abs=25)
    assert shapedWithout[-1] > 2850


def testBelow2400HzTheTwoFilmsAgreeAsFigure39Says(figure39) -> None:
    """Section 3.3.2: the shape change is negligible below 2400 Hz, but near the dips."""
    band = (figure39.frequencies > 500) & (figure39.frequencies < 2400)
    ratio = figure39.modalWithout[band] / figure39.modalWith[band]

    assert np.median(np.abs(np.log10(ratio))) < 0.05


def testByTheFilmsOwnIntegralTheBareBeamsShapeFollowsTheVolumeDisplacement(figure39) -> None:
    """Eq. 3.10: the parabola reads w integrated, whatever the actuators do to the modes."""
    ratio = figure39.filmWithout / volumeDisplacement(figure39.frequencies)
    deviation = np.abs(np.log10(ratio / np.median(ratio)))

    assert np.mean(deviation < np.log10(1.1)) > 0.9


def testItIsVoltsPerVoltOnThePrimaryActuator(figure39) -> None:
    """At 1600 Hz, off resonance: a few microvolts from a few hundred square millimetres of film."""
    assert figure39.modalWith[1599] == pytest.approx(6.8e-6, rel=0.05)
    assert figure39.isFinite()


def testTheConfiguredFreeFreeBeamHasNoSensor() -> None:
    with pytest.raises(ShapedSensorError, match="rigid body"):
        computePvdfOutput(OutputBeam.configured, inputs(frequencyEnd=100.0))


def testTheConfiguredBeamIsDrivenAsOnActuation() -> None:
    geometry, materials = BeamGeometry(), BeamMaterials()
    supports = BeamSupports()
    for end in ("left", "right"):
        supports = withCondition(supports, end, EndCondition.clamped, geometry, materials)
    held = BeamInputs(geometry, materials, supports, BeamActuation(frequencyEnd=200.0))
    doubled = replace(held, actuation=replace(held.actuation, voltageAmplitude=2.0))

    one, two = computePvdfOutput(OutputBeam.configured, held), computePvdfOutput(
        OutputBeam.configured, doubled)

    assert two.filmWith == pytest.approx(2 * one.filmWith)


def testTable32IgnoresTheExcitationAndVoltageChosenOnActuation() -> None:
    """Figure 3.9 is the primary actuator alone, at 1 V; only the band and terms are used."""
    symmetric = inputs(excitation=Excitation.pureBending, voltageAmplitude=0.0)

    assert pvdfOutputService.problemsWith(OutputBeam.table32, symmetric, ["anything"]) == []
    assert pvdfOutputService.problemsWith(OutputBeam.configured, symmetric, ["x"]) == ["x"]


def testTheBandIsStillChecked() -> None:
    problems = pvdfOutputService.problemsWith(OutputBeam.table32, inputs(frequencyStep=0.0), [])

    assert any("step" in problem for problem in problems)


def testTheChoiceIsKept() -> None:
    chosen = PvdfOutputChoice(OutputBeam.configured, SignalMethod.film)
    pvdfOutputService.saveChoice(chosen)

    assert pvdfOutputService.loadChoice() == chosen


def testItStartsOnFigure39() -> None:
    assert pvdfOutputService.loadChoice() == PvdfOutputChoice(OutputBeam.table32,
                                                              SignalMethod.modal)
