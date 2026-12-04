"""The P.A.E.P. model of chapter 5: a plate driven by piezoelectric actuators, by Rayleigh-Ritz.

The plate is thin, in pure bending, and held along each edge by distributed
line springs, transverse and rotational ([BERRY 1991]); each actuator is a
pair of identical piezoceramics facing each other on the two faces, driven
180° apart. Their mass and stiffness are added to the plate's, so the model
sees how they change its modes - the point of the comparison in Figures 5.2
and 5.3.

The transverse displacement is a sum of polynomials in ξ = 2x/L_x and
η = 2y/L_y (eq. 5.9). The thesis writes them as powers ξ^p η^q; Legendre
polynomials P_p(ξ) P_q(η) span exactly the same functions and keep the
matrices well conditioned, so they are used here. Every integral then splits
into one along x and one along y, each worked out exactly by Gauss-Legendre
quadrature over the plate or over an actuator.

Energies, in SI units, for a plate of thickness h and an actuator element of
thickness t (both full thicknesses, as Table 5.1 gives them):

- plate: kinetic ½ρh∫ẇ², strain ½D∫[w_xx² + w_yy² + 2ν w_xx w_yy +
  2(1-ν) w_xy²] with D = Y h³ / 12(1-ν²), Y complex (the damping);
- edges: ½∮[k_T w² + k_R (∂w/∂n)²] along each edge, per metre of edge;
- actuator pair: kinetic ½·2ρ_a t∫ẇ² over it, and the same bending energy
  with D_a = Y_a/(1-ν_a²) · (t/2)·((h + t)² + t²/3) - the pair's ∫z² dz,
  from h/2 to h/2 + t on each face;
- voltage Δφ across each element: the work e_zx Δφ (h + t)∫(w_xx + w_yy)
  over the actuator.

These are equations B.1 to B.3 of appendix B; B.1 and B.3 read with full
thicknesses as written. Equation 5.10 follows: (K - ω²M) C = F.

It is solved once for the modes, M⁻¹K = V Λ V⁻¹ - complex, as the damping
is - and then at every frequency at the cost of a division:
C(ω) = V (Λ - ω²)⁻¹ V⁻¹ M⁻¹F. The mean square velocity is eq. 5.12,
ω²/8 · C^H G C with G the Gram matrix of the polynomials, and the volume
displacement eq. 5.14, the integral of w over the plate.

With Table 5.1's plate, simply supported (plateEdgeConditions), and 12 × 12
terms, the first natural frequency comes 1.1 % below the P.A.E.P. column of
Table 5.2 and the next eleven within 0.5 %; 16 × 16 moves none of them by
more than 0.15 Hz.
"""

from __future__ import annotations

import numpy as np
from numpy.polynomial import legendre

from activeControlBeamPlate.models.plateConfiguration import PlateActuator, PlateConfiguration

millimetre = 1e-3
edges = ("edgeXNegative", "edgeXPositive", "edgeYNegative", "edgeYPositive")


def legendreValues(count: int, points: np.ndarray, derivative: int = 0) -> np.ndarray:
    """Row i: the derivative of P_i(ξ) at each point."""
    rows = []
    for index in range(count):
        coefficients = np.zeros(count)
        coefficients[index] = 1.0
        if derivative:
            coefficients = legendre.legder(coefficients, derivative)
        rows.append(legendre.legval(points, coefficients))
    return np.array(rows)


class Axis:
    """The polynomials along one side of the plate, and their integrals over any stretch."""

    def __init__(self, count: int, length: float) -> None:
        self.count = count
        self.length = length  # m
        self.scale = 2.0 / length  # dξ/dx
        self.nodes, self.weights = legendre.leggauss(count + 2)

    def stretch(self, low: float, high: float) -> tuple[np.ndarray, np.ndarray]:
        """Quadrature points and weights for low ≤ ξ ≤ high."""
        half = (high - low) / 2
        return half * self.nodes + (high + low) / 2, half * self.weights

    def products(self, first: int, second: int, low: float = -1.0, high: float = 1.0
                 ) -> np.ndarray:
        """∫ d^first P_i/dx^first · d^second P_j/dx^second dx over the stretch, in m."""
        points, weights = self.stretch(low, high)
        a = legendreValues(self.count, points, first) * self.scale**first
        b = legendreValues(self.count, points, second) * self.scale**second
        return (a * weights) @ b.T / self.scale

    def integrals(self, derivative: int = 0, low: float = -1.0, high: float = 1.0
                  ) -> np.ndarray:
        """∫ d^derivative P_i/dx^derivative dx over the stretch, in m."""
        points, weights = self.stretch(low, high)
        values = legendreValues(self.count, points, derivative) * self.scale**derivative
        return values @ weights / self.scale

    def at(self, end: float, derivative: int = 0) -> np.ndarray:
        values = legendreValues(self.count, np.array([end]), derivative)[:, 0]
        return values * self.scale**derivative

    def span(self, centre: float, size: float) -> tuple[float, float]:
        """An actuator's stretch, in ξ, from its centre and size in m."""
        return (2 * centre - size) / self.length, (2 * centre + size) / self.length


def bendingStiffness(xAxis: Axis, yAxis: Axis, rigidity: complex, ratio: float,
                     xStretch: tuple[float, float] = (-1.0, 1.0),
                     yStretch: tuple[float, float] = (-1.0, 1.0)) -> np.ndarray:
    """∫ D [w_xx² + w_yy² + 2ν w_xx w_yy + 2(1-ν) w_xy²] over a rectangle, as a matrix."""
    a = {pair: xAxis.products(*pair, *xStretch) for pair in ((0, 0), (2, 2), (2, 0), (0, 2),
                                                               (1, 1))}
    b = {pair: yAxis.products(*pair, *yStretch) for pair in ((0, 0), (2, 2), (2, 0), (0, 2),
                                                               (1, 1))}
    matrix = (np.kron(a[2, 2], b[0, 0]) + np.kron(a[0, 0], b[2, 2])
              + ratio * (np.kron(a[2, 0], b[0, 2]) + np.kron(a[0, 2], b[2, 0]))
              + 2 * (1 - ratio) * np.kron(a[1, 1], b[1, 1]))
    return rigidity * matrix


class PaepModel:
    """Equation 5.10 for a configuration, assembled once for any actuator and frequencies."""

    def __init__(self, configuration: PlateConfiguration, xTerms: int, yTerms: int,
                 withActuators: bool = True) -> None:
        """Without actuators (`withActuators` False), the bare plate on its edges."""
        plate = configuration.plate
        self.configuration = configuration
        self.thickness = plate.thickness * millimetre
        self.xAxis = Axis(xTerms, plate.length * millimetre)
        self.yAxis = Axis(yTerms, plate.width * millimetre)
        rigidity = plate.youngsModulus * self.thickness**3 / (12 * (1 - plate.poissonRatio**2))
        self.stiffness = bendingStiffness(self.xAxis, self.yAxis, rigidity, plate.poissonRatio)
        self.stiffness = self.stiffness + self.edgeStiffness()
        self.gram = np.kron(self.xAxis.products(0, 0), self.yAxis.products(0, 0))
        self.mass = plate.density * self.thickness * self.gram
        if withActuators:
            for actuator in (configuration.primaryActuator, configuration.secondaryActuator):
                self.addActuator(actuator)
        self.volume = np.kron(self.xAxis.integrals(), self.yAxis.integrals())
        self.modes()

    def edgeStiffness(self) -> np.ndarray:
        supports = self.configuration.supports
        x, y = self.xAxis, self.yAxis
        matrix = np.zeros((x.count * y.count,) * 2, dtype=complex)
        for edge in edges:
            support = getattr(supports, edge)
            end = 1.0 if edge.endswith("Positive") else -1.0
            if edge.startswith("edgeX"):
                value, slope, along = x.at(end), x.at(end, 1), y.products(0, 0)
                matrix += np.kron(support.transverse * np.outer(value, value)
                                  + support.rotational * np.outer(slope, slope), along)
            else:
                value, slope, along = y.at(end), y.at(end, 1), x.products(0, 0)
                matrix += np.kron(along, support.transverse * np.outer(value, value)
                                  + support.rotational * np.outer(slope, slope))
        return matrix

    def stretches(self, actuator: PlateActuator) -> tuple[tuple[float, float], ...]:
        return (self.xAxis.span(actuator.positionX * millimetre, actuator.length * millimetre),
                self.yAxis.span(actuator.positionY * millimetre, actuator.width * millimetre))

    def addActuator(self, actuator: PlateActuator) -> None:
        """B.1 and B.2: the pair's mass and bending stiffness, over the area it covers."""
        xStretch, yStretch = self.stretches(actuator)
        t, h = actuator.thickness * millimetre, self.thickness
        moment = t / 2 * ((h + t) ** 2 + t**2 / 3)
        rigidity = actuator.youngsModulus / (1 - actuator.poissonRatio**2) * moment
        self.stiffness = self.stiffness + bendingStiffness(
            self.xAxis, self.yAxis, rigidity, actuator.poissonRatio, xStretch, yStretch)
        self.mass = self.mass + 2 * actuator.density * t * np.kron(
            self.xAxis.products(0, 0, *xStretch), self.yAxis.products(0, 0, *yStretch))

    def force(self, actuator: PlateActuator, voltage: float) -> np.ndarray:
        """B.3: the generalized force of `voltage` across each element of the pair."""
        (xLow, xHigh), (yLow, yHigh) = self.stretches(actuator)
        x, y = self.xAxis, self.yAxis
        curvature = (np.kron(x.integrals(2, xLow, xHigh), y.integrals(0, yLow, yHigh))
                     + np.kron(x.integrals(0, xLow, xHigh), y.integrals(2, yLow, yHigh)))
        lever = self.thickness + actuator.thickness * millimetre
        return actuator.ezx * voltage * lever * curvature

    def modes(self) -> None:
        """M⁻¹K = V Λ V⁻¹, once: every frequency then costs a division."""
        dynamic = np.linalg.solve(self.mass, self.stiffness)
        self.eigenvalues, self.vectors = np.linalg.eig(dynamic)
        self.inverseVectors = np.linalg.inv(self.vectors)

    def naturalFrequencies(self) -> np.ndarray:
        """The undamped natural frequencies, in Hz, lowest first."""
        undamped = np.linalg.eigvals(np.linalg.solve(self.mass, self.stiffness.real))
        return np.sort(np.sqrt(np.abs(undamped.real))) / (2 * np.pi)

    def coefficients(self, frequencies: np.ndarray, force: np.ndarray) -> np.ndarray:
        """C at each frequency, one column per frequency."""
        modal = self.inverseVectors @ np.linalg.solve(self.mass, force)
        omegaSquared = (2 * np.pi * np.asarray(frequencies, dtype=float)) ** 2
        return self.vectors @ (modal[:, None] / (self.eigenvalues[:, None] - omegaSquared))

    def meanSquareVelocity(self, frequencies: np.ndarray, coefficients: np.ndarray
                           ) -> np.ndarray:
        """Eq. 5.12: ω²/(2 L_x L_y) ∫|w|², in (m/s)²."""
        omegaSquared = (2 * np.pi * np.asarray(frequencies, dtype=float)) ** 2
        energy = np.einsum("if,ij,jf->f", coefficients.conj(), self.gram, coefficients).real
        area = self.xAxis.length * self.yAxis.length
        return omegaSquared * energy / (2 * area)

    def volumeDisplacement(self, coefficients: np.ndarray) -> np.ndarray:
        """Eq. 5.14: ∫w over the plate, complex, in m³."""
        return self.volume @ coefficients
