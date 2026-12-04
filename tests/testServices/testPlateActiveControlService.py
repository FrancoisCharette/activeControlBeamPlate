"""Tests for the plate's volume displacement control and its radiation: Figures 7.1 and 7.2."""

from __future__ import annotations

import numpy as np
import pytest

from activeControlBeamPlate.models.plateActiveControl import ControlPlate, PlateControlChoice
from activeControlBeamPlate.models.plateActuation import PlateActuation
from activeControlBeamPlate.services import (
    plateActiveControlService,
    plateVolumeSensorService,
    settingsService,
)
from activeControlBeamPlate.services.paepModel import PaepModel
from activeControlBeamPlate.services.plateConfigurationService import tableConfiguration
from activeControlBeamPlate.services.plateRadiation import PlateRadiator, SideTransform
from activeControlBeamPlate.services.plateResponseService import PlateInputs
from activeControlBeamPlate.services.plateStripSensor import realModes
from activeControlBeamPlate.services.radiationService import Air


@pytest.fixture(scope="module")
def figure72():
    """Table 5.3's plate, worked out once: a few seconds."""
    return plateActiveControlService.computePlateControl(
        plateActiveControlService.ControlInputs(ControlPlate.table53, None))


def bareTable53() -> PaepModel:
    return PaepModel(plateVolumeSensorService.table53Configuration(), 12, 12,
                     withActuators=False)


def at(control, frequency: float) -> int:
    return int(np.argmin(np.abs(control.frequencies - frequency)))


def testTheSidesTransformsAreTheLegendrePolynomials() -> None:
    """∫ P_n(ξ) e^{iaξ} dξ = 2 iⁿ j_n(a): j₀ = sin a / a, j₁ = sin a / a² - cos a / a."""
    model = bareTable53()
    half = model.xAxis.length / 2
    side = SideTransform(model.xAxis, 30.0)
    k = np.array([0.7, 3.1, -12.0, 25.0])
    a = k * half

    values = side.at(k)

    j0 = np.sin(a) / a
    j1 = np.sin(a) / a**2 - np.cos(a) / a
    assert values[:, 0] == pytest.approx(2 * half * j0, rel=1e-5)
    assert values[:, 1] == pytest.approx(2j * half * j1, rel=1e-5)


def testAtLowFrequencyThePlateRadiatesAsABaffledMonopole() -> None:
    """Π → ρ₀ ω⁴ |D|² / (4π c₀): the far field of its volume displacement alone."""
    model = bareTable53()
    _, modes = realModes(model, 1)
    frequencies = np.array([2.0, 5.0])
    coefficients = np.tile(modes, (1, 2))
    air = Air()

    power = PlateRadiator(model, 10.0, air).power(frequencies, coefficients)

    volume = model.volumeDisplacement(coefficients)
    omega = 2 * np.pi * frequencies
    monopole = air.density * omega**4 * np.abs(volume) ** 2 / (4 * np.pi * air.soundSpeed)
    assert power == pytest.approx(monopole, rel=1e-3)


def testTheBarePlateLeavesOutTheActuators() -> None:
    configuration = plateVolumeSensorService.table53Configuration()
    bare = PaepModel(configuration, 8, 8, withActuators=False)
    loaded = PaepModel(configuration, 8, 8)

    thickness = configuration.plate.thickness * 1e-3
    assert bare.mass == pytest.approx(configuration.plate.density * thickness * bare.gram)
    assert not np.allclose(bare.mass, loaded.mass)


def testFigure71HasTheFirstFiveModesNamedByTheirHalfWaves(figure72) -> None:
    assert figure72.modeNames == ("(1,1)", "(2,1)", "(1,2)", "(3,1)", "(2,2)")
    assert figure72.modeFrequencies == pytest.approx([140.9, 246.6, 323.6, 418.4, 420.9],
                                                     abs=0.2)
    assert figure72.nondimensional[[0, -1]] == pytest.approx([0.1, 10.0])


def testFigure71sSlopesAreMonopoleDipoleAndQuadrupole(figure72) -> None:
    """Decades of efficiency per decade of k₀L_x, at the low end: 2, 4, 4, 2 and 6."""
    k, efficiencies = figure72.nondimensional, figure72.modalEfficiencies
    low, high = 0, int(np.argmin(np.abs(k - 0.3)))
    slopes = np.log10(efficiencies[:, high] / efficiencies[:, low]) / np.log10(k[high] / k[low])

    assert slopes == pytest.approx([2, 4, 4, 2, 6], abs=0.05)
    # Figure 7.1's values at k₀L_x = 0.1, read off its log axis.
    assert efficiencies[[0, 3], 0] == pytest.approx([6e-4, 1e-4], rel=0.2)
    assert 1e-12 < efficiencies[4, 0] < 1e-11


def testFigure72IsOverTheBandWithThePrimaryAtOneVolt(figure72) -> None:
    assert figure72.frequencies[[0, -1]] == pytest.approx([10.0, 500.0])
    assert figure72.frequencies.size == 981
    assert figure72.isFinite()
    assert figure72.terms == (12, 12)
    assert np.all(figure72.volumeAfter == 0.0)  # cancelled, as section 7.3 makes it


def testControlCutsThePowerAsFigure72Shows(figure72) -> None:
    """About 20 dB off resonance below 200 Hz, 50 at the (1,1) mode, and a rise near 465 Hz."""
    reduction = 10 * np.log10(figure72.powerBefore / figure72.powerAfter)

    assert 18 < reduction[at(figure72, 100.0)] < 25
    assert reduction[at(figure72, 140.5)] > 45
    assert reduction[at(figure72, 465.0)] < -5  # the secondary's lack of authority
    assert figure72.powerBefore[at(figure72, 100.0)] == pytest.approx(6e-11, rel=0.2)


def testTheConfiguredPlateUsesTheBandAndTermsOnActuation() -> None:
    actuation = PlateActuation(frequencyStart=0.0, frequencyEnd=100.0, frequencyStep=5.0,
                               xTerms=8, yTerms=8)
    inputs = plateActiveControlService.ControlInputs(
        ControlPlate.configured, PlateInputs(tableConfiguration(), actuation))

    control = plateActiveControlService.computePlateControl(inputs)

    assert control.frequencies[[0, -1]] == pytest.approx([5.0, 100.0])
    assert control.leftOutZero
    assert control.terms == (8, 8)
    assert control.isFinite()


def testTheChoiceIsKept() -> None:
    assert plateActiveControlService.loadChoice() == PlateControlChoice()
    plateActiveControlService.saveChoice(PlateControlChoice(ControlPlate.configured))

    assert plateActiveControlService.loadChoice().plate is ControlPlate.configured
    settingsService.writeValue("plateActiveControl/plate", "round")
    assert plateActiveControlService.loadChoice() == PlateControlChoice()
