"""The sensor's response over the frequency band, in its two parts (Figure 2.12).

The sensor's voltage, eq. 2.35, is the integral of the beam's surface strain
over the sensor, scaled by the sensor's piezoelectric constants. That integral
has two parts: the strain of the axial displacement u, and that of the
transverse displacement w. Figure 2.12 plots both, and their sum, to show
which one the sensor answers to: the axial part is about constant below the
first axial resonance, and it is what is left near the transverse
anti-resonances.

The same inputs as the mean square velocity (beamResponseService), and the
same 0 Hz left out: a free-free beam has no single static shape to compute.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from activeControlBeamPlate.services.acpaModel import AcpaModel
from activeControlBeamPlate.services.beamResponseService import BeamInputs, bandFrequencies


@dataclass(frozen=True)
class BeamSensing:
    frequencies: np.ndarray  # Hz
    # |Δφ^c| and its two parts, eq. 2.35, in V for the applied voltage.
    total: np.ndarray
    axial: np.ndarray
    transverse: np.ndarray
    seconds: float  # how long the solving took
    leftOutZero: bool  # whether 0 Hz was in the band and left out

    def isFinite(self) -> bool:
        return all(np.all(np.isfinite(values))
                   for values in (self.total, self.axial, self.transverse))


def computeSensing(inputs: BeamInputs) -> BeamSensing:
    """The sensor's voltage and its axial and transverse parts at every frequency of the band."""
    started = time.perf_counter()
    actuation = inputs.actuation
    model = AcpaModel(
        inputs.geometry, inputs.materials, inputs.supports, actuation,
        actuation.axialTerms, actuation.transverseTerms,
    )
    frequencies = bandFrequencies(actuation)
    leftOutZero = bool(frequencies.size and frequencies[0] <= 0)
    frequencies = frequencies[frequencies > 0]
    axial, transverse = model.sensorVoltage(frequencies)
    return BeamSensing(
        frequencies, np.abs(axial + transverse), np.abs(axial), np.abs(transverse),
        time.perf_counter() - started, leftOutZero,
    )
