"""The beam's transverse mean square velocity over the frequency band (Figure 2.8).

Puts together what the Configuration and Actuation tabs hold - the beam, its
materials and supports, how it is driven - and solves eq. 2.29 at every
frequency of the band (acpaModel). Plain numbers in, plain numbers out: the
worker runs it off the interface thread, and the tests call it directly.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from activeControlBeamPlate.models.beamActuation import BeamActuation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports
from activeControlBeamPlate.services import beamActuationService
from activeControlBeamPlate.services.acpaModel import AcpaModel


@dataclass(frozen=True)
class BeamInputs:
    """Everything the response depends on, as the tabs hold it."""

    geometry: BeamGeometry
    materials: BeamMaterials
    supports: BeamSupports
    actuation: BeamActuation


@dataclass(frozen=True)
class BeamResponse:
    frequencies: np.ndarray  # Hz
    meanSquareVelocity: np.ndarray  # (m/s)², for the applied voltage
    naturalFrequencies: np.ndarray  # Hz, undamped, within the band
    seconds: float  # how long the solving took
    leftOutZero: bool  # whether 0 Hz was in the band and left out

    def isFinite(self) -> bool:
        return bool(np.all(np.isfinite(self.meanSquareVelocity)))


def bandFrequencies(actuation: BeamActuation) -> np.ndarray:
    """The band's frequencies, both ends included."""
    count = beamActuationService.frequencyCount(actuation)
    return actuation.frequencyStart + actuation.frequencyStep * np.arange(count)


def computeResponse(inputs: BeamInputs) -> BeamResponse:
    """⟨ẇ²⟩ at every frequency of the band, and the natural frequencies inside it.

    0 Hz is left out: at rest there is no velocity, and a beam held by
    nothing - free-free - has no single static shape to compute there.
    """
    started = time.perf_counter()
    actuation = inputs.actuation
    model = AcpaModel(
        inputs.geometry, inputs.materials, inputs.supports, actuation,
        actuation.axialTerms, actuation.transverseTerms,
    )
    frequencies = bandFrequencies(actuation)
    leftOutZero = bool(frequencies.size and frequencies[0] <= 0)
    frequencies = frequencies[frequencies > 0]
    velocity = model.meanSquareVelocity(frequencies)
    natural = model.naturalFrequencies()
    natural = natural[(natural >= actuation.frequencyStart) & (natural <= actuation.frequencyEnd)]
    return BeamResponse(frequencies, velocity, natural, time.perf_counter() - started,
                        leftOutZero)
