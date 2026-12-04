"""Two PVDF strips shaped into a volume displacement sensor for a plate (sections 6.2 and 6.3).

The thesis takes the plate's mode shapes from a modal analysis of the real
plate; this app has no measurements, so it takes them from the P.A.E.P.
model (paepModel), undamped, as Legendre polynomials rather than eq. 6.2's
fitted powers - the same functions, so eqs. 6.7 to 6.22 apply unchanged.

The design (eq. 6.22): each strip's charge is the integral of the strains
under it (eq. 6.10); for a strip narrow beside its distance from the edge
(eq. 6.14) it is its width 2μF̂ times the curvature along its axis, so it is
linear in the shape coefficients α_r and β_s. Asking that the two strips'
charges add up to the volume displacement of each of the first I modes,
I = R + S, gives a square system; its solution is the same at every frequency.

Equation 6.22 fixes the shapes, not their size: equating a charge to a volume
leaves a constant free. The shapes are scaled so the larger of |F̂(x)| and
|F̂(y)| reaches 1, the strips are then 2μ wide at their widest, and the signal
is given in the volume it stands for - the charge times that constant - so it
lies on the volume displacement where the sensor works.

The check (eqs. 6.13 and 6.18): each strip's charge is worked out again
without the approximation, integrating the strains across the strip's real
width at every point along it, and summed over every mode - the thesis's
"calculated signal". Where it follows the volume displacement the sensor
works; Figure 6.4 is a case where it does not.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.polynomial import legendre

from activeControlBeamPlate.models.plateVolumeSensor import PlateVolumeSensor, PvdfFilm
from activeControlBeamPlate.services.paepModel import PaepModel, legendreValues

millimetre = 1e-3
# Gauss points along each strip and across it. Along: the strip's shape times
# a curvature of 12 terms is a polynomial of degree ~20; across: of ~11.
alongPoints = 48
acrossPoints = 16
# Equation 6.22 is solved only when it is better conditioned than this: past
# it, the shapes are made of a difference of near-equal numbers.
worstCondition = 1e12


@dataclass(frozen=True)
class StripDesign:
    xShape: np.ndarray  # α_r of F̂(x), in powers of x/L_x, scaled so max |F̂| is 1
    yShape: np.ndarray  # β_s of F̂(y), in powers of y/L_y
    signalPerCharge: float  # the volume, m³, one coulomb of the strips stands for
    modeFrequencies: np.ndarray  # Hz, undamped, of the I modes designed for


def realModes(model: PaepModel, count: int) -> tuple[np.ndarray, np.ndarray]:
    """The `count` lowest undamped modes: frequencies in Hz, and coefficients as columns."""
    lower = np.linalg.cholesky(model.mass.real)
    inverse = np.linalg.inv(lower)
    values, vectors = np.linalg.eigh(inverse @ model.stiffness.real @ inverse.T)
    modes = inverse.T @ vectors[:, :count]
    return np.sqrt(np.abs(values[:count])) / (2 * np.pi), modes


class StripGeometry:
    """Where the strips lie on a plate, and the curvature each one integrates."""

    def __init__(self, model: PaepModel, sensor: PlateVolumeSensor, film: PvdfFilm) -> None:
        self.model, self.sensor, self.film = model, sensor, film
        x, y = model.xAxis, model.yAxis
        self.lead = -(model.thickness + film.thickness * millimetre) / 2  # eq. 6.10
        # ξ and η of each strip's axis, from the corner positions of chapter 6.
        self.xAxisEta = 2 * sensor.yCentre * millimetre / y.length - 1
        self.yAxisXi = 2 * sensor.xCentre * millimetre / x.length - 1
        nodes, weights = legendre.leggauss(alongPoints)
        self.along = (nodes + 1) / 2  # x/L_x or y/L_y at each point along a strip
        self.xWeights = weights * x.length / 2
        self.yWeights = weights * y.length / 2
        self.nodes = nodes

    def curvature(self, alongX: bool, at: float, points: np.ndarray, width: np.ndarray | None
                  ) -> np.ndarray:
        """e_along ∂²w/∂s² + e_across ∂²w/∂n² for each polynomial, at each point along a strip.

        Along x (alongX) the strip runs in x at η = `at`; along y, in y at ξ = `at`.
        With `width`, a half-width in m at each point, the curvature is integrated
        across the strip (eq. 6.13 or 6.18); without, taken on its axis (eq. 6.14).
        Rows: the polynomials, P_p(ξ)P_q(η) in PaepModel's order; columns: the points.
        """
        film, model = self.film, self.model
        alongAxis, acrossAxis = (model.xAxis, model.yAxis) if alongX else (model.yAxis,
                                                                            model.xAxis)
        alongValues = legendreValues(alongAxis.count, points)
        alongSecond = legendreValues(alongAxis.count, points, 2) * alongAxis.scale**2
        if width is None:
            across = legendreValues(acrossAxis.count, np.array([at]))
            acrossSecond = legendreValues(acrossAxis.count, np.array([at]), 2)
            across = np.repeat(across, points.size, axis=1)
            acrossSecond = np.repeat(acrossSecond, points.size, axis=1) * acrossAxis.scale**2
        else:
            across, acrossSecond = self.acrossIntegrals(acrossAxis, at, width)
        rows = []
        for alongRow, alongCurve in zip(alongValues, alongSecond, strict=True):
            rows.append(film.ezx * alongCurve * across + film.ezy * alongRow * acrossSecond)
        terms = np.array(rows)  # (along polynomial, across polynomial, point)
        if not alongX:
            terms = terms.transpose(1, 0, 2)  # PaepModel orders x first
        return terms.reshape(-1, points.size)

    def acrossIntegrals(self, axis, at: float, width: np.ndarray
                        ) -> tuple[np.ndarray, np.ndarray]:
        """∫P_q and ∫P_q'' across the strip, from its axis - half-width to + half-width, in m.

        A negative half-width turns the limits round: the film laid the other way up.
        """
        nodes, weights = legendre.leggauss(acrossPoints)
        half = width * axis.scale  # in ξ or η
        points = at + np.outer(half, nodes)  # (along point, across point)
        scaledWeights = np.outer(half, weights) / axis.scale
        values = legendreValues(axis.count, points.ravel()).reshape(axis.count, *points.shape)
        second = legendreValues(axis.count, points.ravel(), 2).reshape(axis.count, *points.shape)
        return ((values * scaledWeights).sum(axis=2),
                (second * scaledWeights).sum(axis=2) * axis.scale**2)

    def powerColumns(self, alongX: bool, terms: int) -> np.ndarray:
        """Eq. 6.16 or 6.20: the charge of each polynomial per shape coefficient, μ = 1 m."""
        at = self.xAxisEta if alongX else self.yAxisXi
        weights = self.xWeights if alongX else self.yWeights
        curvature = self.curvature(alongX, at, self.nodes, None)
        powers = np.array([self.along**r for r in range(terms)])  # (r, point)
        return self.lead * 2 * (curvature * weights) @ powers.T

    def charges(self, alongX: bool, shape: np.ndarray, halfWidth: float) -> np.ndarray:
        """Eq. 6.13 or 6.18 for each polynomial: the strip's real charge, in C per unit C."""
        at = self.xAxisEta if alongX else self.yAxisXi
        weights = self.xWeights if alongX else self.yWeights
        width = halfWidth * shapeValues(shape, self.along)
        curvature = self.curvature(alongX, at, self.nodes, width)
        return self.lead * curvature @ weights


def shapeValues(shape: np.ndarray, position: np.ndarray) -> np.ndarray:
    """F̂ at each position, x/L_x or y/L_y: Σ coefficient_r · position^r."""
    return np.polynomial.polynomial.polyval(position, shape)


def design(geometry: StripGeometry) -> StripDesign:
    """Eq. 6.22: the shapes whose summed charge is each of the first I modes' volume."""
    sensor, model = geometry.sensor, geometry.model
    frequencies, modes = realModes(model, sensor.modeCount)
    columns = np.hstack([geometry.powerColumns(True, sensor.xShapeTerms),
                         geometry.powerColumns(False, sensor.yShapeTerms)])
    matrix = modes.T @ columns
    volumes = modes.T @ model.volume
    if np.linalg.cond(matrix) > worstCondition:
        raise np.linalg.LinAlgError("Equation 6.22 is singular for these strips.")
    solution = np.linalg.solve(matrix, volumes)
    xRaw, yRaw = solution[: sensor.xShapeTerms], solution[sensor.xShapeTerms:]
    grid = np.linspace(0.0, 1.0, 401)
    peak = max(np.abs(shapeValues(xRaw, grid)).max(), np.abs(shapeValues(yRaw, grid)).max())
    if not peak > 0:
        raise np.linalg.LinAlgError("Equation 6.22 gives strips of no width.")
    # Solved with μ = 1 m, so the strip of half-width μF̂ stands for peak / μ m³ per C.
    halfWidth = sensor.halfWidth * millimetre
    return StripDesign(xRaw / peak, yRaw / peak, peak / halfWidth, frequencies)


def signalWeights(geometry: StripGeometry, strips: StripDesign) -> np.ndarray:
    """The sensor's signal, in m³, per polynomial coefficient: both strips' real charges."""
    halfWidth = geometry.sensor.halfWidth * millimetre
    charge = (geometry.charges(True, strips.xShape, halfWidth)
              + geometry.charges(False, strips.yShape, halfWidth))
    return charge * strips.signalPerCharge
