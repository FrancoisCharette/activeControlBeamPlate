"""Tests for working out the beam's response over the band."""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from activeControlBeamPlate.models.beamActuation import BeamActuation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.services.beamResponseService import (
    BeamInputs,
    bandFrequencies,
    computeResponse,
)


def inputs(**actuation: float) -> BeamInputs:
    return BeamInputs(BeamGeometry(), BeamMaterials(), BeamSupports(),
                      replace(BeamActuation(), **actuation))


def testTheBandIsEveryStepFromStartToEnd() -> None:
    frequencies = bandFrequencies(BeamActuation())

    assert frequencies[0] == 1.0 and frequencies[-1] == 3200.0 and len(frequencies) == 3200


def testTheResponseCoversTheBand() -> None:
    response = computeResponse(inputs())

    assert len(response.frequencies) == len(response.meanSquareVelocity) == 3200
    assert np.all(response.meanSquareVelocity > 0)
    assert not response.leftOutZero


def testTheNaturalFrequenciesListedAreThoseInTheBand() -> None:
    response = computeResponse(inputs(frequencyStart=400.0, frequencyEnd=1800.0))

    assert np.round(response.naturalFrequencies).tolist() == [525.0, 1033.0, 1711.0]


def testZeroHertzIsLeftOutAndSaidSo() -> None:
    """At rest there is no velocity, and a free-free beam has no static shape to solve."""
    response = computeResponse(inputs(frequencyStart=0.0, frequencyEnd=100.0))

    assert response.leftOutZero
    assert response.frequencies[0] == 1.0
    assert len(response.frequencies) == 100
