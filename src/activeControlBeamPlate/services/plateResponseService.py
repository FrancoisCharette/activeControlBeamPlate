"""The plate's response over the band, by both models of Figures 5.2 and 5.3.

For the plate of Plate > Configuration > Parameters, driven as Plate >
Actuation says: the mean square velocity (eq. 5.11) and the volume
displacement (eq. 5.13), each from the P.A.E.P. model (paepModel, with the
actuators' mass and stiffness and the edges' springs) and from the static
model of [KIM et al. 1991] (staticPlateModel, simply supported, actuators
weightless). The thesis plots both per volt; at 1 V these are its units.

0 Hz is left out of the band: the plate does not move at rest, and a
logarithmic graph has no place for zero. The frequencies are worked out a
block at a time, so a long band does not hold every coefficient at once.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from activeControlBeamPlate.models.plateActuation import PlateActuation
from activeControlBeamPlate.models.plateConfiguration import PlateConfiguration
from activeControlBeamPlate.services import staticPlateModel
from activeControlBeamPlate.services.beamActuationService import frequencyCount
from activeControlBeamPlate.services.paepModel import PaepModel

blockSize = 4000


@dataclass(frozen=True)
class PlateInputs:
    configuration: PlateConfiguration
    actuation: PlateActuation


@dataclass(frozen=True)
class PlateResponse:
    frequencies: np.ndarray  # Hz
    staticVelocity: np.ndarray  # ⟨ẇ²⟩, (m/s)²
    paepVelocity: np.ndarray
    staticVolume: np.ndarray  # |D|, m³
    paepVolume: np.ndarray
    naturalFrequencies: np.ndarray  # Hz, P.A.E.P., undamped, within the band
    seconds: float
    leftOutZero: bool = False

    def isFinite(self) -> bool:
        return all(np.all(np.isfinite(values)) for values in (
            self.staticVelocity, self.paepVelocity, self.staticVolume, self.paepVolume))


def bandOf(actuation: PlateActuation) -> tuple[np.ndarray, bool]:
    """The band's frequencies, without 0 Hz, and whether 0 Hz was in it."""
    frequencies = (actuation.frequencyStart
                   + actuation.frequencyStep * np.arange(frequencyCount(actuation)))
    zero = np.isclose(frequencies, 0.0)
    return frequencies[~zero], bool(zero.any())


def computePlateResponse(inputs: PlateInputs) -> PlateResponse:
    started = time.perf_counter()
    configuration, actuation = inputs.configuration, inputs.actuation
    frequencies, leftOutZero = bandOf(actuation)
    actuator = getattr(configuration, actuation.actuator.field)
    voltage = actuation.voltageAmplitude
    model = PaepModel(configuration, actuation.xTerms, actuation.yTerms)
    force = model.force(actuator, voltage)
    parts: dict[str, list[np.ndarray]] = {name: [] for name in (
        "staticVelocity", "paepVelocity", "staticVolume", "paepVolume")}
    for start in range(0, frequencies.size, blockSize):
        block = frequencies[start:start + blockSize]
        coefficients = model.coefficients(block, force)
        parts["paepVelocity"].append(model.meanSquareVelocity(block, coefficients))
        parts["paepVolume"].append(np.abs(model.volumeDisplacement(coefficients)))
        velocity, volume = staticPlateModel.response(configuration.plate, actuator, voltage,
                                                     block)
        parts["staticVelocity"].append(velocity)
        parts["staticVolume"].append(np.abs(volume))
    joined = {name: np.concatenate(values) if values else np.empty(0)
              for name, values in parts.items()}
    natural = model.naturalFrequencies()
    inBand = natural[(natural >= frequencies.min()) & (natural <= frequencies.max())] \
        if frequencies.size else np.empty(0)
    return PlateResponse(
        frequencies=frequencies,
        naturalFrequencies=inBand,
        seconds=time.perf_counter() - started,
        leftOutZero=leftOutZero,
        **joined,
    )
