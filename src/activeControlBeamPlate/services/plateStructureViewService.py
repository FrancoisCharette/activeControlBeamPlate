"""The plate at one frequency, before and after control (Figures 7.16 to 7.31).

Section 7.5 shows, for Table 5.3's clamped plate at eight frequencies, three
things, before control and with the secondary actuator cancelling the volume
displacement (section 7.3, plateActiveControlService):

- three levels: the mean square velocity (eq. 5.12), the volume displacement
  (eq. 5.14, which the thesis's tables call volume velocity) and the pseudo
  radiated power over the half plane x = 0 (eqs. 7.6 and 7.7);
- the sound pressure in that half plane, over θ = -90° to 90° from the
  normal - plateRadiation.planePressure;
- the plate's transverse displacement over its surface, w(x, y) at the
  instant the primary's 1 V peaks - the real part of the complex response.

Levels are in dB re 1 m²/s², 1 m³ and, for pressure, 20 µPa rms, as on Beam >
Active Control > Side View (sideViewService). The pseudo-power of eq. 7.7,
πR²/(ρ₀c₀) ∫ |p|² |sin θ| dθ over the half plane, is normalized by
2πR² p_ref²/(ρ₀c₀), so a pressure the same at every angle gives its own level;
the thesis normalizes it too, without saying how. Nor does it give the
distance of its microphones from the plate; the beam's, 1.2 m, is taken. Its
reductions are what to compare.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import numpy as np

from activeControlBeamPlate.models.plateActiveControl import ControlPlate
from activeControlBeamPlate.models.plateConfiguration import PlateActuator
from activeControlBeamPlate.models.plateStructureView import PlateStructureChoice
from activeControlBeamPlate.services import settingsService
from activeControlBeamPlate.services.paepModel import PaepModel, legendreValues
from activeControlBeamPlate.services.plateActiveControlService import ControlInputs
from activeControlBeamPlate.services.plateRadiation import PlateRadiator
from activeControlBeamPlate.services.radiationService import Air
from activeControlBeamPlate.services.sideViewService import (
    Levels,
    decibels,
    microphoneDistance,
    soundLevels,
)

logger = logging.getLogger(__name__)
settingsGroup = "plateStructureView"
angleCount = 181  # θ every degree, from -90° to 90°
mapColumns = 81  # points along x on the displacement maps
mapRows = 65  # along y
lowestFrequency = 1.0  # Hz
highestFrequency = 2000.0


@dataclass(frozen=True)
class ActuatorOutline:
    """Where an actuator sits on the maps, in mm from the plate's corner."""

    name: str
    left: float
    bottom: float
    right: float
    top: float


@dataclass(frozen=True)
class PlateStructureView:
    frequency: float  # Hz
    xPositions: np.ndarray  # mm from the plate's corner, along its length
    yPositions: np.ndarray  # mm, along its width
    displacementBefore: np.ndarray  # m, Re w(x, y): rows along y, columns along x
    displacementAfter: np.ndarray
    angles: np.ndarray  # θ in degrees, -90 to 90, in the plane x = 0
    pressureBefore: np.ndarray  # dB SPL at R
    pressureAfter: np.ndarray
    velocity: Levels  # mean square velocity, dB re 1 m²/s²
    volume: Levels  # volume displacement, dB re 1 m³
    pseudoPower: Levels  # normalized pseudo-power, dB
    secondaryVoltage: complex  # V, for 1 V on the primary
    actuators: tuple[ActuatorOutline, ...]
    terms: tuple[int, int]  # P and Q
    seconds: float

    def isFinite(self) -> bool:
        return all(np.all(np.isfinite(values)) for values in (
            self.displacementBefore, self.displacementAfter, self.pressureBefore,
            self.pressureAfter)) and np.isfinite(self.secondaryVoltage)


def halfPlaneLevel(angles: np.ndarray, pressure: np.ndarray) -> float:
    """Eq. 7.6 over θ = -π/2 to π/2, normalized: dB of ∫ (p_rms/p_ref)² |sin θ| dθ / 2."""
    squared = (np.asarray(pressure) / np.sqrt(2.0) / 20e-6) ** 2
    integral = float(np.trapezoid(squared * np.abs(np.sin(angles)), angles)) / 2
    return decibels(integral, 1.0, power=True)


def computeStructureView(frequency: float, inputs: ControlInputs,
                         air: Air = Air()) -> PlateStructureView:
    """Figures 7.16 to 7.31's results for the plate chosen at `frequency`."""
    started = time.perf_counter()
    study = inputs.study()
    configuration = study.configuration
    terms = (study.actuation.xTerms, study.actuation.yTerms)
    model = PaepModel(configuration, *terms)
    frequencies = np.array([float(frequency)])
    before = model.coefficients(frequencies, model.force(configuration.primaryActuator, 1.0))
    fromSecondary = model.coefficients(
        frequencies, model.force(configuration.secondaryActuator, 1.0))
    volumeBefore = model.volumeDisplacement(before)[0]
    voltage = -volumeBefore / model.volumeDisplacement(fromSecondary)[0]
    after = before + voltage * fromSecondary
    volumeAfter = abs(model.volumeDisplacement(after)[0])
    if volumeAfter <= 1e-9 * abs(volumeBefore):
        volumeAfter = 0.0  # round-off: the control cancels it exactly

    radiator = PlateRadiator(model, float(frequency), air)
    angles = np.radians(np.linspace(-90.0, 90.0, angleCount))
    pressures = [radiator.planePressure(float(frequency), coefficients[:, 0], angles,
                                        microphoneDistance)
                 for coefficients in (before, after)]
    velocities = model.meanSquareVelocity(np.repeat(frequencies, 2),
                                          np.hstack([before, after]))
    plate = configuration.plate
    xPositions = np.linspace(0.0, plate.length, mapColumns)
    yPositions = np.linspace(0.0, plate.width, mapRows)
    return PlateStructureView(
        float(frequency), xPositions, yPositions,
        displacementMap(model, before[:, 0]), displacementMap(model, after[:, 0]),
        np.degrees(angles), soundLevels(pressures[0]), soundLevels(pressures[1]),
        Levels(*(decibels(float(value), 1.0, power=True) for value in velocities)),
        Levels(decibels(abs(volumeBefore), 1.0, power=False),
               decibels(volumeAfter, 1.0, power=False)),
        Levels(*(halfPlaneLevel(angles, pressure) for pressure in pressures)),
        complex(voltage), actuatorOutlines(configuration), terms,
        time.perf_counter() - started)


def displacementMap(model: PaepModel, coefficients: np.ndarray) -> np.ndarray:
    """Re w over the plate: rows along y (mapRows), columns along x (mapColumns)."""
    xCount, yCount = model.xAxis.count, model.yAxis.count
    xValues = legendreValues(xCount, np.linspace(-1.0, 1.0, mapColumns))
    yValues = legendreValues(yCount, np.linspace(-1.0, 1.0, mapRows))
    grid = coefficients.reshape(xCount, yCount)
    return (yValues.T @ grid.T @ xValues).real


def actuatorOutlines(configuration) -> tuple[ActuatorOutline, ...]:
    """Both actuators, from their centres (from the plate's middle) to the corner's frame."""
    plate = configuration.plate
    outlines = []
    for name, actuator in (("Primary", configuration.primaryActuator),
                           ("Secondary", configuration.secondaryActuator)):
        outlines.append(outlineOf(name, actuator, plate.length / 2, plate.width / 2))
    return tuple(outlines)


def outlineOf(name: str, actuator: PlateActuator, xMiddle: float, yMiddle: float
              ) -> ActuatorOutline:
    x, y = xMiddle + actuator.positionX, yMiddle + actuator.positionY
    return ActuatorOutline(name, x - actuator.length / 2, y - actuator.width / 2,
                           x + actuator.length / 2, y + actuator.width / 2)


def loadChoice() -> PlateStructureChoice:
    """The plate and frequency last shown, the defaults where missing or unreadable."""
    settings = settingsService.openSettings()
    default = PlateStructureChoice()
    plate, frequency = default.plate, default.frequency
    name = settings.value(f"{settingsGroup}/plate")
    if name is not None:
        try:
            plate = ControlPlate[str(name)]
        except KeyError:
            logger.warning("Ignoring unknown saved structure view plate: %r", name)
    try:
        frequency = float(settings.value(f"{settingsGroup}/frequency", default.frequency))
    except (TypeError, ValueError):
        logger.warning("Ignoring unreadable saved structure view frequency.")
    if not lowestFrequency <= frequency <= highestFrequency:
        frequency = default.frequency
    return PlateStructureChoice(plate, frequency)


def saveChoice(choice: PlateStructureChoice) -> None:
    settingsService.writeValues({f"{settingsGroup}/plate": choice.plate.name,
                                 f"{settingsGroup}/frequency": choice.frequency})
