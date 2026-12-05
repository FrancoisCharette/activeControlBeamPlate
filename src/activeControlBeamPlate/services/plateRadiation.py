"""The sound a baffled plate radiates (section 7.2).

The power radiated into the half-space over the plate, as eq. 4.6 gives it
for the beam,

    Π = ω⁴ ρ₀ / (8π² c₀) ∫₀^2π ∫₀^π/2 |w̄(k_x, k_y)|² sin θ dθ dφ,

with k_x = k₀ sin θ cos φ and k_y = k₀ sin θ sin φ, w̄ the spatial Fourier
transform of the displacement. For the P.A.E.P. model's polynomials
P_p(ξ)P_q(η) it splits into one transform along x and one along y,

    w̄ = Σ_pq C_pq X_p(k_x) Y_q(k_y),  X_p(k_x) = ∫ P_p(2x/L_x) e^{i k_x x} dx,

each worked out by Gauss-Legendre quadrature once, on a fine table of k
from -k₀ to k₀ at the top frequency, and interpolated in it - as for the beam
(radiationService). The hemisphere is a fixed Gauss-Legendre grid in θ and φ
over the whole turn: the damped plate's w is complex, so |w̄|² is not even in
(k_x, k_y).

The thesis instead uses [BERRY 1991]'s expansion of eq. 7.1, a Taylor series
in k₀ of I = 12 terms; at the frequencies of Figures 7.1 and 7.2 the two
agree, and the integral needs no truncation at higher k₀L_x.

The radiation efficiency is Π over what a piston of the plate's area moving at
its mean square velocity radiates, ρ₀ c₀ L_x L_y ⟨ẇ²⟩ (eq. 4.14); ⟨ẇ²⟩ is
eq. 5.12. As for the beam, air at 20 °C is taken.
"""

from __future__ import annotations

import numpy as np
from numpy.polynomial import legendre

from activeControlBeamPlate.services.paepModel import Axis, PaepModel, legendreValues
from activeControlBeamPlate.services.radiationService import Air

thetaPoints = 24  # within 1e-6 of a grid twice as fine, to k₀L_x = 10
phiPoints = 48  # the whole turn
# Gauss points along each side beyond the polynomials' degree: the exponential's
# k₀L/2 stays below ~10 rad at the frequencies drawn.
extraPoints = 32
# The table's step, as a phase across half a side: linear interpolation in it is then
# within ~1e-6 of each transform.
tableStep = 2e-3
chunk = 64  # frequencies worked out at once, to bound memory


class PlateRadiator:
    """A plate's radiation, ready to work out for any coefficients up to `topFrequency`."""

    def __init__(self, model: PaepModel, topFrequency: float, air: Air = Air()) -> None:
        self.model = model
        self.air = air
        theta, thetaWeights = legendre.leggauss(thetaPoints)
        theta = (theta + 1) * np.pi / 4  # [0, π/2]
        thetaWeights = thetaWeights * np.pi / 4
        phi, phiWeights = legendre.leggauss(phiPoints)
        phi = (phi + 1) * np.pi  # [0, 2π]
        phiWeights = phiWeights * np.pi
        th, ph = np.meshgrid(theta, phi, indexing="ij")
        self.u = (np.sin(th) * np.cos(ph)).ravel()  # k_x / k₀
        self.v = (np.sin(th) * np.sin(ph)).ravel()  # k_y / k₀
        self.weights = (np.sin(th) * np.outer(thetaWeights, phiWeights)).ravel()
        top = 2 * np.pi * max(topFrequency, 1.0) / air.soundSpeed * 1.001
        self.xTable = SideTransform(model.xAxis, top)
        self.yTable = SideTransform(model.yAxis, top)

    def power(self, frequencies: np.ndarray, coefficients: np.ndarray) -> np.ndarray:
        """Π in W at each frequency, for coefficients C with one column per frequency."""
        return self.powers(frequencies, [coefficients])[0]

    def powers(self, frequencies: np.ndarray, coefficientSets: list[np.ndarray]
               ) -> list[np.ndarray]:
        """Π for several sets of coefficients at once: the transforms are shared."""
        frequencies = np.asarray(frequencies, dtype=float)
        results = [np.empty(frequencies.size) for _ in coefficientSets]
        air, model = self.air, self.model
        shape = (model.xAxis.count, model.yAxis.count, -1)
        for start in range(0, frequencies.size, chunk):
            part = slice(start, start + chunk)
            omega = 2 * np.pi * frequencies[part]
            k0 = omega / air.soundSpeed
            x = self.xTable.at(k0[:, None] * self.u[None, :])  # (f, d, P)
            y = self.yTable.at(k0[:, None] * self.v[None, :])  # (f, d, Q)
            scale = omega**4 * air.density / (8 * np.pi**2 * air.soundSpeed)
            for result, coefficients in zip(results, coefficientSets, strict=True):
                grid = coefficients[:, part].reshape(shape).transpose(2, 0, 1)  # (f, P, Q)
                spectrum = ((x @ grid) * y).sum(axis=2)  # Σ_pq X_p C_pq Y_q
                result[part] = scale * (np.abs(spectrum) ** 2 @ self.weights)
        return results

    def planePressure(self, frequency: float, coefficients: np.ndarray, angles: np.ndarray,
                      distance: float) -> np.ndarray:
        """|p| in Pa, its amplitude, at `distance` in the plane x = 0 through the middle.

        `angles` are θ in radians from the normal z, toward y > 0. The far field of
        the Rayleigh integral: p = ρ₀ ω² w̄(0, k₀ sin θ) / (2π R), as for the beam.
        """
        omega = 2 * np.pi * frequency
        ky = omega / self.air.soundSpeed * np.sin(np.asarray(angles, dtype=float))
        model = self.model
        grid = np.asarray(coefficients).reshape(model.xAxis.count, model.yAxis.count)
        spectrum = self.yTable.at(ky) @ (self.xTable.at(np.zeros(1))[0] @ grid)
        return self.air.density * omega**2 * np.abs(spectrum) / (2 * np.pi * distance)

    def efficiencyOf(self, power: np.ndarray, meanSquare: np.ndarray) -> np.ndarray:
        """σ, eq. 4.14 for the plate: Π / (ρ₀ c₀ L_x L_y ⟨ẇ²⟩)."""
        air, model = self.air, self.model
        area = model.xAxis.length * model.yAxis.length
        return power / (air.density * air.soundSpeed * area * meanSquare)

    def efficiency(self, frequencies: np.ndarray, coefficients: np.ndarray) -> np.ndarray:
        """σ for coefficients C, with ⟨ẇ²⟩ of eq. 5.12."""
        return self.efficiencyOf(self.power(frequencies, coefficients),
                                 self.model.meanSquareVelocity(frequencies, coefficients))


class SideTransform:
    """X_p(k) = ∫ P_p(2x/L) e^{ikx} dx along one side, tabulated for -top ≤ k ≤ top."""

    def __init__(self, axis: Axis, top: float) -> None:
        half = axis.length / 2
        nodes, weights = legendre.leggauss(axis.count + extraPoints)
        basis = legendreValues(axis.count, nodes) * (half * weights)  # (P, points)
        count = max(201, int(2 * top * half / tableStep) | 1)
        self.k = np.linspace(-top, top, count)
        self.step = self.k[1] - self.k[0]
        self.table = np.exp(1j * np.outer(self.k, half * nodes)) @ basis.T  # (k, P)

    def at(self, k: np.ndarray) -> np.ndarray:
        """X_p at each k, by linear interpolation in the table: shape (..., P)."""
        position = (k - self.k[0]) / self.step
        index = np.clip(np.floor(position).astype(int), 0, self.k.size - 2)
        fraction = (position - index)[..., None]
        return self.table[index] * (1 - fraction) + self.table[index + 1] * fraction
