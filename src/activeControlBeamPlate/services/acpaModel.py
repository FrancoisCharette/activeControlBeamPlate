"""The A.C.P.A. beam model of chapter 2: equation 2.29, solved with polynomials.

The beam of Figure 2.1 - with the actuator bonded on its upper surface, the
sensor on its lower one, and springs at its ends - is described by two
functions: its axial displacement u and its transverse displacement w. The
Rayleigh-Ritz method (section 2.2.6) writes each as a sum of polynomials in
the beam's normalised coordinate 2x/L_x^pt, eqs. 2.26 and 2.27,

    u(x) = sum_{p<P} C_p^ax (2x/L)^p,        w(x) = sum_{q<Q} C_q^tr (2x/L)^q,

and Hamilton's principle turns the energies of section 2.2.5 into the
[P+Q] x [P+Q] linear system of eq. 2.29,

    [ω² M - K] {C^ax; C^tr} = {F^ax; F^tr},

solved here by Gaussian elimination at each frequency, as in the thesis.

Each layer - beam, actuator, sensor, and the second actuator of a symmetric
excitation - is a strip of thickness h whose mid-plane sits a distance d from
the beam's (Figure 2.2: d = +(L_z^pt + L_z^a)/2 for the actuator on top,
-(L_z^pt + L_z^c)/2 for the sensor below). With the Love-Kirchhoff field of
eqs. 2.6-2.7, U = u - (z + d) w', integrating its kinetic and strain energy
through the thickness gives, per unit length and with width L_y,

    kinetic:  ρ L_y/2 [h u̇² - 2 h d u̇ ẇ' + (h d² + h³/12) ẇ'² + h ẇ²]   (2.15-2.17)
    strain:   Y L_y/2 [h u'² - 2 h d u' w'' + (h d² + h³/12) w''²]          (2.18, 2.21, 2.22)

and the actuator's voltage Δφ adds the linear term L_y e_zx Δφ (u' - d w'')
(eq. 2.21), whose derivatives are the force vector. The end springs add
eq. 2.25. The matrices are these energies' second derivatives in the C's;
they are integrated here with Gauss-Legendre quadrature, exact for the
polynomial products involved, which gives the same matrices as the closed
forms of Appendix A.

The beam and the actuator take their Young's modulus as given (the actuator's
short-circuit one, eq. 2.12); the sensor, whose electrodes are open, takes
Ỹ = Y / (1 - d_zx g_zx Y) with g_zx = d_zx / ξ (eq. 2.23). Moduli and spring
stiffnesses are complex, which is the damping.

The transverse mean square velocity, eq. 2.30, is ω²/(2L) ∫|w|² dx, which
with the polynomials of eq. 2.27 is eq. 2.31.

The sensor's voltage, eq. 2.35, is the integral of the strain at its
mid-plane, ε = u' - d w'' with d = -(L_z^pt + L_z^c)/2, over its length,
scaled by e_zx L_z^c / (ξ L_x^c). Its two sums are that integral's two parts:
the axial one, u(x2) - u(x1), and the transverse one, (L_z^pt + L_z^c)/2
[w'(x2) - w'(x1)] - the "integrals of the surface strains" of Figure 2.12.

Lengths come in as the app keeps them, in mm, and are worked in metres.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from activeControlBeamPlate.models.beamActuation import BeamActuation
from activeControlBeamPlate.models.beamGeometry import BeamGeometry
from activeControlBeamPlate.models.beamMaterials import BeamMaterials
from activeControlBeamPlate.models.beamSupports import BeamSupports

# The numbers of terms chapter 2 used for its results (section 2.2.6).
thesisAxialTerms = 6
thesisTransverseTerms = 18
millimetre = 1e-3


@dataclass(frozen=True)
class Layer:
    """One bonded strip: where it lies along x, how thick it is, where its mid-plane is."""

    start: float  # m
    end: float  # m
    thickness: float  # m
    offset: float  # m, its mid-plane above (+) or below (-) the beam's
    density: float  # kg/m³
    modulus: complex  # N/m²
    width: float | None = None  # m; the beam's when None


@dataclass(frozen=True)
class Drive:
    """A piezoceramic element driven by a voltage: where it is and how hard it pushes."""

    start: float  # m
    end: float  # m
    offset: float  # m
    ezx: float  # N/(V·m)
    voltage: complex  # V, amplitude and phase
    width: float | None = None  # m; the beam's when None


def openCircuitModulus(modulus: complex, dzx: float, permittivity: float) -> complex:
    """Ỹ = Y / (1 - d g Y), g = d / ξ: the sensor's modulus with its electrodes open (2.23)."""
    return modulus / (1 - dzx * (dzx / permittivity) * modulus)


class AcpaModel:
    """Eq. 2.29 for one beam, actuator, sensor, supports and drive."""

    def __init__(
        self,
        geometry: BeamGeometry,
        materials: BeamMaterials,
        supports: BeamSupports,
        actuation: BeamActuation,
        axialTerms: int = thesisAxialTerms,
        transverseTerms: int = thesisTransverseTerms,
    ) -> None:
        self.length = geometry.beamLength * millimetre
        layers, drives = self.describe(geometry, materials, actuation)
        self.setUp(self.length, geometry.width * millimetre, layers, drives, supports,
                   axialTerms, transverseTerms)
        self.sensor: Layer | None = self.layers[2]
        # Eq. 2.35's e_zx L_z^c / (ξ L_x^c): volts per metre of integrated strain.
        sensorLength = self.sensor.end - self.sensor.start
        self.sensorScale = (
            materials.sensorEzx * self.sensor.thickness
            / (materials.sensorPermittivity * sensorLength)
            if sensorLength > 0 else 0.0
        )

    @classmethod
    def fromParts(
        cls, length: float, width: float, layers: list[Layer], drives: list[Drive],
        supports: BeamSupports, axialTerms: int = thesisAxialTerms,
        transverseTerms: int = thesisTransverseTerms,
    ) -> AcpaModel:
        """A beam described layer by layer, in metres: two actuators, say, as Table 3.2's.

        The first layer is the beam itself. It has no chapter 2 sensor, so no sensorVoltage.
        """
        model = cls.__new__(cls)
        model.setUp(length, width, layers, drives, supports, axialTerms, transverseTerms)
        model.sensor = None
        model.sensorScale = 0.0
        return model

    def setUp(
        self, length: float, width: float, layers: list[Layer], drives: list[Drive],
        supports: BeamSupports, axialTerms: int, transverseTerms: int,
    ) -> None:
        if axialTerms < 1 or transverseTerms < 2:
            raise ValueError("At least 1 axial and 2 transverse polynomial terms are needed.")
        self.axialTerms = axialTerms
        self.transverseTerms = transverseTerms
        self.length = length
        self.width = width
        self.layers, self.drives = layers, drives
        self.supports = supports
        self.mass, self.stiffness, self.force = self.assemble()
        # ∫ w_q w_q' dx over the beam, for the mean square velocity.
        self.gram = self.integrate(
            lambda x: self.transverse(x, 0), lambda x: self.transverse(x, 0),
            -self.length / 2, self.length / 2,
        )

    # ----------------------------------------------------- the system ----

    def describe(
        self, geometry: BeamGeometry, materials: BeamMaterials, actuation: BeamActuation
    ) -> tuple[list[Layer], list[Drive]]:
        mm = millimetre
        beamThickness = geometry.beamThickness * mm
        actuatorStart = (geometry.actuatorPosition - geometry.actuatorLength / 2) * mm
        actuatorEnd = (geometry.actuatorPosition + geometry.actuatorLength / 2) * mm
        actuatorThickness = geometry.actuatorThickness * mm
        actuatorOffset = (beamThickness + actuatorThickness) / 2
        sensorThickness = geometry.sensorThickness * mm
        layers = [
            Layer(-self.length / 2, self.length / 2, beamThickness, 0.0,
                  materials.beamDensity, complex(materials.beamYoungsModulus)),
            Layer(actuatorStart, actuatorEnd, actuatorThickness, actuatorOffset,
                  materials.actuatorDensity, complex(materials.actuatorYoungsModulus)),
            Layer((geometry.sensorPosition - geometry.sensorLength / 2) * mm,
                  (geometry.sensorPosition + geometry.sensorLength / 2) * mm,
                  sensorThickness, -(beamThickness + sensorThickness) / 2,
                  materials.sensorDensity,
                  openCircuitModulus(complex(materials.sensorYoungsModulus),
                                     materials.sensorDzx, materials.sensorPermittivity)),
        ]
        voltage = actuation.voltageAmplitude * np.exp(1j * np.radians(actuation.voltagePhase))
        drives = [Drive(actuatorStart, actuatorEnd, actuatorOffset, materials.actuatorEzx,
                        complex(voltage))]
        shift = actuation.excitation.lowerPhaseShift
        if shift is not None:
            # The identical element facing the actuator on the lower surface.
            layers.append(replace(layers[1], offset=-actuatorOffset))
            drives.append(Drive(actuatorStart, actuatorEnd, -actuatorOffset,
                                materials.actuatorEzx,
                                complex(voltage * np.exp(1j * np.radians(shift)))))
        return layers, drives

    def axial(self, x: np.ndarray, derivative: int) -> np.ndarray:
        """The axial trial functions (2x/L)^p, or a derivative in x: shape (P, len(x))."""
        return self.powers(x, self.axialTerms, derivative)

    def transverse(self, x: np.ndarray, derivative: int) -> np.ndarray:
        """The transverse trial functions (2x/L)^q, or a derivative in x: shape (Q, len(x))."""
        return self.powers(x, self.transverseTerms, derivative)

    def powers(self, x: np.ndarray, count: int, derivative: int) -> np.ndarray:
        xi = 2 * np.asarray(x, dtype=float) / self.length
        scale = (2 / self.length) ** derivative
        rows = []
        for n in range(count):
            if n < derivative:
                rows.append(np.zeros_like(xi))
                continue
            factor = np.prod(np.arange(n - derivative + 1, n + 1), dtype=float)
            rows.append(factor * scale * xi ** (n - derivative))
        return np.array(rows)

    def integrate(self, left, right, start: float, end: float) -> np.ndarray:
        """∫ left_i(x) right_j(x) dx over [start, end]: exact for the polynomials used."""
        points = self.axialTerms + self.transverseTerms + 4
        nodes, weights = np.polynomial.legendre.leggauss(points)
        x = (start + end) / 2 + (end - start) / 2 * nodes
        w = weights * (end - start) / 2
        return (left(x) * w) @ right(x).T

    def assemble(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        P, Q = self.axialTerms, self.transverseTerms
        mass = np.zeros((P + Q, P + Q), dtype=complex)
        stiffness = np.zeros((P + Q, P + Q), dtype=complex)
        ax, tr = slice(0, P), slice(P, P + Q)
        for layer in self.layers:
            if layer.end <= layer.start:
                continue
            h, d = layer.thickness, layer.offset
            bending = h * d * d + h**3 / 12  # second moment of the strip about the beam's axis

            def integral(left, right, layer=layer):
                return self.integrate(left, right, layer.start, layer.end)

            u, u1 = (lambda x: self.axial(x, 0)), (lambda x: self.axial(x, 1))
            w, w1, w2 = ((lambda x, k=k: self.transverse(x, k)) for k in range(3))
            breadth = self.width if layer.width is None else layer.width
            density = layer.density * breadth
            mass[ax, ax] += density * h * integral(u, u)
            coupling = -density * h * d * integral(u, w1)
            mass[ax, tr] += coupling
            mass[tr, ax] += coupling.T
            mass[tr, tr] += density * (bending * integral(w1, w1) + h * integral(w, w))
            modulus = layer.modulus * breadth
            stiffness[ax, ax] += modulus * h * integral(u1, u1)
            coupling = -modulus * h * d * integral(u1, w2)
            stiffness[ax, tr] += coupling
            stiffness[tr, ax] += coupling.T
            stiffness[tr, tr] += modulus * bending * integral(w2, w2)
        stiffness += self.springs()
        force = np.zeros(P + Q, dtype=complex)
        for drive in self.drives:
            ends = np.array([drive.start, drive.end])
            breadth = self.width if drive.width is None else drive.width
            push = breadth * drive.ezx * drive.voltage
            force[ax] += push * (self.axial(ends, 0) @ np.array([-1.0, 1.0]))
            slopes = self.transverse(ends, 1) @ np.array([-1.0, 1.0])
            force[tr] += -push * drive.offset * slopes
        return mass, stiffness, force

    def springs(self) -> np.ndarray:
        """Eq. 2.25: K_V on w, K_H on u, K_T on dw/dx, at x = -L/2 (1) and +L/2 (2)."""
        P, Q = self.axialTerms, self.transverseTerms
        matrix = np.zeros((P + Q, P + Q), dtype=complex)
        ax, tr = slice(0, P), slice(P, P + Q)
        s = self.supports
        for x, transverse, axial, rotational in (
            (-self.length / 2, s.transverseLeft, s.axialLeft, s.rotationalLeft),
            (self.length / 2, s.transverseRight, s.axialRight, s.rotationalRight),
        ):
            at = np.array([x])
            u = self.axial(at, 0)[:, 0]
            w, slope = self.transverse(at, 0)[:, 0], self.transverse(at, 1)[:, 0]
            matrix[ax, ax] += complex(axial) * np.outer(u, u)
            matrix[tr, tr] += complex(transverse) * np.outer(w, w)
            matrix[tr, tr] += complex(rotational) * np.outer(slope, slope)
        return matrix

    # ------------------------------------------------------ the answers ----

    def coefficients(self, frequencies: np.ndarray) -> np.ndarray:
        """{C^ax; C^tr} at each frequency in Hz: shape (len(frequencies), P+Q)."""
        omegas = 2 * np.pi * np.asarray(frequencies, dtype=float)
        systems = omegas[:, None, None] ** 2 * self.mass[None] - self.stiffness[None]
        forces = np.broadcast_to(self.force, (len(omegas), len(self.force)))
        # Gaussian elimination at every frequency at once (LU, as LAPACK does it).
        return np.linalg.solve(systems, forces[..., None])[..., 0]

    def meanSquareVelocity(self, frequencies: np.ndarray) -> np.ndarray:
        """⟨ẇ²⟩ in (m/s)² at each frequency in Hz, eq. 2.30 (eq. 2.31)."""
        frequencies = np.asarray(frequencies, dtype=float)
        transverse = self.coefficients(frequencies)[:, self.axialTerms:]
        omegas = 2 * np.pi * frequencies
        spatial = np.einsum("fi,ij,fj->f", transverse.conj(), self.gram, transverse).real
        return omegas**2 / (2 * self.length) * spatial

    def sensorVoltage(self, frequencies: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Eq. 2.35's two parts of Δφ^c in V at each frequency in Hz: (axial, transverse).

        Complex, as the coefficients are; the sensor's voltage is their sum.
        """
        coefficients = self.coefficients(np.asarray(frequencies, dtype=float))
        P = self.axialTerms
        ends = np.array([self.sensor.start, self.sensor.end])
        across = np.array([-1.0, 1.0])
        # u(x2) - u(x1), and the slope's change w'(x2) - w'(x1), for each trial function.
        stretch = self.axial(ends, 0) @ across
        turn = self.transverse(ends, 1) @ across
        axial = coefficients[:, :P] @ stretch
        transverse = -self.sensor.offset * (coefficients[:, P:] @ turn)
        return self.sensorScale * axial, self.sensorScale * transverse

    def transverseModes(self) -> tuple[np.ndarray, np.ndarray, int]:
        """The beam's bending modes, as chapter 3 writes them (eqs. 3.4-3.6).

        Returns their undamped natural frequencies in Hz, ascending; their
        coefficients B̂_{q,n}, one column per mode, normalised so ∫ Ψ̂_n² dx = 1
        over the beam (eq. 3.5) and signed so each mode's volume displacement,
        ∫ Ψ̂_n dx, is positive (or, for a mode with none, its slope at x = -L/2);
        and how many rigid-body bending motions were left out.

        The eigenproblem K v = ω² M v is solved through the Cholesky
        decomposition of M, as the thesis did. A mode counts as bending when
        most of its kinetic energy is transverse - the asymmetric layers couple
        the axial motion in - and as rigid when its frequency is under 0.5 Hz.
        """
        mass, stiffness = self.mass.real, self.stiffness.real
        lower = np.linalg.cholesky(mass)
        inverse = np.linalg.inv(lower)
        reduced = inverse @ stiffness @ inverse.T
        eigenvalues, vectors = np.linalg.eigh((reduced + reduced.T) / 2)
        vectors = inverse.T @ vectors
        P = self.axialTerms
        transverse = vectors[P:, :]
        share = (np.einsum("in,ij,jn->n", transverse, mass[P:, P:], transverse)
                 / np.einsum("in,ij,jn->n", vectors, mass, vectors))
        bending = share > 0.5
        rigid = bending & (eigenvalues <= (2 * np.pi * 0.5) ** 2)
        keep = bending & ~rigid
        coefficients = transverse[:, keep]
        coefficients = coefficients / np.sqrt(
            np.einsum("in,ij,jn->n", coefficients, self.gram, coefficients))
        ends = np.array([-self.length / 2, self.length / 2])
        volume = self.transverseIntegral() @ coefficients
        slope = (self.transverse(ends[:1], 1)[:, 0]) @ coefficients
        scale = np.max(np.abs(volume)) if volume.size else 1.0
        sign = np.where(np.abs(volume) > 1e-9 * scale, np.sign(volume), np.sign(slope))
        sign[sign == 0] = 1.0
        frequencies = np.sqrt(eigenvalues[keep]) / (2 * np.pi)
        return frequencies, coefficients * sign, int(rigid.sum())

    def transverseIntegral(self) -> np.ndarray:
        """∫ (2x/L)^q dx over the beam, for each transverse trial function."""
        return self.integrate(
            lambda x: self.transverse(x, 0), lambda x: np.ones((1, x.size)),
            -self.length / 2, self.length / 2,
        )[:, 0]

    def naturalFrequencies(self) -> np.ndarray:
        """The undamped natural frequencies in Hz, rigid-body motions left out, ascending."""
        eigenvalues = np.linalg.eigvals(np.linalg.solve(self.mass.real, self.stiffness.real))
        eigenvalues = np.sort(eigenvalues.real)
        omegas = np.sqrt(eigenvalues[eigenvalues > (2 * np.pi * 0.5) ** 2])
        return omegas / (2 * np.pi)
