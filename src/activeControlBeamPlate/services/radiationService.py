"""The sound a baffled beam radiates (section 4.2).

The power radiated into the half-space over the beam, eq. 4.6,

    Π = ω⁴ ρ₀ / (8π² c₀) ∫₀^2π ∫₀^π/2 |w̄(k_x, k_y)|² sin θ dθ dφ,

with k_x = k₀ sin θ cos φ, k_y = k₀ sin θ sin φ (eqs. 4.3-4.5) and, for a beam,
the spatial Fourier transform of eq. 4.11,

    w̄(k_x, k_y) = 2 sin(k_y L_y/2)/k_y  Σ_q C_q^tr f̄_q(k_x),  f̄_q = ∫ (2x/L)^q e^{i k_x x} dx.

The thesis evaluates f̄_q by Berry's recurrence (eq. 4.13) and the hemisphere
by NAG's adaptive d01fcf; here f̄_q is Gauss-Legendre quadrature - exact for
the polynomial times the exponential to well below the plotting resolution -
tabulated once over the k_x the band needs and interpolated, and the
hemisphere is a fixed Gauss-Legendre grid in θ and φ. |w̄|² is even under
(k_x, k_y) → (-k_x, -k_y), since w is real, so φ need only cover half a turn.

The radiation efficiency, eq. 4.14, is Π over what a piston of the beam's area
moving at its mean square velocity radiates, ρ₀ c₀ L_x L_y ⟨ẇ²⟩.

The thesis does not say which air it used; air at 20 °C is taken.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from activeControlBeamPlate.services.acpaModel import AcpaModel

thetaPoints = 24  # within 1e-6 of a grid four times as fine, to k₀L_x = 17
phiPoints = 32
# Points on the tabulated k_x axis per radian per metre of span; F̄ varies over ~1/L.
tablePointsPerUnit = 40
chunk = 128  # frequencies worked out at once, to bound memory


@dataclass(frozen=True)
class Air:
    density: float = 1.21  # kg/m³, ρ₀
    soundSpeed: float = 343.0  # m/s, c₀


class Radiator:
    """A beam's radiation, ready to work out for any bending coefficients up to `topFrequency`."""

    def __init__(self, model: AcpaModel, topFrequency: float, air: Air = Air()) -> None:
        self.model = model
        self.air = air
        theta, thetaWeights = np.polynomial.legendre.leggauss(thetaPoints)
        theta = (theta + 1) * np.pi / 4  # [0, π/2]
        thetaWeights = thetaWeights * np.pi / 4
        phi, phiWeights = np.polynomial.legendre.leggauss(phiPoints)
        phi = (phi + 1) * np.pi / 2  # [0, π], doubled by symmetry
        phiWeights = phiWeights * np.pi / 2 * 2
        th, ph = np.meshgrid(theta, phi, indexing="ij")
        self.u = (np.sin(th) * np.cos(ph)).ravel()  # k_x / k₀
        self.v = (np.sin(th) * np.sin(ph)).ravel()  # k_y / k₀
        self.weights = (np.sin(th) * np.outer(thetaWeights, phiWeights)).ravel()
        top = 2 * np.pi * max(topFrequency, 1.0) / air.soundSpeed * 1.001
        count = max(201, int(2 * top * tablePointsPerUnit) | 1)
        self.kTable = np.linspace(-top, top, count)
        self.step = self.kTable[1] - self.kTable[0]
        half = model.length / 2
        nodes, nodeWeights = np.polynomial.legendre.leggauss(model.transverseTerms + 64)
        x = half * nodes
        basis = model.transverse(x, 0) * (half * nodeWeights)  # (Q, points)
        self.fTable = np.exp(1j * np.outer(self.kTable, x)) @ basis.T  # (k, Q): f̄_q(k_x)

    def transform(self, kx: np.ndarray) -> np.ndarray:
        """f̄_q(k_x) for each k_x, by linear interpolation in the table: shape (..., Q)."""
        position = (kx - self.kTable[0]) / self.step
        index = np.clip(np.floor(position).astype(int), 0, self.kTable.size - 2)
        fraction = (position - index)[..., None]
        return self.fTable[index] * (1 - fraction) + self.fTable[index + 1] * fraction

    def power(self, frequencies: np.ndarray, bending: np.ndarray) -> np.ndarray:
        """Π in W at each frequency, eq. 4.6, for bending coefficients C^tr (one row each)."""
        return self.powers(frequencies, [bending])[0]

    def powers(self, frequencies: np.ndarray, bendings: list[np.ndarray]) -> list[np.ndarray]:
        """Π for several sets of bending coefficients at once: the costly part is shared."""
        frequencies = np.asarray(frequencies, dtype=float)
        results = [np.empty(frequencies.size) for _ in bendings]
        width = self.model.width
        for start in range(0, frequencies.size, chunk):
            part = slice(start, start + chunk)
            omega = 2 * np.pi * frequencies[part]
            k0 = omega / self.air.soundSpeed
            kx = k0[:, None] * self.u[None, :]
            ky = k0[:, None] * self.v[None, :]
            # 2 sin(k_y L_y/2) / k_y, its limit L_y at k_y = 0.
            strip = width * np.sinc(ky * width / (2 * np.pi))
            transforms = self.transform(kx)
            scale = omega**4 * self.air.density / (8 * np.pi**2 * self.air.soundSpeed)
            for result, bending in zip(results, bendings, strict=True):
                along = np.einsum("fdq,fq->fd", transforms, bending[part])
                spectrum = np.abs(strip * along) ** 2
                result[part] = scale * (spectrum @ self.weights)
        return results

    def planePressure(self, frequency: float, bending: np.ndarray, angles: np.ndarray,
                      distance: float) -> np.ndarray:
        """|p| in Pa, its amplitude, at `distance` in the plane y = 0, toward x > 0.

        `angles` are θ in radians from the normal z. The far field of eq. 4.6's
        Rayleigh integral: p = ρ₀ ω² w̄(k₀ sin θ, 0) / (2π R), w̄ eq. 4.11 with k_y = 0.
        """
        omega = 2 * np.pi * frequency
        kx = omega / self.air.soundSpeed * np.sin(np.asarray(angles, dtype=float))
        spectrum = self.model.width * (self.transform(kx) @ bending)
        return self.air.density * omega**2 * np.abs(spectrum) / (2 * np.pi * distance)

    def meanSquareVelocity(self, frequencies: np.ndarray, bending: np.ndarray) -> np.ndarray:
        """⟨ẇ²⟩ in m²/s², eq. 2.30: ω²/(2L_x) ∫|w|² dx, averaged over the beam and in time."""
        omega = 2 * np.pi * np.asarray(frequencies, dtype=float)
        model = self.model
        spatial = np.einsum("fi,ij,fj->f", bending.conj(), model.gram, bending).real
        return omega**2 / (2 * model.length) * spatial

    def efficiencyOf(self, power: np.ndarray, meanSquare: np.ndarray) -> np.ndarray:
        """ζ, eq. 4.14, from a power already worked out and its mean square velocity."""
        air, model = self.air, self.model
        return power / (air.density * air.soundSpeed * model.length * model.width * meanSquare)

    def efficiency(self, frequencies: np.ndarray, bending: np.ndarray) -> np.ndarray:
        """ζ, eq. 4.14: Π / (ρ₀ c₀ L_x L_y ⟨ẇ²⟩), with ⟨ẇ²⟩ of eq. 2.30."""
        return self.efficiencyOf(self.power(frequencies, bending),
                                 self.meanSquareVelocity(frequencies, bending))
