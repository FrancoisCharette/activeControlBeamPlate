"""Optimal control of a beam's volume displacement, and the sound it radiates (chapter 4).

The primary actuator excites the beam with 1 V; the secondary one is given
the voltage that cancels the volume displacement sensor's signal, eq. 4.19.
That sensor is the film shaped for the beam with its actuators, read by
eq. 4.18 - which, as eq. 3.14, is the volume displacement itself - so the
secondary's voltage is the one that cancels the volume displacement:

    Δφ^a2 = -Δφ^a1 D^a1 / D^a2,

D^a being the volume displacement each actuator gives on its own (eq. 3.9).
Where D^a2 is small the secondary has no authority and its voltage soars.

Four of the thesis's results are worked out for the beam chosen:

- each bending mode's radiation efficiency over the non-dimensional frequency
  k₀L_x, Figures 4.2 and 4.7 - monopole modes rise as (k₀L_x)², multipole ones
  faster, and volume displacement control can only reach the first kind;
- the power the beam radiates over the band, before and after control,
  Figures 4.3 and 4.8 (radiationService);
- the beam's radiation efficiency over the band, before and after control,
  Figures 4.4 and 4.9 - control leaves the multipole modes, which radiate
  poorly, so at low frequency it falls;
- its mean square velocity, before and after, Figures 4.5 and 4.10 - where the
  power falls with it, control has cut the vibration rather than the efficiency;
- the volume displacement each actuator gives on its own at 1 V, and the
  beam's after control, Figures 4.6 and 4.11 - where the secondary's dips far
  below the primary's, it has no authority, and its voltage soars.

After control the volume displacement is zero, as eq. 4.19 makes it; what is
left is round-off, and is reported as the zero it is, as the thesis draws it.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, replace

import numpy as np

from activeControlBeamPlate.models.activeControl import ActiveControlChoice, ControlBeam
from activeControlBeamPlate.services import beamActuationService, settingsService
from activeControlBeamPlate.services.acpaModel import AcpaModel
from activeControlBeamPlate.services.beamResponseService import BeamInputs, bandFrequencies
from activeControlBeamPlate.services.radiationService import Air, Radiator
from activeControlBeamPlate.services.thesisBeams import ThesisBeam, table32Beam, table34Beam

logger = logging.getLogger(__name__)
settingsGroup = "beam/activeControl"
modeCount = 5  # Figures 4.2 and 4.7 draw the first five
nondimensionalPoints = 241
lowestNondimensional = 0.1
highestNondimensional = 10.0  # at least; more when the band reaches further
# Below this fraction of the primary's volume displacement, what is left after control
# is round-off: eq. 4.19 cancels it exactly.
roundOff = 1e-9


@dataclass(frozen=True)
class ActiveControl:
    frequencies: np.ndarray  # Hz
    powerBefore: np.ndarray  # W, the primary alone at 1 V
    powerAfter: np.ndarray  # W, with the secondary at its optimal voltage
    secondaryVoltage: np.ndarray  # complex V, eq. 4.19, for 1 V on the primary
    efficiencyBefore: np.ndarray  # eq. 4.14, over the band
    efficiencyAfter: np.ndarray
    velocityBefore: np.ndarray  # (m/s)², mean square velocity, eq. 2.30, for 1 V
    velocityAfter: np.ndarray
    volumeFromPrimary: np.ndarray  # |D| in m³, eq. 3.9, the primary alone at 1 V
    volumeFromSecondary: np.ndarray  # the secondary alone at 1 V
    volumeAfter: np.ndarray  # with the secondary at its optimal voltage: zero
    nondimensional: np.ndarray  # k₀L_x
    modalEfficiencies: np.ndarray  # one row per mode, over k₀L_x (eq. 4.14)
    modeFrequencies: np.ndarray  # Hz, of the modes drawn
    seconds: float
    leftOutZero: bool

    def isFinite(self) -> bool:
        return all(np.all(np.isfinite(values)) for values in (
            self.powerBefore, self.powerAfter, self.modalEfficiencies, self.efficiencyBefore,
            self.efficiencyAfter, self.velocityBefore, self.velocityAfter,
            self.volumeFromPrimary, self.volumeFromSecondary, self.volumeAfter))


def beamFor(choice: ControlBeam) -> ThesisBeam:
    return table32Beam() if choice is ControlBeam.table32 else table34Beam()


def computeActiveControl(choice: ControlBeam, inputs: BeamInputs, air: Air = Air()
                         ) -> ActiveControl:
    """Figures 4.2 to 4.6 (or 4.7 to 4.11) for the beam chosen, over the band on Actuation."""
    started = time.perf_counter()
    actuation = inputs.actuation
    terms = (actuation.axialTerms, actuation.transverseTerms)
    beam = beamFor(choice)
    primary = beam.drivenBy(beam.primary, *terms)
    secondary = beam.drivenBy(beam.secondary, *terms)
    frequencies = bandFrequencies(actuation)
    leftOutZero = bool(frequencies.size and frequencies[0] <= 0)
    frequencies = frequencies[frequencies > 0]

    # Eq. 4.3: k₀ = ω / c₀, here as k₀L_x.
    toNondimensional = 2 * np.pi * primary.length / air.soundSpeed
    top = max(highestNondimensional, float(frequencies.max()) * toNondimensional
              if frequencies.size else highestNondimensional)
    nondimensional = np.geomspace(lowestNondimensional, top, nondimensionalPoints)
    modalFrequencies = nondimensional / toNondimensional
    radiator = Radiator(primary, float(modalFrequencies.max()), air)

    # Figure 4.2: each mode moving alone, at the same amplitude at every frequency.
    modeFrequencies, modes, _ = primary.transverseModes()
    count = min(modeCount, modes.shape[1])
    efficiencies = np.array([
        radiator.efficiency(modalFrequencies, np.tile(modes[:, n], (modalFrequencies.size, 1)))
        for n in range(count)
    ])

    # Figures 4.3 to 4.6: the beam driven by the primary, and with the secondary cancelling D.
    control = solveControl(primary, secondary, frequencies)
    before, after = radiator.powers(frequencies, [control.before, control.after])
    velocityBefore = radiator.meanSquareVelocity(frequencies, control.before)
    velocityAfter = radiator.meanSquareVelocity(frequencies, control.after)
    return ActiveControl(
        frequencies, before, after, control.voltage,
        radiator.efficiencyOf(before, velocityBefore), radiator.efficiencyOf(after, velocityAfter),
        velocityBefore, velocityAfter, np.abs(control.volumeBefore),
        np.abs(control.volumeFromSecondary), control.volumeAfter,
        nondimensional, efficiencies, modeFrequencies[:count],
        time.perf_counter() - started, leftOutZero)


@dataclass(frozen=True)
class ControlSolution:
    """The beam's bending coefficients C^tr before and after control, one row per frequency."""

    before: np.ndarray  # the primary alone at 1 V
    fromSecondary: np.ndarray  # the secondary alone at 1 V
    voltage: np.ndarray  # complex V on the secondary, eq. 4.19
    after: np.ndarray  # both, the secondary at that voltage
    volumeBefore: np.ndarray  # complex D in m³, eq. 3.9
    volumeFromSecondary: np.ndarray
    volumeAfter: np.ndarray  # |D|: zero, round-off left out


def solveControl(primary: AcpaModel, secondary: AcpaModel, frequencies: np.ndarray
                 ) -> ControlSolution:
    """Eq. 4.19: the secondary's voltage that cancels the volume displacement, and its result."""
    P = primary.axialTerms
    fromPrimary = primary.coefficients(frequencies)[:, P:]
    fromSecondary = secondary.coefficients(frequencies)[:, P:]
    integral = primary.width * primary.transverseIntegral()  # eq. 3.9
    volumeBefore, volumeFromSecondary = fromPrimary @ integral, fromSecondary @ integral
    voltage = -volumeBefore / volumeFromSecondary
    after = fromPrimary + voltage[:, None] * fromSecondary
    return ControlSolution(fromPrimary, fromSecondary, voltage, after, volumeBefore,
                           volumeFromSecondary, volumeLeft(after @ integral, volumeBefore))


def volumeLeft(after: np.ndarray, before: np.ndarray) -> np.ndarray:
    """|D| after control, with what is only round-off of the primary's set to zero."""
    left = np.abs(after)
    return np.where(left <= roundOff * np.abs(before), 0.0, left)


def problemsWith(inputs: BeamInputs) -> list[str]:
    """What stops the curves: only the band and terms on Actuation are used."""
    driven = replace(inputs.actuation, voltageAmplitude=1.0)
    return [problem for problem in beamActuationService.problemsWith(driven, inputs.geometry)
            if "symmetric" not in problem.lower()]


def loadChoice() -> ActiveControlChoice:
    """The beam last shown, the default if missing or unreadable."""
    value = settingsService.openSettings().value(f"{settingsGroup}/beam")
    if value is None:
        return ActiveControlChoice()
    try:
        return ActiveControlChoice(ControlBeam(str(value)))
    except ValueError:
        logger.warning("Ignoring unknown saved control beam: %r", value)
        return ActiveControlChoice()


def saveChoice(choice: ActiveControlChoice) -> None:
    settingsService.writeValue(f"{settingsGroup}/beam", choice.beam.value)
