"""Tests for the sensor's response over the band (Figure 2.12)."""

from __future__ import annotations

import numpy as np
import pytest

from activeControlBeamPlate.models.beamActuation import BeamActuation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.services.beamSensingService import computeSensing


def inputs(**actuation: float) -> BeamInputs:
    return BeamInputs(BeamGeometry(), BeamMaterials(), BeamSupports(),
                      BeamActuation(**actuation))


def testTheThreeCurvesCoverTheBand() -> None:
    sensing = computeSensing(inputs(frequencyStart=10.0, frequencyEnd=400.0, frequencyStep=5.0))

    assert sensing.frequencies[0] == 10.0 and sensing.frequencies[-1] == 400.0
    for values in (sensing.total, sensing.axial, sensing.transverse):
        assert values.shape == sensing.frequencies.shape
    assert sensing.isFinite()
    assert not sensing.leftOutZero


def testTheTotalIsThePartsAddedWithTheirPhases() -> None:
    """Never more than the two magnitudes added; at an anti-resonance, much less."""
    sensing = computeSensing(inputs())

    assert np.all(sensing.total <= sensing.axial + sensing.transverse + 1e-15)
    assert sensing.total.min() < 0.1 * sensing.axial.min()


def testAt1VTheLevelsAreThoseOfTheModelNotQuiteTheFigures() -> None:
    """1.8e-4 V of axial strain; Figure 2.12 draws 2.5e-4 - see the manual."""
    sensing = computeSensing(inputs(frequencyEnd=200.0))

    assert sensing.axial[99] == pytest.approx(1.82e-4, rel=0.02)


def testItGoesAsTheVoltage() -> None:
    one = computeSensing(inputs(frequencyEnd=50.0))
    sixty = computeSensing(inputs(frequencyEnd=50.0, voltageAmplitude=60.0))

    assert sixty.total == pytest.approx(60 * one.total)


def testZeroHertzIsLeftOutAndSaidSo() -> None:
    sensing = computeSensing(inputs(frequencyStart=0.0, frequencyEnd=10.0))

    assert sensing.frequencies[0] == 1.0
    assert sensing.leftOutZero
