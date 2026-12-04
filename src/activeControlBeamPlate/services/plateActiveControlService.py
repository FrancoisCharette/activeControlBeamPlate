"""Optimal control of a plate's volume displacement, and the sound it radiates (chapter 7).

The primary actuator excites the plate with 1 V; the secondary one is given
the voltage that cancels the volume displacement (section 7.3),

    Δφ^a2 = -Δφ^a1 D^a1 / D^a2,

D^a being the volume displacement each actuator gives on its own (eq. 5.14),
as for the beam (activeControlService). Two of the thesis's results are
worked out for the plate chosen:

- each of its first five modes' radiation efficiency over the
  non-dimensional frequency k₀L_x, Figure 7.1 - the modes with a volume
  displacement rise as (k₀L_x)², like monopoles, the others faster, and they
  cross near k₀L_x = 2.5, below which volume displacement control works well;
- the power it radiates over the band, before and after control, Figure 7.2
  (plateRadiation).

Figure 7.1's modes are the bare plate's, without its actuators: they sit off
the plate's middle, so they would mix the near-equal (3,1) and (2,2) modes of
Table 5.3's plate and give (2,2) a volume displacement of its own. Each mode
is named (m, n) by its half-waves along x and y.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import numpy as np

from activeControlBeamPlate.models.plateActiveControl import ControlPlate, PlateControlChoice
from activeControlBeamPlate.models.plateActuation import DrivenActuator, PlateActuation
from activeControlBeamPlate.services import settingsService
from activeControlBeamPlate.services.activeControlService import volumeLeft
from activeControlBeamPlate.services.paepModel import PaepModel, legendreValues
from activeControlBeamPlate.services.plateRadiation import PlateRadiator
from activeControlBeamPlate.services.plateResponseService import PlateInputs, bandOf, blockSize
from activeControlBeamPlate.services.plateStripSensor import realModes
from activeControlBeamPlate.services.plateVolumeSensorService import table53Configuration
from activeControlBeamPlate.services.radiationService import Air

logger = logging.getLogger(__name__)
settingsGroup = "plateActiveControl"
modeCount = 5  # Figure 7.1 draws the first five
nondimensionalPoints = 241
lowestNondimensional = 0.1
highestNondimensional = 10.0  # at least; more when the band reaches further
# Figure 7.2: the primary actuator at 1 V, 10 to 500 Hz.
table53Actuation = PlateActuation(
    actuator=DrivenActuator.primary, frequencyStart=10.0, frequencyEnd=500.0,
    frequencyStep=0.5,
)
# Where a mode's half-waves are counted, from -1 to 1 across the plate. A line near
# an edge or on a nodal line sees only round-off, so the count most lines agree on is kept.
countingLines = np.linspace(-0.8, 0.8, 11)


@dataclass(frozen=True)
class PlateControl:
    frequencies: np.ndarray  # Hz
    powerBefore: np.ndarray  # W, the primary alone at 1 V
    powerAfter: np.ndarray  # W, with the secondary at its optimal voltage
    secondaryVoltage: np.ndarray  # complex V, for 1 V on the primary
    volumeAfter: np.ndarray  # |D| in m³ after control: zero, round-off left out
    nondimensional: np.ndarray  # k₀L_x
    modalEfficiencies: np.ndarray  # one row per mode, over k₀L_x
    modeNames: tuple[str, ...]  # "(m,n)" of each row
    modeFrequencies: np.ndarray  # Hz, of the bare plate's modes drawn
    terms: tuple[int, int]  # P and Q
    seconds: float
    leftOutZero: bool

    def isFinite(self) -> bool:
        return all(np.all(np.isfinite(values)) for values in (
            self.powerBefore, self.powerAfter, self.modalEfficiencies))


@dataclass(frozen=True)
class ControlInputs:
    plate: ControlPlate
    configured: PlateInputs | None  # the configured plate and its actuation; used when chosen

    def study(self) -> PlateInputs:
        """The plate and its band and terms, for the plate chosen."""
        if self.plate is ControlPlate.table53:
            return PlateInputs(table53Configuration(), table53Actuation)
        return self.configured


def computePlateControl(inputs: ControlInputs, air: Air = Air()) -> PlateControl:
    """Figures 7.1 and 7.2 for the plate chosen."""
    started = time.perf_counter()
    study = inputs.study()
    configuration, actuation = study.configuration, study.actuation
    terms = (actuation.xTerms, actuation.yTerms)
    model = PaepModel(configuration, *terms)
    frequencies, leftOutZero = bandOf(actuation)
    frequencies = frequencies[frequencies > 0]
    radiator = PlateRadiator(model, float(frequencies.max()) if frequencies.size else 1.0, air)

    primary = model.force(configuration.primaryActuator, 1.0)
    secondary = model.force(configuration.secondaryActuator, 1.0)
    before, after, voltage, volume = [], [], [], []
    for start in range(0, frequencies.size, blockSize):
        band = frequencies[start:start + blockSize]
        fromPrimary = model.coefficients(band, primary)
        fromSecondary = model.coefficients(band, secondary)
        volumePrimary = model.volumeDisplacement(fromPrimary)
        gain = -volumePrimary / model.volumeDisplacement(fromSecondary)
        controlled = fromPrimary + gain[None, :] * fromSecondary
        powers = radiator.powers(band, [fromPrimary, controlled])
        before.append(powers[0])
        after.append(powers[1])
        voltage.append(gain)
        volume.append(volumeLeft(model.volumeDisplacement(controlled), volumePrimary))

    nondimensional, efficiencies, names, modeFrequencies = modalEfficiencies(
        configuration, terms, frequencies, air)
    return PlateControl(
        frequencies, joined(before), joined(after), joined(voltage, complex), joined(volume),
        nondimensional, efficiencies, names, modeFrequencies, terms,
        time.perf_counter() - started, leftOutZero)


def modalEfficiencies(configuration, terms: tuple[int, int], frequencies: np.ndarray,
                      air: Air) -> tuple[np.ndarray, np.ndarray, tuple[str, ...], np.ndarray]:
    """Figure 7.1: each of the bare plate's first modes moving alone, over k₀L_x."""
    bare = PaepModel(configuration, *terms, withActuators=False)
    toNondimensional = 2 * np.pi * bare.xAxis.length / air.soundSpeed  # k₀L_x per Hz
    top = max(highestNondimensional, float(frequencies.max()) * toNondimensional
              if frequencies.size else highestNondimensional)
    nondimensional = np.geomspace(lowestNondimensional, top, nondimensionalPoints)
    modalFrequencies = nondimensional / toNondimensional
    radiator = PlateRadiator(bare, float(modalFrequencies.max()), air)
    count = min(modeCount, bare.xAxis.count * bare.yAxis.count)
    modeFrequencies, modes = realModes(bare, count)
    efficiencies = np.array([
        radiator.efficiency(modalFrequencies,
                            np.tile(modes[:, n:n + 1], (1, modalFrequencies.size)))
        for n in range(count)
    ])
    names = tuple("({},{})".format(*halfWaves(bare, modes[:, n])) for n in range(count))
    return nondimensional, efficiencies, names, modeFrequencies


def halfWaves(model: PaepModel, mode: np.ndarray) -> tuple[int, int]:
    """(m, n): the half-waves of a mode along x and along y, from its sign changes."""
    xCount, yCount = model.xAxis.count, model.yAxis.count
    across = np.linspace(-0.98, 0.98, 400)
    shape = legendreValues(xCount, across).T @ mode.reshape(xCount, yCount) @ legendreValues(
        yCount, across)  # w at (x, y)
    lines = np.searchsorted(across, countingLines)
    along = mostCommon([signChanges(shape[:, line]) for line in lines])
    sideways = mostCommon([signChanges(shape[line, :]) for line in lines])
    return along + 1, sideways + 1


def mostCommon(counts: list[int]) -> int:
    return int(np.bincount(counts).argmax())


def signChanges(values: np.ndarray) -> int:
    """How often `values` changes sign, leaving out what is too small to tell."""
    kept = values[np.abs(values) > 1e-3 * np.abs(values).max()]
    return int(np.count_nonzero(np.diff(np.sign(kept))))


def joined(parts: list[np.ndarray], kind: type = float) -> np.ndarray:
    return np.concatenate(parts) if parts else np.empty(0, dtype=kind)


def loadChoice() -> PlateControlChoice:
    """The plate last shown, the default if missing or unreadable."""
    value = settingsService.openSettings().value(f"{settingsGroup}/plate")
    if value is None:
        return PlateControlChoice()
    try:
        return PlateControlChoice(ControlPlate[str(value)])
    except KeyError:
        logger.warning("Ignoring unknown saved control plate: %r", value)
        return PlateControlChoice()


def saveChoice(choice: PlateControlChoice) -> None:
    settingsService.writeValue(f"{settingsGroup}/plate", choice.plate.name)
