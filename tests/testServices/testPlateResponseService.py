"""Tests for the plate's response by P.A.E.P. and the static model (Figures 5.2 and 5.3)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from activeControlBeamPlate.models.plateActuation import DrivenActuator, PlateActuation
from activeControlBeamPlate.models.plateConfiguration import PlateSupports
from activeControlBeamPlate.services import plateEdgeConditions, staticPlateModel
from activeControlBeamPlate.services.paepModel import PaepModel
from activeControlBeamPlate.services.plateConfigurationService import tableConfiguration
from activeControlBeamPlate.services.plateEdgeConditions import EdgeCondition
from activeControlBeamPlate.services.plateResponseService import (
    PlateInputs,
    bandOf,
    computePlateResponse,
)

# Table 5.2, the P.A.E.P. column: the simply supported plate's first twelve modes, in Hz.
table52 = (77.5, 177.4, 208.0, 307.9, 343.9, 425.5, 474.3, 525.3, 577.0, 691.6, 707.3, 730.0)
# Read off Figures 5.2 and 5.3 between the peaks, where both models' curves lie together:
# (frequency in Hz, mean square velocity in (m/s)²) and (frequency, volume displacement in m³).
figure52 = ((110, 1.6e-10), (255, 8.0e-10), (380, 7.0e-10), (635, 3.3e-9), (785, 4.4e-9))
figure53 = ((10, 3.1e-9), (380, 4.4e-10), (600, 2.3e-10), (800, 3.2e-10))


@pytest.fixture(scope="module")
def response():
    return computePlateResponse(PlateInputs(tableConfiguration(), PlateActuation()))


def at(response, frequency: float, values: np.ndarray) -> float:
    return float(values[np.argmin(np.abs(response.frequencies - frequency))])


def testTheNaturalFrequenciesAreTable52s(response) -> None:
    """The first within 1.1 %, the other eleven within 0.5 %."""
    assert response.naturalFrequencies[0] == pytest.approx(table52[0], rel=0.011)
    assert response.naturalFrequencies[1:12] == pytest.approx(table52[1:], rel=0.005)


def testTwelveTermsEachWayAreEnough() -> None:
    fewer = PaepModel(tableConfiguration(), 12, 12).naturalFrequencies()[:12]
    more = PaepModel(tableConfiguration(), 16, 16).naturalFrequencies()[:12]

    assert np.abs(fewer - more).max() < 0.15


@pytest.mark.parametrize(("frequency", "level"), figure52)
def testBetweenThePeaksTheVelocityIsFigure52s(response, frequency, level) -> None:
    assert at(response, frequency, response.paepVelocity) == pytest.approx(level, rel=0.15)
    assert at(response, frequency, response.staticVelocity) == pytest.approx(level, rel=0.15)


@pytest.mark.parametrize(("frequency", "level"), figure53)
def testBetweenThePeaksTheVolumeDisplacementIsFigure53s(response, frequency, level) -> None:
    assert at(response, frequency, response.paepVolume) == pytest.approx(level, rel=0.15)
    assert at(response, frequency, response.staticVolume) == pytest.approx(level, rel=0.15)


def testTheModelsAgreeOnTheVelocityAsFigure52Shows(response) -> None:
    """Within 10 % to 650 Hz, but right at the peaks, where a hertz decides the height.

    Above, toward the (3,3) mode, the two part - by up to 45 % at 700 Hz - as the
    figure's dashed curve leaves the solid one there.
    """
    ratio = response.paepVelocity / response.staticVelocity
    nearPeak = response.frequencies > 650
    for natural in table52:
        nearPeak |= np.abs(response.frequencies - natural) < 6
    assert np.all(np.abs(ratio[~nearPeak] - 1) < 0.1)
    assert at(response, 700.0, ratio) > 1.2


def testOnlyPaepSeesTheEvenModesInTheVolumeDisplacement(response) -> None:
    """Figure 5.3: the actuators' mass and stiffness put small peaks at (4,1), near 577 Hz."""
    band = (response.frequencies > 560) & (response.frequencies < 600)
    assert response.paepVolume[band].max() > 3 * response.staticVolume[band].max()


def testTheLineMomentIsTheForcePairsAtLeadingOrder() -> None:
    """A film thin beside the plate: Y d Δφ (h + t)/(1 - ν), the stiffness correction gone."""
    configuration = tableConfiguration()
    thin = replace(configuration.primaryActuator, thickness=1e-4)
    moment = staticPlateModel.lineMoment(configuration.plate, thin, 1.0)
    expected = (thin.youngsModulus.real * thin.dzx * (configuration.plate.thickness + 1e-4)
                * 1e-3 / (1 - thin.poissonRatio))
    assert moment == pytest.approx(expected, rel=1e-3)


def edgesSetTo(condition: EdgeCondition, edges=plateEdgeConditions.edges, lossFactor=0.0):
    configuration = tableConfiguration()
    supports = configuration.supports
    for edge in edges:
        supports = plateEdgeConditions.withCondition(supports, edge, condition,
                                                     configuration.plate)
        supports = plateEdgeConditions.withLossFactor(supports, edge, lossFactor)
    return replace(configuration, supports=supports)


@pytest.mark.parametrize("configuration", [
    replace(tableConfiguration(), supports=PlateSupports()),
    edgesSetTo(EdgeCondition.clamped),
    edgesSetTo(EdgeCondition.clamped, edges=("edgeYPositive",)),
], ids=["free", "clamped", "oneEdgeClamped"])
def testTheStaticModelIsLeftOutUnlessAllFourEdgesAreSimplySupported(configuration) -> None:
    actuation = PlateActuation(frequencyStart=100.0, frequencyEnd=110.0)
    supported = computePlateResponse(PlateInputs(tableConfiguration(), actuation))
    other = computePlateResponse(PlateInputs(configuration, actuation))

    assert supported.hasStatic
    assert not other.hasStatic
    assert other.staticVelocity is None and other.staticVolume is None
    assert other.isFinite()
    assert not np.allclose(other.paepVelocity, supported.paepVelocity, rtol=0.1, atol=0)


def testDampedSimplySupportedEdgesAreStillSimplySupported() -> None:
    damped = edgesSetTo(EdgeCondition.simplySupported, lossFactor=0.01)
    response = computePlateResponse(PlateInputs(damped, PlateActuation(frequencyEnd=20.0)))

    assert response.hasStatic


def testTheSecondaryActuatorDrivesItToo() -> None:
    actuation = PlateActuation(actuator=DrivenActuator.secondary, frequencyEnd=100.0)
    secondary = computePlateResponse(PlateInputs(tableConfiguration(), actuation))
    primary = computePlateResponse(PlateInputs(tableConfiguration(),
                                               replace(actuation, actuator=DrivenActuator.primary)))

    assert np.all(secondary.paepVelocity > 0)
    assert not np.allclose(secondary.paepVolume, primary.paepVolume, rtol=0.05, atol=0)


def testTheResponseGrowsAsTheVoltageSquared() -> None:
    one = computePlateResponse(PlateInputs(tableConfiguration(), PlateActuation(frequencyEnd=50)))
    two = computePlateResponse(PlateInputs(tableConfiguration(),
                                           PlateActuation(voltageAmplitude=2.0, frequencyEnd=50)))

    assert two.paepVelocity == pytest.approx(4 * one.paepVelocity)
    assert two.staticVolume == pytest.approx(2 * one.staticVolume)


def testZeroHertzIsLeftOutAndALongBandIsWorkedOutInBlocks() -> None:
    actuation = PlateActuation(frequencyStart=0.0, frequencyEnd=900.0, frequencyStep=0.1)
    frequencies, leftOutZero = bandOf(actuation)
    assert leftOutZero
    assert frequencies[0] == pytest.approx(0.1)

    response = computePlateResponse(PlateInputs(tableConfiguration(), actuation))
    assert response.leftOutZero
    assert response.paepVelocity.size == response.frequencies.size == 9000
    assert response.isFinite()
