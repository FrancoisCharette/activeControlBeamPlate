"""The beam seen from the side at one frequency, before and after control (Figures 4.17 to 4.22).

Section 4.5 shows, for the clamped-free beam at six frequencies, three things
side by side, before control and with the secondary actuator cancelling the
volume displacement (eq. 4.19, activeControlService):

- the transverse deflection along the beam, w(x) at the instant the primary's
  1 V peaks - the real part of the complex response;
- the sound pressure in the beam's longitudinal plane (y = 0) at R = 1.2 m,
  where the thesis's microphone was, over θ = 0° (the normal) to 90° (along
  the beam, toward its free end) - radiationService.planePressure;
- three levels: the mean square velocity (eq. 2.30), the volume displacement
  (eq. 3.9, which the thesis's tables call volume velocity) and the pseudo
  radiated power over that quarter plane (eq. 4.21).

Levels are in dB re 1 m²/s², 1 m³ and, for pressure, 20 µPa rms (SPL). The
pseudo-power of eq. 4.21, R²/(ρ₀c₀) ∫ |p|² sin θ dθ, is normalized by
R² p_ref²/(ρ₀c₀), so a pressure the same at every angle gives its own level;
the thesis normalizes it too, without saying how. Its pressure levels stand
about 36 dB above these, at every frequency, for the same volume
displacement - a convention it does not give; its reductions are what to
compare.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import numpy as np

from activeControlBeamPlate.models.activeControl import ControlBeam
from activeControlBeamPlate.models.sideView import SideViewChoice
from activeControlBeamPlate.services import settingsService
from activeControlBeamPlate.services.activeControlService import beamFor, solveControl
from activeControlBeamPlate.services.beamActuationService import termLimits
from activeControlBeamPlate.services.beamResponseService import BeamInputs
from activeControlBeamPlate.services.radiationService import Air, Radiator

logger = logging.getLogger(__name__)
settingsGroup = "beam/sideView"
microphoneDistance = 1.2  # m, R in section 4.5
referencePressure = 20e-6  # Pa rms
angleCount = 91  # θ every degree
positionCount = 201
lowestFrequency = 1.0  # Hz
highestFrequency = 5000.0
# How each thesis beam is held at its left and right ends, for the drawing.
endsOf = {ControlBeam.table32: ("pinned", "pinned"), ControlBeam.table34: ("clamped", "free")}


@dataclass(frozen=True)
class Levels:
    """A level before and after control, in dB; -inf where control leaves nothing."""

    before: float
    after: float

    @property
    def difference(self) -> float:
        """Before minus after: the reduction, negative where control made it worse."""
        return self.before - self.after


@dataclass(frozen=True)
class SideView:
    frequency: float  # Hz
    positions: np.ndarray  # x in m, from -L/2 to L/2
    deflectionBefore: np.ndarray  # m, Re w(x), the primary alone at 1 V
    deflectionAfter: np.ndarray  # m, with the secondary at its optimal voltage
    angles: np.ndarray  # θ in degrees, 0 along the normal to 90 along the beam
    pressureBefore: np.ndarray  # dB SPL at R
    pressureAfter: np.ndarray
    velocity: Levels  # mean square velocity, dB re 1 m²/s²
    volume: Levels  # volume displacement, dB re 1 m³
    pseudoPower: Levels  # normalized pseudo-power, dB
    secondaryVoltage: complex  # V, for 1 V on the primary
    ends: tuple[str, str]  # how the beam is held, left and right
    seconds: float

    def isFinite(self) -> bool:
        return all(np.all(np.isfinite(values)) for values in (
            self.deflectionBefore, self.deflectionAfter, self.pressureBefore,
            self.pressureAfter)) and np.isfinite(self.secondaryVoltage)


def decibels(value: float, reference: float, power: bool) -> float:
    """10 log10 of a power-like value, 20 log10 of an amplitude; -inf for zero."""
    if value <= 0:
        return float("-inf")
    return (10.0 if power else 20.0) * float(np.log10(value / reference))


def soundLevels(pressure: np.ndarray) -> np.ndarray:
    """dB SPL of pressure amplitudes in Pa; a vanishing pressure is a very low level."""
    rms = np.asarray(pressure) / np.sqrt(2.0)
    return 20.0 * np.log10(np.maximum(rms, 1e-300) / referencePressure)


def pseudoPowerLevel(angles: np.ndarray, pressure: np.ndarray) -> float:
    """Eq. 4.21 over θ = 0 to π/2 (radians), normalized: dB of ∫ (p_rms/p_ref)² sin θ dθ."""
    squared = (np.asarray(pressure) / np.sqrt(2.0) / referencePressure) ** 2
    return decibels(float(np.trapezoid(squared * np.sin(angles), angles)), 1.0, power=True)


def computeSideView(choice: ControlBeam, frequency: float, inputs: BeamInputs,
                    air: Air = Air()) -> SideView:
    """Figures 4.17 to 4.22's theoretical results for `choice` at `frequency`."""
    started = time.perf_counter()
    actuation = inputs.actuation
    terms = (actuation.axialTerms, actuation.transverseTerms)
    beam = beamFor(choice)
    primary = beam.drivenBy(beam.primary, *terms)
    secondary = beam.drivenBy(beam.secondary, *terms)
    frequencies = np.array([float(frequency)])
    control = solveControl(primary, secondary, frequencies)
    before, after = control.before[0], control.after[0]

    positions = np.linspace(-primary.length / 2, primary.length / 2, positionCount)
    basis = primary.transverse(positions, 0)  # (Q, points)
    radiator = Radiator(primary, float(frequency), air)
    angles = np.radians(np.linspace(0.0, 90.0, angleCount))
    pressures = [radiator.planePressure(float(frequency), bending, angles, microphoneDistance)
                 for bending in (before, after)]
    velocities = [radiator.meanSquareVelocity(frequencies, bending[None, :])[0]
                  for bending in (before, after)]
    return SideView(
        float(frequency), positions, (before @ basis).real, (after @ basis).real,
        np.degrees(angles), soundLevels(pressures[0]), soundLevels(pressures[1]),
        Levels(*(decibels(value, 1.0, power=True) for value in velocities)),
        Levels(decibels(abs(control.volumeBefore[0]), 1.0, power=False),
               decibels(float(control.volumeAfter[0]), 1.0, power=False)),
        Levels(*(pseudoPowerLevel(angles, pressure) for pressure in pressures)),
        complex(control.voltage[0]), endsOf[choice], time.perf_counter() - started)


def problemsWith(inputs: BeamInputs) -> list[str]:
    """What stops the side view: only the polynomial terms on Actuation are used."""
    problems = []
    for field, name in (("axialTerms", "axial"), ("transverseTerms", "transverse")):
        low, high = termLimits[field]
        if not low <= getattr(inputs.actuation, field) <= high:
            problems.append(f"The number of {name} terms must be from {low} to {high}.")
    return problems


def loadChoice() -> SideViewChoice:
    """The beam and frequency last shown, the defaults where missing or unreadable."""
    settings = settingsService.openSettings()
    default = SideViewChoice()
    beam, frequency = default.beam, default.frequency
    try:
        beam = ControlBeam(str(settings.value(f"{settingsGroup}/beam", default.beam.value)))
    except ValueError:
        logger.warning("Ignoring unknown saved side view beam.")
    try:
        frequency = float(settings.value(f"{settingsGroup}/frequency", default.frequency))
    except (TypeError, ValueError):
        logger.warning("Ignoring unreadable saved side view frequency.")
    if not lowestFrequency <= frequency <= highestFrequency:
        frequency = default.frequency
    return SideViewChoice(beam, frequency)


def saveChoice(choice: SideViewChoice) -> None:
    settingsService.writeValue(f"{settingsGroup}/beam", choice.beam.value)
    settingsService.writeValue(f"{settingsGroup}/frequency", choice.frequency)
