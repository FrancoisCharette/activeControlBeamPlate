"""The static model of [KIM et al. 1991]: what Figures 5.2 and 5.3 compare P.A.E.P. against.

A plate simply supported on all four edges, driven by a pair of piezoceramics
whose mass and stiffness are left out: they only bend the plate, through a
line moment around the actuator's edges (section 5.4.1). The moment comes
from a static balance of forces and moments (eq. 5.17, Kim's stress
distribution), and the plate's response is a sum over its own modes,
sin(mπ(2x + L_x)/2L_x)·sin(nπ(2y + L_y)/2L_y), eq. 5.15 (after
[DIMITRIADIS et al. 1991]), with the actuator's edges in γ_m γ_n (eq. 5.16).

Damping enters as the plate's: each ω_mn² is multiplied by 1 + jη, η the
loss factor of the plate's Young's modulus. The edge springs on the
Parameters tab do not enter: the model knows only simply supported edges, so
plateResponseService uses it only when all four are.

The mean square velocity and the volume displacement are eqs. 5.11 and 5.13
applied to eq. 5.15: each mode's sines integrate on their own, so
⟨ẇ²⟩ = ω²/8 Σ|W_mn|², and only modes odd in both m and n displace a volume.
"""

from __future__ import annotations

import numpy as np

from activeControlBeamPlate.models.plateConfiguration import PlateActuator, PlateProperties

millimetre = 1e-3
# Modes in each direction. The response converges as 1/(m n)³ or faster; 40 is
# far past where another mode changes the curves (to 800 Hz, the (4,2) mode).
modeCount = 40


def lineMoment(plate: PlateProperties, actuator: PlateActuator, voltage: float) -> float:
    """Eq. 5.17: the actuator pair's moment per unit length, in N·m/m, for `voltage`."""
    h, t = plate.thickness * millimetre, actuator.thickness * millimetre
    plateModulus, actuatorModulus = plate.youngsModulus.real, actuator.youngsModulus.real
    numerator = (t + h) * actuatorModulus * plateModulus * h**3 * actuator.dzx * voltage
    denominator = (plateModulus * h**3 * (1 - actuator.poissonRatio)
                   + 2 * (1 - plate.poissonRatio) * actuatorModulus * t
                   * (3 * h**2 + 4 * t**2 + 6 * t * h))
    return numerator / denominator


def edgeFactors(order: np.ndarray, centre: float, size: float, span: float) -> np.ndarray:
    """Eq. 5.16: γ_m (or γ_n) for an actuator of `size` centred at `centre`, all in m."""
    return (np.cos(order * np.pi * (2 * centre - size + span) / (2 * span))
            - np.cos(order * np.pi * (2 * centre + size + span) / (2 * span)))


def naturalFrequencies(plate: PlateProperties, count: int = modeCount) -> np.ndarray:
    """ω_mn/2π of the simply supported plate, in Hz, as an m × n table (m, n from 1)."""
    length, width = plate.length * millimetre, plate.width * millimetre
    h = plate.thickness * millimetre
    rigidity = plate.youngsModulus.real * h**3 / (12 * (1 - plate.poissonRatio**2))
    m = np.arange(1, count + 1)[:, None]
    n = np.arange(1, count + 1)[None, :]
    wavenumber = (m * np.pi / length) ** 2 + (n * np.pi / width) ** 2
    return np.sqrt(rigidity / (plate.density * h)) * wavenumber / (2 * np.pi)


def amplitudes(plate: PlateProperties, actuator: PlateActuator, voltage: float,
               frequencies: np.ndarray) -> np.ndarray:
    """Eq. 5.15's W_mn at each frequency: an array of frequencies × m × n, in m."""
    length, width = plate.length * millimetre, plate.width * millimetre
    h = plate.thickness * millimetre
    m = np.arange(1, modeCount + 1)[:, None]
    n = np.arange(1, modeCount + 1)[None, :]
    gammaM = edgeFactors(m, actuator.positionX * millimetre, actuator.length * millimetre,
                         length)
    gammaN = edgeFactors(n, actuator.positionY * millimetre, actuator.width * millimetre,
                         width)
    lossFactor = plate.youngsModulus.imag / plate.youngsModulus.real
    naturalSquared = (2 * np.pi * naturalFrequencies(plate)) ** 2 * (1 + 1j * lossFactor)
    shape = (4 * lineMoment(plate, actuator, voltage) / (plate.density * h * length**2 * width**2)
             * ((m * width) ** 2 + (n * length) ** 2) * gammaM * gammaN / (m * n))
    omegaSquared = (2 * np.pi * np.asarray(frequencies, dtype=float))[:, None, None] ** 2
    return shape / (naturalSquared - omegaSquared)


def response(plate: PlateProperties, actuator: PlateActuator, voltage: float,
             frequencies: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The mean square velocity, in (m/s)², and the volume displacement, complex in m³."""
    length, width = plate.length * millimetre, plate.width * millimetre
    w = amplitudes(plate, actuator, voltage, frequencies)
    omegaSquared = (2 * np.pi * np.asarray(frequencies, dtype=float)) ** 2
    velocity = omegaSquared / 8 * np.sum(np.abs(w) ** 2, axis=(1, 2))
    m = np.arange(1, modeCount + 1)[:, None]
    n = np.arange(1, modeCount + 1)[None, :]
    areas = (length / (m * np.pi) * (1 - np.cos(m * np.pi))
             * width / (n * np.pi) * (1 - np.cos(n * np.pi)))
    return velocity, np.sum(w * areas, axis=(1, 2))
